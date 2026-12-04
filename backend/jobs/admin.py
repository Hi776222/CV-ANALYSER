from django.contrib import admin
from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        "source_job_id",
        "title",
        "company",
        "country",
        "offer_type",
        "posted_at",
    )
    list_filter = ("country", "offer_type", "seniority", "language")
    search_fields = ("title", "company", "description", "country")
    ordering = ("-posted_at",)
    list_per_page = 25
