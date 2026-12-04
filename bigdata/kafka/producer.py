
"""
Kafka Producer - Smart CV Analyzer

Lit les offres nettoyées depuis jobs_clean.csv
et les envoie progressivement vers Kafka.
"""

import csv
import json
import time
from pathlib import Path

from kafka import KafkaProducer
from kafka.errors import KafkaError


# ==========================================
# CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[2]

CSV_FILE = ROOT_DIR / "data" / "processed" / "jobs_clean.csv"

KAFKA_SERVER = "localhost:9092"
TOPIC_NAME = "job-postings"

# Pour le premier test, on envoie seulement 10 offres.
MAX_MESSAGES = 10

# Délai entre deux offres (simulation du streaming).
DELAY_SECONDS = 1


# ==========================================
# KAFKA PRODUCER
# ==========================================

def create_producer():

    return KafkaProducer(
        bootstrap_servers=KAFKA_SERVER,

        value_serializer=lambda value: json.dumps(
            value,
            ensure_ascii=False
        ).encode("utf-8"),

        key_serializer=lambda key: key.encode("utf-8"),

        acks="all",
        retries=3
    )


# ==========================================
# SEND JOBS TO KAFKA
# ==========================================

def send_jobs():

    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"Dataset introuvable : {CSV_FILE}"
        )

    producer = create_producer()

    sent_count = 0

    try:

        with open(
            CSV_FILE,
            mode="r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            for job in reader:

                if MAX_MESSAGES is not None:
                    if sent_count >= MAX_MESSAGES:
                        break

                job_id = job.get("job_id")

                if not job_id:
                    continue

                # Envoi de l'offre sous format JSON
                future = producer.send(
                    TOPIC_NAME,
                    key=str(job_id),
                    value=job
                )

                # Attendre la confirmation Kafka
                metadata = future.get(timeout=10)

                sent_count += 1

                print(
                    f"[SENT] Job ID: {job_id} | "
                    f"Topic: {metadata.topic} | "
                    f"Partition: {metadata.partition} | "
                    f"Offset: {metadata.offset}"
                )

                time.sleep(DELAY_SECONDS)

        producer.flush()

        print("\n================================")
        print("STREAMING TERMINÉ")
        print(f"Total des offres envoyées : {sent_count}")
        print("================================")

    except KafkaError as error:

        print(f"Erreur Kafka : {error}")
        raise

    finally:

        producer.close()


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    print("SMART CV ANALYZER - KAFKA PRODUCER")
    print("----------------------------------")

    send_jobs()
