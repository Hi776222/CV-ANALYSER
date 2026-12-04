
"""
Kafka Consumer - Smart CV Analyzer

Lit les offres envoyées dans le topic job-postings.Un Topic est une catégorie ou un canal 
dans Kafka où
 on stocke les messages qui appartiennent au même sujet.
"""

import json
from kafka import KafkaConsumer

KAFKA_SERVER = "localhost:9092"
TOPIC_NAME = "job-postings"


def create_consumer():
    return KafkaConsumer(
        TOPIC_NAME,
        bootstrap_servers=KAFKA_SERVER,
        group_id="smart-cv-analyzer-test-v2",
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        consumer_timeout_ms=5000,
        key_deserializer=lambda key: (
            key.decode("utf-8") if key else None
        ),
        value_deserializer=lambda value: json.loads(
            value.decode("utf-8")
        )
    )


def read_jobs():
    consumer = create_consumer()
    count = 0

    try:
        print("SMART CV ANALYZER - KAFKA CONSUMER")
        print("----------------------------------")

        for message in consumer:
            job = message.value
            count += 1

            print(f"\n[RECEIVED] Message {count}")
            print(f"Job ID    : {message.key}")
            print(f"Title     : {job.get('title')}")
            print(f"Company   : {job.get('company')}")
            print(f"Country   : {job.get('country')}")
            print(f"Offer type: {job.get('offer_type')}")
            print(f"Location  : {job.get('location')}")
            print(f"Offset    : {message.offset}")

        print("\n----------------------------------")
        print(f"Total des offres reçues : {count}")

    finally:
        consumer.close()


if __name__ == "__main__":
    read_jobs()
