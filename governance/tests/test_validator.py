from datetime import date, timedelta

from django.test import TestCase

from governance.rules_engine.validator import validate_csv_rows, validate_row


def _base_row(**overrides):
    row = {
        "record_id": "AGR-TEST-0001",
        "company_id": "CO-AGR-001",
        "company_name": "Empresa de Prueba",
        "country": "Colombia",
        "region": "Huila",
        "facility_id": "FAC-001",
        "origin_trace_id": "TRC-123456",
        "material_type": "banana_peel",
        "process_stage": "drying",
        "collection_date": str(date.today() - timedelta(days=2)),
        "reported_at": str(date.today()) + "T10:00:00",
        "volume_kg": "5000",
        "moisture_pct": "75",
        "ph": "5.5",
        "protein_pct": "5",
        "fiber_pct": "15",
        "contaminants_ppm": "1",
        "aflatoxin_ppb": "1",
        "declared_co2e_savings_kg": "100",
        "pathogen_screen": "pass",
        "intended_use": "compost",
        "supplier_risk_tier": "low",
        "certificate_id": "",
        "certificate_present": "False",
        "source_system": "manual_upload",
        "batch_id": "BATCH-0001",
    }
    row.update(overrides)
    return row


class ValidatorTests(TestCase):
    def test_clean_record_is_confiable(self):
        result = validate_row(_base_row(), 0, "test-v1")
        self.assertEqual(result["risk_class"], "CONFIABLE")
        self.assertEqual(result["rule_hits"], [])

    def test_missing_required_field_marks_error(self):
        bad_row = _base_row(material_type="")
        result = validate_row(bad_row, 0, "test-v1")
        self.assertEqual(result["risk_class"], "ERROR_PROCESAMIENTO")
        self.assertEqual(result["rule_hits"][0]["rule_id"], "DATA-000")

    def test_unknown_material_triggers_gov003(self):
        row = _base_row(material_type="unknown_material")
        result = validate_row(row, 0, "test-v1")
        rule_ids = [hit["rule_id"] for hit in result["rule_hits"]]
        self.assertIn("GOV-003", rule_ids)

    def test_high_risk_use_without_certificate_triggers_gov002(self):
        row = _base_row(intended_use="animal_feed", certificate_present="False")
        result = validate_row(row, 0, "test-v1")
        rule_ids = [hit["rule_id"] for hit in result["rule_hits"]]
        self.assertIn("GOV-002", rule_ids)

    def test_batch_processing_keeps_going_after_bad_row(self):
        rows = [_base_row(), _base_row(record_id="", material_type="")]
        results = validate_csv_rows(rows, "test-v1")
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["risk_class"], "CONFIABLE")
        self.assertEqual(results[1]["risk_class"], "ERROR_PROCESAMIENTO")
