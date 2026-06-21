from django.db import models


class UploadBatch(models.Model):
    SOURCE_CHOICES = [
        ("web", "Web"),
        ("telegram", "Telegram"),
    ]

    filename = models.CharField(max_length=255)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default="web")
    telegram_chat_id = models.CharField(max_length=64, blank=True, null=True)
    telegram_user = models.CharField(max_length=128, blank=True, null=True)
    validation_version = models.CharField(max_length=64)

    total_records = models.PositiveIntegerField(default=0)
    confiable_count = models.PositiveIntegerField(default=0)
    revision_count = models.PositiveIntegerField(default=0)
    no_apto_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Lote #{self.id} ({self.filename})"

    @property
    def summary(self) -> dict:
        return {
            "CONFIABLE": self.confiable_count,
            "REQUIERE_REVISION_HUMANA": self.revision_count,
            "NO_APTO_PARA_IA_O_B2B": self.no_apto_count,
        }


class ValidationRecord(models.Model):
    batch = models.ForeignKey(UploadBatch, related_name="records", on_delete=models.CASCADE)
    record_id = models.CharField(max_length=128)
    risk_score = models.PositiveSmallIntegerField()
    risk_class = models.CharField(max_length=32)
    recommended_action = models.TextField()
    rule_hits = models.JSONField(default=list)
    input_hash = models.CharField(max_length=64)

    class Meta:
        ordering = ["-risk_score"]

    def __str__(self) -> str:
        return f"{self.record_id} ({self.risk_class})"


class AuditEvent(models.Model):
    """Evento de auditoría encadenado por hash, igual al ``audit_events``
    del proyecto FastAPI original, pero usando el ORM de Django sobre
    SQLite en lugar de SQL crudo."""

    created_at = models.DateTimeField(auto_now_add=True)
    endpoint = models.CharField(max_length=64)
    batch = models.ForeignKey(UploadBatch, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_events")
    validation_version = models.CharField(max_length=64)
    request_hash = models.CharField(max_length=64)
    response_hash = models.CharField(max_length=64)
    previous_hash = models.CharField(max_length=64, null=True, blank=True)
    event_hash = models.CharField(max_length=64, unique=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return f"AuditEvent#{self.id} {self.endpoint}"
