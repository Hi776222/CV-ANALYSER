
import os
import requests
from pathlib import Path
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[4]
ENV_FILE = PROJECT_ROOT / "backend" / ".env"

load_dotenv(ENV_FILE, override=False)

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


def generate_json_advice(system_prompt: str, user_prompt: str) -> dict:
    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing from backend/.env")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "response_format": {"type": "json_object"},
        "max_completion_tokens": 4096,
    }

    response = requests.post(
        GROQ_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=(10, 60),
    )

    response.raise_for_status()

    result = response.json()
    content = result["choices"][0]["message"]["content"]

    import json
    advice = json.loads(content)

    if not isinstance(advice, dict):
        raise ValueError("Groq response must be a JSON object.")

    return advice
