import logging
import sys
import os
import getpass  # For secure password input

# Add the project root to Python path
sys.path.append(os.getcwd())

from sqlmodel import Session, select
from typing import Optional
from app.core.database import engine
from app.models.user import User
from app.core.security import get_password_hash

# Setup simple logging
logging.basicConfig(level=logging.INFO, format='%(message)s') # Cleaner output
logger = logging.getLogger(__name__)

def create_superuser(username: str, email: Optional[str], password: str):
    """
    Creates a Superuser in the database.
    """
    with Session(engine) as session:
        # 1. Check if user already exists
        statement = select(User).where(User.username == username)
        existing_user = session.exec(statement).first()

        if existing_user:
            logger.warning(f"\n⚠️  User '{username}' already exists. Operation aborted.")
            return

        # 2. Create New Superuser
        new_superuser = User(
            username=username,
            email=email, # Can be None
            hashed_password=get_password_hash(password),
            is_active=True,
            is_superuser=True
        )

        session.add(new_superuser)
        session.commit()
        
        logger.info(f"\n✅ Superuser '{username}' created successfully!")

if __name__ == "__main__":
    print("\n--- 🔐 Create Admin Superuser ---")
    
    # 1. Username (Required)
    while True:
        username = input("Username: ").strip()
        if username:
            break
        print("Error: Username is required.")

    # 2. Email (Optional)
    email_input = input("Email (optional, press Enter to skip): ").strip()
    email = email_input if email_input else None

    # 3. Password (Required & Hidden)
    while True:
        password = getpass.getpass("Password: ").strip()
        confirm_password = getpass.getpass("Password (again): ").strip()
        
        if not password:
            print("Error: Password cannot be empty.")
            continue
            
        if password != confirm_password:
            print("Error: Passwords do not match. Please try again.")
            continue
        
        break

    # 4. Execute
    try:
        create_superuser(username, email, password)
    except Exception as e:
        logger.error(f"\n❌ Error creating user: {e}")
        sys.exit(1)