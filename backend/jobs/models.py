"""Modèle des offres d'emploi et de stage."""

from django.db import models


class Job(models.Model):
    """Offre d'emploi ou de stage importée depuis une source externe."""

    OFFER_TYPE_CHOICES = [
        ("Job", "Emploi"),
        ("Internship", "Stage"),
    ]

    source_job_id = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
    )
    title = models.CharField(max_length=500)
    company = models.CharField(max_length=255, null=True, blank=True)
    company_domain = models.CharField(max_length=255, null=True, blank=True)
    location = models.TextField(null=True, blank=True)
    location_data = models.JSONField(null=True, blank=True)
    country = models.CharField(max_length=100, null=True, blank=True)
    description = models.TextField(blank=True)
    url = models.URLField(max_length=2000, null=True, blank=True)
    category = models.CharField(max_length=255, null=True, blank=True)
    seniority = models.CharField(max_length=100, null=True, blank=True)
    language = models.CharField(max_length=50, null=True, blank=True)
    salary = models.CharField(max_length=255, null=True, blank=True)
    contract_type = models.CharField(max_length=100, null=True, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    offer_type = models.CharField(
        max_length=20,
        choices=OFFER_TYPE_CHOICES,
        default="Job",
    )
    source_dataset = models.CharField(max_length=255, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-posted_at", "-created_at"]
        indexes = [
            models.Index(fields=["country", "offer_type"]),
            models.Index(fields=["category"]),
            models.Index(fields=["posted_at"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.source_job_id})"

