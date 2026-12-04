"""Modèle des résultats de matching entre CV et offres."""

from django.db import models


class MatchResult(models.Model):
    """Résultat de compatibilité entre un CV et une offre."""

    cv = models.ForeignKey(
        "cvs.CV",
        on_delete=models.CASCADE,
        related_name="match_results",
    )
    job = models.ForeignKey(
        "jobs.Job",
        on_delete=models.CASCADE,
        related_name="match_results",
    )

    score = models.FloatField()
    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    explanation = models.TextField(blank=True)

    algorithm_version = models.CharField(
        max_length=50,
        default="v1",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cv", "job", "algorithm_version"],
                name="unique_cv_job_algorithm",
            ),
        ]
        indexes = [
            models.Index(fields=["cv", "-score"]),
            models.Index(fields=["job"]),
        ]

    def __str__(self):
        return (
            f"CV #{self.cv_id} - Job #{self.job_id} "
            f"({self.score:.2f})"
        )
