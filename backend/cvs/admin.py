from django.contrib import admin
from .models import CV


@admin.register(CV)
class CVAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "original_filename",
        "file_format",
        "status",
        "created_at",
    )
    list_filter = ("status", "file_format", "created_at")
    search_fields = ("original_filename", "user__username", "user__email")
    readonly_fields = ("created_at", "updated_at", "analyzed_at")
    ordering = ("-created_at",)
    list_per_page = 25
