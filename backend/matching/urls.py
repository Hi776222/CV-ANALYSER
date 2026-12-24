
from django.urls import path

from .views import (
    MatchResultListView,
    GenerateRecommendationsView,
    StreamingRecommendationsView,
    CVAdvisorView,
)

urlpatterns = [
    path(
        "",
        MatchResultListView.as_view(),
        name="matching-list",
    ),

    path(
        "recommend/",
        GenerateRecommendationsView.as_view(),
        name="matching-recommend",
    ),

    path(
        "streaming-recommend/",
        StreamingRecommendationsView.as_view(),
        name="matching-streaming-recommend",
    ),

    path(
        "advisor/",
        CVAdvisorView.as_view(),
        name="cv-advisor",
    ),
]
