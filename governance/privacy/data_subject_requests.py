import json
from datetime import datetime, timezone
from pathlib import Path


REQUEST_FILE = (
    Path(__file__).resolve().parent
    / "requests_registry.jsonl"
)

ALLOWED_REQUEST_TYPES = {
    "access",
    "rectification",
    "deletion",
    "objection",
}


def register_request(
    subject_reference: str,
    request_type: str,
) -> dict:
    """
    Register a data-subject request.
    This module records the request only.
    It does not delete or modify personal data.
    """

    if not subject_reference:
        raise ValueError("A pseudonymous subject reference is required")

    if request_type not in ALLOWED_REQUEST_TYPES:
        raise ValueError("Unsupported request type")

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "subject_reference": subject_reference,
        "request_type": request_type,
        "status": "RECEIVED_PENDING_REVIEW",
        "execution": "NOT_EXECUTED",
    }

    REQUEST_FILE.parent.mkdir(parents=True, exist_ok=True)

    with REQUEST_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")

    return record


if __name__ == "__main__":
    print("Data subject request module ready.")
    print("No request registered and no data deleted.")
