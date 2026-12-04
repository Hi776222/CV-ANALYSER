"""Modèle des CV téléversés et de leurs données d'analyse."""

from django.conf import settings
from django.db import models


class CV(models.Model):
    """CV appartenant à un utilisateur et analysé par la plateforme."""

    STATUS_CHOICES = [
        ("uploaded", "Téléversé"),
        ("processing", "En cours d'analyse"),
        ("analyzed", "Analysé"),
        ("failed", "Échec de l'analyse"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cvs",
    )

    file = models.FileField(upload_to="cvs/%Y/%m/")
    original_filename = models.CharField(max_length=255)
    file_format = models.CharField(max_length=10)

    extracted_text = models.TextField(blank=True)
    text_length = models.PositiveIntegerField(default=0)

    extracted_data = models.JSONField(default=dict, blank=True)
    skills = models.JSONField(default=list, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="uploaded",
        db_index=True,
    )
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    analyzed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.original_filename} - {self.user}"
