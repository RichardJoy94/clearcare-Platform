## app.py

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from routes import app_routes
from config import Config

# Initialize the Flask application
class App:
    """Main application class for the Flask application."""

    def __init__(self) -> None:
        """Initializes the Flask application."""
        self.app: Flask = Flask(__name__)
        self.app.config.from_object(Config)
        self.db: SQLAlchemy = SQLAlchemy(self.app)
        self.login_manager: LoginManager = LoginManager(self.app)
        self.login_manager.login_view = Config.LOGIN_VIEW

        # Register blueprints
        self.app.register_blueprint(app_routes)

    def create_app(self) -> Flask:
        """Creates and configures the Flask application.

        Returns:
            Flask: The configured Flask application instance.
        """
        return self.app

# Create an instance of the App class
app_instance = App()
app = app_instance.create_app()

if __name__ == '__main__':
    # Run the application
    app.run(host='0.0.0.0', port=5000)
