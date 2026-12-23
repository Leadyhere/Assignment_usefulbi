"""Create local demo configuration without printing or replacing existing secrets."""

from pathlib import Path
import secrets


def main():
    root = Path(__file__).resolve().parents[1]
    target = root / ".env"
    if not target.exists():
        content = (root / ".env.example").read_text(encoding="utf-8")
        for placeholder in (
            "replace_me_locally",
            "replace_with_at_least_32_random_characters",
            "replace_with_at_least_12_characters",
            "replace_with_another_12_characters",
        ):
            content = content.replace(placeholder, secrets.token_urlsafe(32))
        target.write_text(content, encoding="utf-8")
        print("Created .env with random demo credentials. Keep it private.")
    else:
        print("Existing .env preserved. Verify required keys against .env.example.")


if __name__ == "__main__":
    main()
