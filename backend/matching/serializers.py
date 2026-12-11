
from rest_framework import serializers
from .models import MatchResult


class MatchResultSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(
        source="job.title",
        read_only=True,
        allow_null=True,
    )

    job_id = serializers.IntegerField(
        source="job.id",
        read_only=True,
    )

    company = serializers.CharField(
        source="job.company",
        read_only=True,
        allow_null=True,
    )

    job_location = serializers.CharField(
        source="job.location",
        read_only=True,
        allow_null=True,
    )

    job_country = serializers.CharField(
        source="job.country",
        read_only=True,
        allow_null=True,
    )

    offer_type = serializers.CharField(
        source="job.offer_type",
        read_only=True,
        allow_null=True,
    )

    job_url = serializers.CharField(
        source="job.url",
        read_only=True,
        allow_null=True,
    )

    salary = serializers.CharField(
        source="job.salary",
        read_only=True,
        allow_null=True,
    )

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
            "job_id",
            "job_title",
            "company",
            "job_location",
            "job_country",
            "offer_type",
            "job_url",
            "salary",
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
