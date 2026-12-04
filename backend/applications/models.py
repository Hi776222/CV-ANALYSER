"""Modèle de suivi des candidatures."""

from django.conf import settings
from django.db import models


class Application(models.Model):
    """Candidature d'un utilisateur à une offre d'emploi ou de stage."""

    STATUS_CHOICES = [
        ("draft", "Brouillon"),
        ("applied", "Candidature envoyée"),
        ("interview", "Entretien"),
        ("accepted", "Acceptée"),
        ("rejected", "Refusée"),
        ("withdrawn", "Retirée"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    cv = models.ForeignKey(
        "cvs.CV",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
    )
    job = models.ForeignKey(
        "jobs.Job",
        on_delete=models.CASCADE,
        related_name="applications",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
        db_index=True,
    )
    notes = models.TextField(blank=True)

    applied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "job"],
                name="unique_user_job_application",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["job", "status"]),
        ]

    def __str__(self):
        return f"{self.user} - {self.job.title} ({self.status})"
