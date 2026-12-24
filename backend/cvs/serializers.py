
from rest_framework import serializers
from .models import CV


class CVSerializer(serializers.ModelSerializer):
    original_skills = serializers.SerializerMethodField()

    class Meta:
        model = CV
        fields = (
            "id",
            "file",
            "original_filename",
            "file_format",
            "extracted_text",
            "text_length",
            "extracted_data",
            "skills",
            "original_skills",
            "status",
            "error_message",
            "created_at",
            "updated_at",
            "analyzed_at",
        )

        read_only_fields = (
            "id",
            "original_filename",
            "file_format",
            "extracted_text",
            "text_length",
            "extracted_data",
            "skills",
            "original_skills",
            "status",
            "error_message",
            "created_at",
            "updated_at",
            "analyzed_at",
        )

    def get_original_skills(self, obj):
        data = obj.extracted_data or {}
        return data.get("original_skills", [])

    def validate_file(self, value):
        allowed_extensions = {".pdf", ".docx", ".jpg", ".jpeg", ".png"}
        import os

        extension = os.path.splitext(value.name)[1].lower()

        if extension not in allowed_extensions:
            raise serializers.ValidationError(
                "Format non autorisé. Utilisez PDF, DOCX, JPG ou PNG."
            )

        max_size = 10 * 1024 * 1024

        if value.size > max_size:
            raise serializers.ValidationError(
                "La taille du fichier ne doit pas dépasser 10 Mo."
            )

        return value
