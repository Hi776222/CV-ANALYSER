from django.contrib import admin
from .models import Application


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "job",
        "status",
        "applied_at",
        "created_at",
    )
    list_filter = ("status", "applied_at", "created_at")
    search_fields = (
        "user__username",
        "job__title",
        "job__company",
    )
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
    list_per_page = 25
