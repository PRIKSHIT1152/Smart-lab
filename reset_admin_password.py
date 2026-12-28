from getpass import getpass

from app.database import SessionLocal
from app.models.user import User
from app.core.security import hash_password


db = SessionLocal()

try:
    username = "Prikshit_tyagi"

    user = db.query(User).filter(
        User.username == username,
        User.role == "admin"
    ).first()

    if not user:
        print("Admin account not found.")
    else:
        password = getpass("Enter new admin password: ")
        confirm = getpass("Confirm new password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")

        elif password != confirm:
            print("Passwords do not match.")

        else:
            user.password_hash = hash_password(password)
            db.commit()
            print("Admin password changed successfully!")

finally:
    db.close()