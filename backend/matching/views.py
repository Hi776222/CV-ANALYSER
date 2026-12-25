import logging
from pathlib import Path

from django.db import transaction
from rest_framework import generics, status
from rest_framework.views import APIView
from governance.security.permissions import IsCandidateOrAdministrator
from rest_framework.response import Response

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    lower,
    concat_ws,
    coalesce,
    lit,
    trim,
)

from smart_cv_ml.advisor import generate_cv_recommendations
from smart_cv_ml.matching.scoring import calculate_match_score

from .models import MatchResult
from .serializers import MatchResultSerializer

from cvs.models import CV
from jobs.models import Job


logger = logging.getLogger(__name__)


# =====================================================
# STREAMING CONFIGURATION
# =====================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

STREAMING_SILVER_PATH = (
    ROOT_DIR / "data" / "lake" / "silver" / "job_postings_streaming"
)

_streaming_spark = None
MAX_STREAMING_CANDIDATES = 200

INVALID_VALUES = [
    "",
    "non renseigné",
    "non renseignee",
    "non renseignée",
    "non renseigné(e)",
    "n/a",
    "na",
    "none",
    "null",
    "unknown",
    "inconnu",
    "inconnue",
    "undefined",
    "not available",
]


def get_streaming_spark():
    global _streaming_spark

    if _streaming_spark is None:
        builder = (
            SparkSession.builder
            .appName("SmartCV-Streaming-Matching")
            .master("local[2]")
            .config(
                "spark.sql.extensions",
                "io.delta.sql.DeltaSparkSessionExtension",
            )
            .config(
                "spark.sql.catalog.spark_catalog",
                "org.apache.spark.sql.delta.catalog.DeltaCatalog",
            )
            .config("spark.sql.shuffle.partitions", "2")
            .config("spark.local.dir", "C:/spark-temp")
        )

        _streaming_spark = (
            configure_spark_with_delta_pip(builder).getOrCreate()
        )

        _streaming_spark.sparkContext.setLogLevel("ERROR")

    return _streaming_spark


# =====================================================
# BATCH MATCHING - UNCHANGED
# =====================================================

class MatchResultListView(generics.ListAPIView):
    serializer_class = MatchResultSerializer
    permission_classes = [IsCandidateOrAdministrator]

    def get_queryset(self):
        queryset = MatchResult.objects.filter(
            cv__user=self.request.user
        ).select_related("cv", "job")

        cv_id = self.request.query_params.get("cv")

        if cv_id:
            queryset = queryset.filter(cv_id=cv_id)

        return queryset


class GenerateRecommendationsView(APIView):
    permission_classes = [IsCandidateOrAdministrator]

    def post(self, request):
        cv_id = request.data.get("cv_id")
        country = request.data.get("country")
        candidate_location = request.data.get("candidate_location")
        top_n = request.data.get("top_n", 10)

        try:
            cv_id = int(cv_id)
        except (TypeError, ValueError):
            return Response(
                {"error": "cv_id est obligatoire et doit être un entier."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            top_n = int(top_n)

            if not 1 <= top_n <= 50:
                raise ValueError

        except (TypeError, ValueError):
            return Response(
                {"error": "top_n doit être compris entre 1 et 50."},
                status=status.HTTP_400_BAD_REQUEST,
            )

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

        jobs = Job.objects.all()

        if country:
            jobs = jobs.filter(country__iexact=country)

        results = []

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
                logger.exception("Batch matching failed for a job")
                continue

        results.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        best_results = results[:top_n]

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
            "mode": "batch",
            "cv_id": cv.id,
            "cv_filename": cv.original_filename,
            "total_jobs_analyzed": jobs.count(),
            "total_recommendations": len(best_results),
            "results": MatchResultSerializer(
                saved_results,
                many=True,
            ).data,
        }, status=status.HTTP_200_OK)


# =====================================================
# STREAMING MATCHING - QUALITY FILTERING
# =====================================================

class StreamingRecommendationsView(APIView):
    permission_classes = [IsCandidateOrAdministrator]

    def post(self, request):
        cv_id = request.data.get("cv_id")
        country = request.data.get("country")
        candidate_location = request.data.get("candidate_location")
        contract_type = request.data.get("contract_type")
        search = request.data.get("search")
        top_n = request.data.get("top_n", 10)

        try:
            cv_id = int(cv_id)
            top_n = int(top_n)

            if not 1 <= top_n <= 50:
                raise ValueError

        except (TypeError, ValueError):
            return Response(
                {"error": "cv_id invalide ou top_n doit être entre 1 et 50."},
                status=status.HTTP_400_BAD_REQUEST,
            )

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

        if not STREAMING_SILVER_PATH.exists():
            logger.error("Streaming Silver dataset is unavailable")
            return Response(
                {"error": "Streaming Silver est introuvable."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            spark = get_streaming_spark()

            df = (
                spark.read
                .format("delta")
                .load(str(STREAMING_SILVER_PATH))
            )

            required_fields = [
                "title",
                "company",
                "job_location",
                "offer_type",
                "description",
                "url",
            ]

            valid_condition = lit(True)

            for field in required_fields:
                clean_value = lower(trim(coalesce(col(field), lit(""))))

                valid_condition = (
                    valid_condition
                    & (clean_value != "")
                    & (~clean_value.isin(*INVALID_VALUES))
                )

            valid_condition = (
                valid_condition
                & lower(trim(col("url"))).startswith("http")
            )

            df = df.filter(valid_condition)

            # Current streaming source contains Moroccan offers only.
            if country and country.strip().lower() not in (
                "all",
                "tous",
                "maroc",
                "morocco",
            ):
                return Response({
                    "message": (
                        "La source Streaming actuelle contient "
                        "uniquement des offres du Maroc."
                    ),
                    "mode": "streaming",
                    "results": [],
                    "total_jobs_analyzed": 0,
                    "total_recommendations": 0,
                }, status=status.HTTP_200_OK)

            if candidate_location and candidate_location.strip():
                location_value = candidate_location.strip().lower()

                df = df.filter(
                    lower(trim(col("job_location"))).contains(
                        location_value
                    )
                )

            if contract_type and contract_type.strip():
                contract_value = contract_type.strip().lower()

                df = df.filter(
                    lower(trim(col("offer_type"))).contains(
                        contract_value
                    )
                )

            if search and search.strip():
                search_value = search.strip().lower()

                searchable = lower(
                    concat_ws(
                        " ",
                        coalesce(col("title"), lit("")),
                        coalesce(col("description"), lit("")),
                        coalesce(col("company"), lit("")),
                        coalesce(col("job_location"), lit("")),
                        coalesce(col("offer_type"), lit("")),
                    )
                )

                df = df.filter(searchable.contains(search_value))

            total_valid_jobs = df.count()

            candidate_rows = (
                df.select(
                    "job_id",
                    "title",
                    "company",
                    "job_location",
                    "offer_type",
                    "url",
                    "description",
                    "posted_at",
                    "published_at",
                )
                .limit(MAX_STREAMING_CANDIDATES)
                .collect()
            )

            results = []

            for row in candidate_rows:
                title = (row["title"] or "").strip()
                description = (row["description"] or "").strip()
                company = (row["company"] or "").strip()
                job_location = (row["job_location"] or "").strip()
                offer_type = (row["offer_type"] or "").strip()
                job_url = (row["url"] or "").strip()

                job_text = f"{title} {description}".strip()

                if not job_text:
                    continue

                try:
                    match = calculate_match_score(
                        cv_text=cv.extracted_text,
                        job_text=job_text,
                        candidate_location=candidate_location,
                        job_location=job_location,
                    )

                    if not match.get("required_skills"):
                        continue

                    results.append({
                        "job_id": str(row["job_id"]),
                        "job_title": title,
                        "title": title,
                        "description": description,
                        "company": company,
                        "job_location": job_location,
                        "location": job_location,
                        "job_country": "Morocco",
                        "country": "Morocco",
                        "offer_type": offer_type,
                        "job_url": job_url,
                        "url": job_url,
                        "salary": None,
                        "posted_at": (
                            str(row["posted_at"])
                            if row["posted_at"] is not None
                            else None
                        ),
                        "published_at": (
                            str(row["published_at"])
                            if row["published_at"] is not None
                            else None
                        ),
                        "score": match["match_score"],
                        "match_score": match["match_score"],
                        "matched_skills": match["matched_skills"],
                        "missing_skills": match["missing_skills"],
                        "explanation": (
                            f"{match['recommendation']}. "
                            f"Score: {match['match_score']}%. "
                            f"Components: {match['components']}"
                        ),
                    })

                except Exception:
                    logger.exception("Streaming matching failed for a candidate offer")
                    continue

            results.sort(
                key=lambda item: item["score"],
                reverse=True,
            )

            best_results = results[:top_n]

            return Response({
                "message": (
                    "Streaming recommendations generated successfully."
                ),
                "mode": "streaming",
                "cv_id": cv.id,
                "cv_filename": cv.original_filename,
                "total_jobs_analyzed": total_valid_jobs,
                "total_recommendations": len(best_results),
                "results": best_results,
            }, status=status.HTTP_200_OK)

        except Exception:
            logger.exception("Streaming recommendations failed")
            return Response(
                {
                    "error": (
                        "Impossible de lire ou traiter Streaming Silver."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )


# =====================================================
# CV ADVISOR - EXISTING IMPLEMENTATION
# =====================================================

class CVAdvisorView(APIView):
    permission_classes = [IsCandidateOrAdministrator]

    def post(self, request):
        cv_id = request.data.get("cv_id")
        job_id = request.data.get("job_id")
        language = request.data.get("language", "French")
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

        try:
            cv_id = int(cv_id)
            job_id = int(job_id)

        except (TypeError, ValueError):
            return Response(
                {
                    "error": (
                        "cv_id et job_id sont obligatoires "
                        "et doivent être des entiers."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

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
                {
                    "error": (
                        "Cette offre ne contient pas "
                        "de description exploitable."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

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
            logger.exception("CV Advisor recommendation generation failed")
            return Response(
                {
                    "error": (
                        "Impossible de générer les recommandations AI. "
                        "Vérifiez la configuration du service IA et réessayez."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )