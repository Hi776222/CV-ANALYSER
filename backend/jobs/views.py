from rest_framework import generics, filters
from rest_framework.permissions import AllowAny

from .models import Job
from .serializers import JobSerializer


class JobListView(generics.ListAPIView):
    """Lister et filtrer les offres d'emploi et de stage."""

    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [AllowAny]

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]

    search_fields = [
        "title",
        "company",
        "description",
        "country",
        "category",
    ]

    ordering_fields = [
        "posted_at",
        "created_at",
        "title",
    ]

    ordering = ["-posted_at", "-created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()

        country = self.request.query_params.get("country")
        offer_type = self.request.query_params.get("offer_type")
        category = self.request.query_params.get("category")

        if country:
            queryset = queryset.filter(country__iexact=country)

        if offer_type:
            queryset = queryset.filter(offer_type__iexact=offer_type)

        if category:
            queryset = queryset.filter(category__icontains=category)

        return queryset
