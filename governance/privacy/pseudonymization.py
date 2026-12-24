import os
import hmac
import hashlib


def pseudonymize(identifier: str) -> str:
    """
    Generate a stable pseudonymous identifier using HMAC-SHA256.
    The secret must be supplied through PSEUDONYMIZATION_SECRET.
    """

    if not identifier or not identifier.strip():
        raise ValueError("Identifier cannot be empty")

    secret = os.environ.get("PSEUDONYMIZATION_SECRET")

    if not secret:
        raise RuntimeError(
            "PSEUDONYMIZATION_SECRET environment variable is missing"
        )

    digest = hmac.new(
        secret.encode("utf-8"),
        identifier.strip().encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return digest


if __name__ == "__main__":
    print("Pseudonymization module ready.")
    print("No personal data processed.")
