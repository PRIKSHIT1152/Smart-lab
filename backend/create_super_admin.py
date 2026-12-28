from getpass import getpass

from app.database import SessionLocal
from app.models.user import User
from app.core.security import hash_password


def create_super_admin():

    db = SessionLocal()

    try:
        print("\nSMART LAB - SUPER ADMIN SETUP")
        print("--------------------------------")

        full_name = input("Full Name: ").strip()
        username = input("Username: ").strip()

        if len(full_name) < 2:
            print("Full name must contain at least 2 characters.")
            return

        if len(username) < 4:
            print("Username must contain at least 4 characters.")
            return

        existing = db.query(User).filter(
            User.username == username
        ).first()

        if existing:
            print("This username already exists.")
            return

        password = getpass("Create Password: ")
        confirm_password = getpass("Confirm Password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        user = User(
            full_name=full_name,
            username=username,
            password_hash=hash_password(password),
            role="super_admin",
            lab_id=None,
            is_active=True
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        print("\nSUPER ADMIN CREATED SUCCESSFULLY")
        print("User ID:", user.id)
        print("Username:", user.username)
        print("Role:", user.role)
        print("Lab ID:", user.lab_id)

    except Exception as error:
        db.rollback()
        print("Unable to create Super Admin.")
        print("Error:", str(error))

    finally:
        db.close()


if __name__ == "__main__":
    create_super_admin()