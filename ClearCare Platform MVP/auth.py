## auth.py

from flask import request, jsonify
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from models import User
from sqlalchemy.orm import Session
from typing import Optional

# Initialize Flask-Login
login_manager = LoginManager()

class Auth:
    """Handles user authentication functionalities."""

    def __init__(self, session: Session) -> None:
        """Initializes the Auth class with a database session."""
        self.session: Session = session

    def login(self, username: str, password: str) -> bool:
        """Logs in a user by verifying credentials.

        Args:
            username (str): The username of the user.
            password (str): The password of the user.

        Returns:
            bool: True if login is successful, False otherwise.
        """
        user: Optional[User] = self.session.query(User).filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return True
        return False

    def logout(self) -> None:
        """Logs out the current user."""
        logout_user()

@login_manager.user_loader
def load_user(user_id: int) -> User:
    """Loads a user from the user ID.

    Args:
        user_id (int): The ID of the user.

    Returns:
        User: The user instance if found, None otherwise.
    """
    return User.query.get(int(user_id))

@login_manager.unauthorized_handler
def unauthorized() -> str:
    """Handles unauthorized access.

    Returns:
        str: A message indicating that the user is not authorized.
    """
    return jsonify({"message": "Unauthorized access"}), 401
