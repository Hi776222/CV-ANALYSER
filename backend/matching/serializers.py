from rest_framework import serializers
from .models import MatchResult


class MatchResultSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    company = serializers.CharField(source="job.company", read_only=True)
    cv_filename = serializers.CharField(
        source="cv.original_filename",
        read_only=True,
    )

    class Meta:
        model = MatchResult
        fields = (
            "id",
            "cv",
            "cv_filename",
            "job",
            "job_title",
            "company",
            "score",
            "matched_skills",
            "missing_skills",
            "explanation",
            "algorithm_version",
            "created_at",
        )
        read_only_fields = fields

    def validate_score(self, value):
        if not 0 <= value <= 100:
            raise serializers.ValidationError(
                "Le score doit être compris entre 0 et 100."
            )
        return value
