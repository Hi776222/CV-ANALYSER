import csv
import json

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils.dateparse import parse_datetime

from jobs.models import Job


class Command(BaseCommand):
    help = "Import job postings from the cleaned CSV into PostgreSQL."

    def add_arguments(self, parser):
        default_file = (
            settings.BASE_DIR.parent
            / "data"
            / "processed"
            / "jobs_clean.csv"
        )

        parser.add_argument(
            "--file",
            type=str,
            default=str(default_file),
            help="Path to the cleaned jobs CSV file.",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["file"])

        if not csv_path.exists():
            raise CommandError(f"CSV file not found: {csv_path}")

        jobs_to_create = []
        skipped_rows = 0
        invalid_dates = 0

        self.stdout.write(f"Reading: {csv_path}")

        try:
            with csv_path.open(
                mode="r",
                encoding="utf-8-sig",
                newline="",
            ) as csv_file:

                reader = csv.DictReader(csv_file)

                required_columns = {
                    "job_id",
                    "title",
                    "company",
                    "company_domain",
                    "location",
                    "location_data",
                    "country",
                    "description",
                    "url",
                    "category",
                    "seniority",
                    "language",
                    "salary",
                    "contract_type",
                    "posted_at",
                    "offer_type",
                    "source_dataset",
                }

                if not reader.fieldnames or not required_columns.issubset(
                    set(reader.fieldnames)
                ):
                    raise CommandError(
                        "CSV does not contain all required columns."
                    )

                for row in reader:
                    source_job_id = (row.get("job_id") or "").strip()
                    title = (row.get("title") or "").strip()

                    if not source_job_id or not title:
                        skipped_rows += 1
                        continue

                    location_data = None
                    raw_location_data = (
                        row.get("location_data") or ""
                    ).strip()

                    if raw_location_data:
                        try:
                            location_data = json.loads(raw_location_data)
                        except json.JSONDecodeError:
                            location_data = None

                    posted_at = None
                    raw_date = (row.get("posted_at") or "").strip()

                    if raw_date:
                        try:
                            posted_at = parse_datetime(raw_date)
                        except ValueError:
                            posted_at = None

                        if posted_at is None:
                            invalid_dates += 1

                    offer_type = (
                        row.get("offer_type") or "Job"
                    ).strip()

                    if offer_type not in {"Job", "Internship"}:
                        offer_type = "Job"

                    jobs_to_create.append(
                        Job(
                            source_job_id=source_job_id,
                            title=title,
                            company=(row.get("company") or "").strip() or None,
                            company_domain=(
                                row.get("company_domain") or ""
                            ).strip() or None,
                            location=(row.get("location") or "").strip() or None,
                            location_data=location_data,
                            country=(row.get("country") or "").strip() or None,
                            description=row.get("description") or "",
                            url=(row.get("url") or "").strip() or None,
                            category=(row.get("category") or "").strip() or None,
                            seniority=(row.get("seniority") or "").strip() or None,
                            language=(row.get("language") or "").strip() or None,
                            salary=(row.get("salary") or "").strip() or None,
                            contract_type=(
                                row.get("contract_type") or ""
                            ).strip() or None,
                            posted_at=posted_at,
                            offer_type=offer_type,
                            source_dataset=(
                                row.get("source_dataset") or ""
                            ).strip() or None,
                        )
                    )

        except (OSError, UnicodeError) as error:
            raise CommandError(f"Could not read CSV: {error}") from error

        if not jobs_to_create:
            self.stdout.write(
                self.style.WARNING("No valid jobs found in the CSV.")
            )
            return

        source_ids = [job.source_job_id for job in jobs_to_create]

        existing_ids = set(
            Job.objects.filter(
                source_job_id__in=source_ids
            ).values_list("source_job_id", flat=True)
        )

        new_jobs = [
            job
            for job in jobs_to_create
            if job.source_job_id not in existing_ids
        ]

        Job.objects.bulk_create(
            new_jobs,
            batch_size=500,
            ignore_conflicts=True,
        )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Import completed. New jobs attempted: {len(new_jobs)}"
            )
        )
        self.stdout.write(f"Already existing jobs: {len(existing_ids)}")
        self.stdout.write(f"Skipped invalid rows: {skipped_rows}")
        self.stdout.write(f"Invalid or missing dates: {invalid_dates}")
        self.stdout.write(f"Total jobs in PostgreSQL: {Job.objects.count()}")
