from getpass import getpass

from app.database import Base, engine, SessionLocal
from app.models.user import User
from app.core.security import hash_password


def main():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        print("\n===== SMART LAB ADMIN SETUP =====")

        username = input("Admin username: ").strip()
        full_name = input("Admin full name: ").strip()
        password = getpass("Admin password: ")
        confirm_password = getpass("Confirm password: ")

        if not username or not full_name:
            print("Username and name are required.")
            return

        if len(password) < 12:
            print("Password must be at least 12 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        existing_user = db.query(User).filter(
            User.username == username
        ).first()

        if existing_user:
            print("This username already exists.")
            return

        admin = User(
            full_name=full_name,
            username=username,
            password_hash=hash_password(password),
            role="admin",
            is_active=True
        )

        db.add(admin)
        db.commit()

        print("\nAdmin account created successfully!")

    finally:
        db.close()


if __name__ == "__main__":
    main()