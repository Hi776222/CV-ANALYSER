
from django.urls import path

from .views import (
    MatchResultListView,
    GenerateRecommendationsView,
    CVAdvisorView,
)

urlpatterns = [
    path("", MatchResultListView.as_view(), name="matching-list"),

    path(
        "recommend/",
        GenerateRecommendationsView.as_view(),
        name="matching-recommend",
    ),

    path(
        "advisor/",
        CVAdvisorView.as_view(),
        name="cv-advisor",
    ),
]
