from django.contrib import admin
from .models import MatchResult


@admin.register(MatchResult)
class MatchResultAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "cv",
        "job",
        "score",
        "algorithm_version",
        "created_at",
    )
    list_filter = ("algorithm_version", "created_at")
    search_fields = (
        "cv__original_filename",
        "job__title",
        "job__company",
    )
    readonly_fields = ("created_at",)
    ordering = ("-score",)
    list_per_page = 25
