"""Create .env with random passwords for the disposable pilot database (only if missing)."""

import secrets

from p2sql_pilot.config import ENV_FILE

KEYS = ("PILOT_ROOT_PASSWORD", "AGENT_FULL_PASSWORD", "AGENT_RO_PASSWORD")


def main() -> None:
    if ENV_FILE.exists():
        print(f"{ENV_FILE} already exists, left unchanged")
        return
    lines = [f"{key}={secrets.token_urlsafe(18)}" for key in KEYS]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Created {ENV_FILE} with {len(KEYS)} generated passwords")


if __name__ == "__main__":
    main()
