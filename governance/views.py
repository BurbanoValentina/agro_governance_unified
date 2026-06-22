import csv
import io
import json

from django.http import HttpResponseNotAllowed, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .charts import (
    risk_class_share_chart,
    risk_distribution_chart,
    risk_score_histogram_chart,
    risk_score_timeline_chart,
    rule_dimension_chart,
    top_rules_chart,
)
from .forms import CSVUploadForm
from .food_waste_charts import food_waste_audit_charts
from .models import AuditEvent, UploadBatch, ValidationRecord
from .rules_engine.hash_utils import canonical_hash
from .rules_engine.validator import validate_row

VALIDATION_VERSION = "ruleset-2026-06-django-unificado-v1"


def _persist_batch(filename, source, results, telegram_chat_id=None, telegram_user=None):
    summary = {"CONFIABLE": 0, "REQUIERE_REVISION_HUMANA": 0, "NO_APTO_PARA_IA_O_B2B": 0, "ERROR_PROCESAMIENTO": 0}
    for r in results:
        summary[r["risk_class"]] = summary.get(r["risk_class"], 0) + 1

    batch = UploadBatch.objects.create(
        filename=filename,
        source=source,
        telegram_chat_id=telegram_chat_id,
        telegram_user=telegram_user,
        validation_version=VALIDATION_VERSION,
        total_records=len(results),
        confiable_count=summary.get("CONFIABLE", 0),
        revision_count=summary.get("REQUIERE_REVISION_HUMANA", 0),
        no_apto_count=summary.get("NO_APTO_PARA_IA_O_B2B", 0) + summary.get("ERROR_PROCESAMIENTO", 0),
    )

    ValidationRecord.objects.bulk_create([
        ValidationRecord(
            batch=batch,
            record_id=r["record_id"],
            risk_score=r["risk_score"],
            risk_class=r["risk_class"],
            recommended_action=r["recommended_action"],
            rule_hits=r["rule_hits"],
            input_hash=r["input_hash"],
        )
        for r in results
    ])

    last_event = AuditEvent.objects.order_by("-id").first()
    previous_hash = last_event.event_hash if last_event else None
    request_hash = canonical_hash({"filename": filename, "source": source, "total_rows": len(results)})
    response_hash = canonical_hash(summary)
    event_hash = canonical_hash({
        "endpoint": f"upload:{source}",
        "batch_id": batch.id,
        "validation_version": VALIDATION_VERSION,
        "request_hash": request_hash,
        "response_hash": response_hash,
        "previous_hash": previous_hash,
    })
    AuditEvent.objects.create(
        endpoint=f"upload:{source}",
        batch=batch,
        validation_version=VALIDATION_VERSION,
        request_hash=request_hash,
        response_hash=response_hash,
        previous_hash=previous_hash,
        event_hash=event_hash,
    )
    return batch, summary


def _decode_csv(uploaded_file) -> str:
    raw = uploaded_file.read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _batch_chart_context(batch):
    full_records = list(batch.records.all())
    results_for_chart = [
        {
            "risk_class": rec.risk_class,
            "risk_score": rec.risk_score,
            "rule_hits": rec.rule_hits,
        }
        for rec in full_records
    ]
    return {
        "chart_distribution": risk_distribution_chart(batch.summary),
        "chart_top_rules": top_rules_chart(results_for_chart),
        "chart_histogram": risk_score_histogram_chart(results_for_chart),
        "chart_timeline": risk_score_timeline_chart(results_for_chart),
        "chart_class_share": risk_class_share_chart(batch.summary),
        "chart_dimensions": rule_dimension_chart(results_for_chart),
    }


def upload_view(request):
    latest = UploadBatch.objects.first()
    if request.method == "POST":
        return redirect("governance:analysis_live")
    return render(request, "governance/upload.html", {
        "latest_batch": latest,
        "nav_section": "home",
    })


def analysis_live_view(request):
    return render(request, "governance/analysis_live.html", {
        "form": CSVUploadForm(),
        "nav_section": "analysis",
    })


def analyze_stream_view(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    form = CSVUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse({"error": form.errors.get_json_data()}, status=400)

    csv_file = form.cleaned_data["csv_file"]
    text = _decode_csv(csv_file)
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return JsonResponse({"error": "El archivo no contiene filas para procesar."}, status=400)

    def _line(payload: dict) -> str:
        return json.dumps(payload, ensure_ascii=False) + "\n"

    def stream():
        total = len(rows)
        results = []
        summary = {"CONFIABLE": 0, "REQUIERE_REVISION_HUMANA": 0, "NO_APTO_PARA_IA_O_B2B": 0, "ERROR_PROCESAMIENTO": 0}

        yield _line({"type": "meta", "filename": csv_file.name, "total": total})
        for idx, row in enumerate(rows, start=1):
            result = validate_row(row, idx - 1, VALIDATION_VERSION)
            results.append(result)
            summary[result["risk_class"]] = summary.get(result["risk_class"], 0) + 1
            yield _line({
                "type": "progress",
                "current": idx,
                "total": total,
                "record_id": result["record_id"],
                "risk_class": result["risk_class"],
                "risk_score": result["risk_score"],
                "rule_hits": len(result["rule_hits"]),
                "input_hash": result["input_hash"],
                "summary": summary,
            })

        batch, persisted_summary = _persist_batch(csv_file.name, "web", results)
        yield _line({
            "type": "completed",
            "batch_id": batch.id,
            "summary": persisted_summary,
            "redirect_url": reverse("governance:batch_analytics", args=[batch.id]),
        })

    response = StreamingHttpResponse(stream(), content_type="application/x-ndjson")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


def dashboard_view(request):
    batches = UploadBatch.objects.all()[:30]
    return render(request, "governance/dashboard.html", {
        "batches": batches,
        "nav_section": "batches",
    })


def batch_overview_view(request, batch_id):
    batch = get_object_or_404(UploadBatch, id=batch_id)
    return render(request, "governance/batch_overview.html", {
        "batch": batch,
        "batch_section": "overview",
        "nav_section": "batches",
    })


def batch_analytics_view(request, batch_id):
    batch = get_object_or_404(UploadBatch, id=batch_id)
    context = {
        "batch": batch,
        "batch_section": "analytics",
        "nav_section": "batches",
    }
    context.update(_batch_chart_context(batch))
    context["food_waste_charts"] = food_waste_audit_charts()
    return render(request, "governance/batch_analytics.html", context)


def batch_records_view(request, batch_id):
    batch = get_object_or_404(UploadBatch, id=batch_id)
    records = list(batch.records.all()[:200])
    return render(request, "governance/batch_records.html", {
        "batch": batch,
        "records": records,
        "total_shown": len(records),
        "batch_section": "records",
        "nav_section": "batches",
    })



def audit_verify_view(request):
    events = list(AuditEvent.objects.order_by("id"))
    previous_hash = None
    invalid_ids = []
    for ev in events:
        expected = canonical_hash({
            "endpoint": ev.endpoint,
            "batch_id": ev.batch_id,
            "validation_version": ev.validation_version,
            "request_hash": ev.request_hash,
            "response_hash": ev.response_hash,
            "previous_hash": previous_hash,
        })
        if ev.previous_hash != previous_hash or ev.event_hash != expected:
            invalid_ids.append(ev.id)
        previous_hash = ev.event_hash

    result = {
        "total_events": len(events),
        "valid_chain": len(invalid_ids) == 0,
        "invalid_event_ids": invalid_ids,
    }
    return render(request, "governance/audit_verify.html", {
        "result": result,
        "events": events[-50:],
        "nav_section": "audit",
    })
