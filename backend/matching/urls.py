from django.urls import path
from .views import MatchResultListView

urlpatterns = [
    path("", MatchResultListView.as_view(), name="matching-list"),
]
