"""Small Gemini connectivity test."""

import os
import sys

from dotenv import load_dotenv


def main() -> int:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY is not set. Copy backend/.env.example to backend/.env.")
        return 1

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents="Reply with exactly: SaveWatt Gemini connection OK",
        )
        print(response.text.strip())
        return 0
    except Exception as exc:
        print(f"Gemini connection failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
