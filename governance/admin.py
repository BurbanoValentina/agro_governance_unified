from django.contrib import admin

from .models import AuditEvent, UploadBatch, ValidationRecord


@admin.register(UploadBatch)
class UploadBatchAdmin(admin.ModelAdmin):
    list_display = ("id", "filename", "source", "total_records", "confiable_count", "revision_count", "no_apto_count", "created_at")
    list_filter = ("source",)
    search_fields = ("filename",)


@admin.register(ValidationRecord)
class ValidationRecordAdmin(admin.ModelAdmin):
    list_display = ("record_id", "batch", "risk_score", "risk_class")
    list_filter = ("risk_class",)
    search_fields = ("record_id",)


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("id", "endpoint", "batch", "event_hash", "previous_hash", "created_at")
