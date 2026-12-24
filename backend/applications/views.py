from rest_framework import generics
from governance.security.permissions import IsCandidateOrAdministrator
from rest_framework.response import Response

from .models import Application
from .serializers import ApplicationSerializer


class ApplicationListCreateView(generics.ListCreateAPIView):
    """Lister et créer les candidatures de l'utilisateur connecté."""

    serializer_class = ApplicationSerializer
    permission_classes = [IsCandidateOrAdministrator]

    def get_queryset(self):
        return Application.objects.filter(
            user=self.request.user
        ).select_related("job", "cv")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ApplicationDetailView(generics.RetrieveUpdateAPIView):
    """Consulter ou modifier les notes d'une candidature personnelle."""

    serializer_class = ApplicationSerializer
    permission_classes = [IsCandidateOrAdministrator]

    def get_queryset(self):
        return Application.objects.filter(
            user=self.request.user
        ).select_related("job", "cv")

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()

        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)

        serializer.save(
            user=request.user,
            status=instance.status,
            applied_at=instance.applied_at,
        )

        return Response(serializer.data)

