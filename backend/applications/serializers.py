from rest_framework import serializers
from .models import Application


class ApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    company = serializers.CharField(source="job.company", read_only=True)
    cv_filename = serializers.CharField(
        source="cv.original_filename",
        read_only=True,
    )

    class Meta:
        model = Application
        fields = (
            "id",
            "cv",
            "cv_filename",
            "job",
            "job_title",
            "company",
            "status",
            "notes",
            "applied_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "status",
            "applied_at",
            "created_at",
            "updated_at",
        )

    def validate_cv(self, value):
        request = self.context.get("request")

        if value and request and value.user_id != request.user.id:
            raise serializers.ValidationError(
                "Vous ne pouvez utiliser que vos propres CV."
            )

        return value
