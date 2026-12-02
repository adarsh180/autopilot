"""One-time interactive helper to generate a YouTube OAuth2 refresh token for automated uploads."""

from __future__ import annotations

import json
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    secret_file = ROOT / "client_secret.json"
    if not secret_file.exists():
        print(
            "Missing client_secret.json!\n"
            "1. Open Google Cloud Console -> APIs & Services -> Credentials\n"
            "2. Enable 'YouTube Data API v3'\n"
            "3. Create OAuth 2.0 Client ID (Desktop App)\n"
            f"4. Download JSON and save it to: {secret_file}\n"
            "5. Re-run: python scripts/setup_youtube_auth.py"
        )
        return

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

    raw = json.loads(secret_file.read_text(encoding="utf-8"))
    cfg = raw.get("installed") or raw.get("web") or {}

    print("\n=== Copy these into .env AND your GitHub Repository Secrets ===")
    print(f"YOUTUBE_CLIENT_ID={cfg.get('client_id', '')}")
    print(f"YOUTUBE_CLIENT_SECRET={cfg.get('client_secret', '')}")
    print(f"YOUTUBE_REFRESH_TOKEN={creds.refresh_token}")
    print("=================================================================\n")


if __name__ == "__main__":
    main()
