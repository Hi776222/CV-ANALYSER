from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import MatchResult
from .serializers import MatchResultSerializer


class MatchResultListView(generics.ListAPIView):
    """Afficher les résultats de matching des CV de l'utilisateur."""

    serializer_class = MatchResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = MatchResult.objects.filter(
            cv__user=self.request.user
        ).select_related("cv", "job")

        cv_id = self.request.query_params.get("cv")
        if cv_id:
            queryset = queryset.filter(cv_id=cv_id)

        return queryset
