import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from governance.audit.audit_logger import log_event
from .serializers import RegisterSerializer

logger = logging.getLogger(__name__)
User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """Créer un compte avec le rôle candidat par défaut."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        user = serializer.save()
        candidate_group, _ = Group.objects.get_or_create(name="candidate")
        user.groups.add(candidate_group)

        try:
            log_event(
                event="role_assigned",
                actor_id=str(user.pk),
                resource="user_account",
                outcome="success",
                details="Default role candidate assigned at registration",
            )
        except Exception:
            logger.exception("Governance audit logging failed during registration")


class MeView(APIView):
    """Retourner le profil et les rôles de l'utilisateur connecté."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
            "roles": list(user.groups.values_list("name", flat=True)),
        })
