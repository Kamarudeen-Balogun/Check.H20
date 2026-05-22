from pathlib import Path

from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().with_name(".env"))

import argparse
import os

from app import app
from models import db, User


def create_or_promote_admin(username: str, password: str, email: str | None = None) -> None:
    with app.app_context():
        db.create_all()

        user = User.query.filter_by(username=username).first()
        if user is None:
            user = User(username=username, email=email, role="admin")
            user.set_password(password)
            db.session.add(user)
        else:
            user.role = "admin"
            if email:
                user.email = email
            user.set_password(password)

        db.session.commit()
        print(f"Admin ready: {user.username} ({user.role})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote a WaterCheck admin account.")
    parser.add_argument("--username", default=os.environ.get("ADMIN_USERNAME"), help="Admin username")
    parser.add_argument("--password", default=os.environ.get("ADMIN_PASSWORD"), help="Admin password")
    parser.add_argument("--email", default=os.environ.get("ADMIN_EMAIL"), help="Optional admin email")
    args = parser.parse_args()

    if not args.username or not args.password:
        raise SystemExit("Provide --username and --password, or set ADMIN_USERNAME and ADMIN_PASSWORD.")

    create_or_promote_admin(args.username, args.password, args.email)


if __name__ == "__main__":
    main()