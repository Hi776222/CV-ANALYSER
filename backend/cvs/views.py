import os

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from .models import CV
from .serializers import CVSerializer


class CVListCreateView(generics.ListCreateAPIView):
    """Lister les CV de l'utilisateur et permettre leur téléversement."""

    serializer_class = CVSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return CV.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        uploaded_file = self.request.FILES["file"]

        serializer.save(
            user=self.request.user,
            original_filename=os.path.basename(uploaded_file.name),
            file_format=os.path.splitext(uploaded_file.name)[1].lower().lstrip("."),
            status="uploaded",
        )


class CVDetailView(generics.RetrieveAPIView):
    """Afficher un CV appartenant à l'utilisateur connecté."""

    serializer_class = CVSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return CV.objects.filter(user=self.request.user)
