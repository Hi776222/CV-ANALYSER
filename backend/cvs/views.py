
import os

from rest_framework import generics, status
from governance.security.permissions import IsCandidateOrAdministrator
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from .models import CV
from .serializers import CVSerializer
from .services import analyze_cv


class CVListCreateView(generics.ListCreateAPIView):
    """Lister les CV et permettre leur téléversement et analyse."""

    serializer_class = CVSerializer
    permission_classes = [IsCandidateOrAdministrator]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return CV.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded_file = serializer.validated_data["file"]

        cv = serializer.save(
            user=request.user,
            original_filename=os.path.basename(uploaded_file.name),
            file_format=os.path.splitext(uploaded_file.name)[1]
            .lower()
            .lstrip("."),
            status="uploaded",
        )

        # Run real CV analysis
        cv = analyze_cv(cv)

        response_serializer = self.get_serializer(cv)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class CVDetailView(generics.RetrieveAPIView):
    """Afficher un CV appartenant à l'utilisateur connecté."""

    serializer_class = CVSerializer
    permission_classes = [IsCandidateOrAdministrator]

    def get_queryset(self):
        return CV.objects.filter(user=self.request.user)
