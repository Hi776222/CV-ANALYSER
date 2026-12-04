from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/cvs/", include("cvs.urls")),
    path("api/v1/jobs/", include("jobs.urls")),
    path("api/v1/matching/", include("matching.urls")),
    path("api/v1/applications/", include("applications.urls")),
]
