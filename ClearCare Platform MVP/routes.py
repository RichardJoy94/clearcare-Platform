## routes.py

from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import User, Tenant
from auth import Auth
from validation_service import ValidationService
from sqlalchemy.orm import scoped_session, sessionmaker
from your_database_setup import engine  # Adjust the import based on your project structure
from typing import Dict, Any

# Create a Blueprint for the application routes
app_routes = Blueprint('app_routes', __name__)

# Initialize the database session and Auth service
Session = scoped_session(sessionmaker(bind=engine))
auth_service = Auth(Session())
validation_service = ValidationService()

@app_routes.route('/login', methods=['POST'])
def login() -> Dict[str, Any]:
    """Handles user login.

    Returns:
        Dict[str, Any]: A response containing the login status.
    """
    data: Dict[str, str] = request.get_json()
    username: str = data.get('username', '')
    password: str = data.get('password', '')

    if auth_service.login(username, password):
        return jsonify({"message": "Login successful"}), 200
    return jsonify({"message": "Invalid credentials"}), 401

@app_routes.route('/logout', methods=['POST'])
@login_required
def logout() -> Dict[str, str]:
    """Handles user logout.

    Returns:
        Dict[str, str]: A response confirming logout.
    """
    auth_service.logout()
    return jsonify({"message": "Logout successful"}), 200

@app_routes.route('/validate', methods=['POST'])
@login_required
def validate_data() -> Dict[str, Any]:
    """Validates data sent by the user.

    Returns:
        Dict[str, Any]: A response indicating the validation result.
    """
    data: Dict[str, Any] = request.get_json()
    is_valid: bool = validation_service.validate_data(data)

    if is_valid:
        return jsonify({"message": "Data is valid"}), 200
    return jsonify({"message": "Data is invalid"}), 400

@app_routes.route('/tenants', methods=['GET'])
@login_required
def get_tenants() -> Dict[str, Any]:
    """Retrieves all tenants.

    Returns:
        Dict[str, Any]: A list of tenants or a message if none are found.
    """
    tenants: list[Tenant] = auth_service.session.query(Tenant).all()
    if not tenants:
        return jsonify({"message": "No tenants found"}), 404
    return jsonify([{"id": tenant.id, "name": tenant.name, "url": tenant.url} for tenant in tenants]), 200
