
import sys
import uuid
from getpass import getpass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

# Add backend directory to Python path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


def create_super_admin():
    from app.core.security import hash_password
    from app.database.connection import SessionLocal
    from app.database.models import User

    with SessionLocal() as db:
        try:
            # Check whether a Super Admin already exists.
            existing_admin = db.scalar(
                select(User.id)
                .where(User.role == "SUPER_ADMIN")
                .limit(1)
            )

            if existing_admin:
                print("A Super Admin account already exists.")
                return

            email = input("Enter Super Admin email: ").strip().lower()

            if "@" not in email or len(email) > 320:
                print("Invalid email address.")
                return

            password = getpass("Enter admin password: ")
            confirm_password = getpass("Confirm admin password: ")

            if len(password) < 12:
                print("Password must contain at least 12 characters.")
                return

            if password != confirm_password:
                print("Passwords do not match.")
                return

            admin = User(
                id=uuid.uuid4(),
                email=email,
                password_hash=hash_password(password),
                role="SUPER_ADMIN",
                is_active=True,
            )

            db.add(admin)
            db.commit()

            print("\nSuper Admin created successfully.")
            print("Email:", email)
            print("Role: SUPER_ADMIN")
            print("Active: True")

        except IntegrityError:
            db.rollback()
            print("Account creation failed: email may already exist.")

        except SQLAlchemyError:
            db.rollback()
            print("Database operation failed. Check server logs.")


if __name__ == "__main__":
    create_super_admin()
