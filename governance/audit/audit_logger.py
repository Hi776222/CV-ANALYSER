import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


AUDIT_FILE = (
    Path(__file__).resolve().parent
    / "audit"
    / "security_events.jsonl"
)

ALLOWED_EVENTS = {
    "login_success",
    "login_failure",
    "access_granted",
    "access_denied",
    "cv_view",
    "cv_export",
    "data_deletion_requested",
    "role_created",
    "role_updated",
    "role_assigned",
    "configuration_changed",
}


def log_event(
    event: str,
    actor_id: str,
    resource: str,
    outcome: str,
    details: Optional[str] = None,
) -> None:
    """
    Enregistre un événement de sécurité sans stocker
    de CV, mot de passe, token ou donnée personnelle brute.
    """

    if event not in ALLOWED_EVENTS:
        raise ValueError("Unsupported audit event")

    if outcome not in {"success", "failure", "denied"}:
        raise ValueError("Invalid outcome")

    if not actor_id or not resource:
        raise ValueError("actor_id and resource are required")

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "actor_id": actor_id,
        "resource": resource,
        "outcome": outcome,
    }

    if details:
        record["details"] = details[:300]

    AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with AUDIT_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    print("Audit logger module ready.")
    print(f"Audit destination: {AUDIT_FILE}")
