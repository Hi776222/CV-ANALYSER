
from django.db import transaction
from smart_cv_ml.advisor import generate_cv_recommendations
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import MatchResult
from .serializers import MatchResultSerializer

from cvs.models import CV
from jobs.models import Job

from smart_cv_ml.matching.scoring import calculate_match_score


class MatchResultListView(generics.ListAPIView):
    """Afficher les résultats de matching de l'utilisateur."""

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


class GenerateRecommendationsView(APIView):
    """Generate and save the best job recommendations for a CV."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        cv_id = request.data.get("cv_id")
        country = request.data.get("country")
        candidate_location = request.data.get("candidate_location")
        top_n = request.data.get("top_n", 10)

        # Validate CV ID
        try:
            cv_id = int(cv_id)
        except (TypeError, ValueError):
            return Response(
                {"error": "cv_id est obligatoire et doit être un entier."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate number of recommendations
        try:
            top_n = int(top_n)
            if not 1 <= top_n <= 50:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"error": "top_n doit être compris entre 1 et 50."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Only use the authenticated user's analyzed CV
        cv = CV.objects.filter(
            id=cv_id,
            user=request.user,
            status="analyzed",
        ).first()

        if cv is None:
            return Response(
                {"error": "CV introuvable ou pas encore analysé."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not cv.extracted_text.strip():
            return Response(
                {"error": "Le CV ne contient pas de texte exploitable."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Retrieve available jobs
        jobs = Job.objects.all()

        if country:
            jobs = jobs.filter(country__iexact=country)

        results = []

        # Calculate compatibility
        for job in jobs.iterator():
            job_text = " ".join([
                job.title or "",
                job.description or "",
                job.category or "",
                job.seniority or "",
                job.offer_type or "",
            ])

            if not job_text.strip():
                continue

            try:
                match = calculate_match_score(
                    cv_text=cv.extracted_text,
                    job_text=job_text,
                    candidate_location=candidate_location,
                    job_location=job.location,
                )

                # Ignore offers with no detected required skills
                if not match["required_skills"]:
                    continue

                results.append({
                    "job": job,
                    "score": match["match_score"],
                    "matched_skills": match["matched_skills"],
                    "missing_skills": match["missing_skills"],
                    "components": match["components"],
                    "recommendation": match["recommendation"],
                })

            except Exception:
                continue

        # Sort by score and keep the best offers
        results.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        best_results = results[:top_n]

        # Replace previous recommendations for this CV
        with transaction.atomic():
            MatchResult.objects.filter(cv=cv).delete()

            MatchResult.objects.bulk_create([
                MatchResult(
                    cv=cv,
                    job=item["job"],
                    score=item["score"],
                    matched_skills=item["matched_skills"],
                    missing_skills=item["missing_skills"],
                    explanation=(
                        f"{item['recommendation']}. "
                        f"Score: {item['score']}%. "
                        f"Components: {item['components']}"
                    ),
                    algorithm_version="v1.1",
                )
                for item in best_results
            ])

        saved_results = MatchResult.objects.filter(
            cv=cv
        ).select_related("cv", "job")

        return Response({
            "message": "Recommendations generated successfully.",
            "cv_id": cv.id,
            "cv_filename": cv.original_filename,
            "total_jobs_analyzed": jobs.count(),
            "total_recommendations": len(best_results),
            "results": MatchResultSerializer(
                saved_results,
                many=True,
            ).data,
        }, status=status.HTTP_200_OK)

class CVAdvisorView(APIView):
    """Generate AI-powered CV improvement recommendations for a job."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        cv_id = request.data.get("cv_id")
        job_id = request.data.get("job_id")
        language = request.data.get("language", "French")

        # Explicit consent is required before sending CV data to OpenAI.
        consent = request.data.get("consent_to_external_ai", False)

        if consent is not True:
            return Response(
                {
                    "error": (
                        "Votre consentement est nécessaire avant "
                        "d'envoyer le contenu du CV à un service d'IA externe."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate IDs
        try:
            cv_id = int(cv_id)
            job_id = int(job_id)
        except (TypeError, ValueError):
            return Response(
                {"error": "cv_id et job_id sont obligatoires et doivent être des entiers."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Retrieve only the authenticated user's analyzed CV
        cv = CV.objects.filter(
            id=cv_id,
            user=request.user,
            status="analyzed",
        ).first()

        if cv is None:
            return Response(
                {"error": "CV introuvable ou pas encore analysé."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not cv.extracted_text or not cv.extracted_text.strip():
            return Response(
                {"error": "Le CV ne contient pas de texte exploitable."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Retrieve the selected job
        job = Job.objects.filter(id=job_id).first()

        if job is None:
            return Response(
                {"error": "Offre d'emploi introuvable."},
                status=status.HTTP_404_NOT_FOUND,
            )

        job_description = "\n".join([
            job.title or "",
            job.category or "",
            job.seniority or "",
            job.description or "",
        ]).strip()

        if not job_description:
            return Response(
                {"error": "Cette offre ne contient pas de description exploitable."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Generate recommendations
        try:
            result = generate_cv_recommendations(
                cv_text=cv.extracted_text,
                job_description=job_description,
                language=language,
                cv_skills=cv.skills,
            )

            return Response(
                {
                    "message": "AI CV recommendations generated successfully.",
                    "cv_id": cv.id,
                    "cv_filename": cv.original_filename,
                    "job_id": job.id,
                    "job_title": job.title,
                    "advisor": result,
                },
                status=status.HTTP_200_OK,
            )

        except Exception:
            return Response(
                {
                    "error": (
                        "Impossible de générer les recommandations AI. "
                        "Vérifiez la configuration du service IA et réessayez."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )
