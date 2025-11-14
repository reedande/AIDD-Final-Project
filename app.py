"""
Campus Resource Hub - Main Application Factory
Flask application factory pattern implementation with SQLite database,
Flask-Login integration, and blueprint registration.
"""
import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect
from config import config


# Initialize Flask extensions
db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()
csrf = CSRFProtect()


def create_app(config_name=None):
    """
    Application factory function to create and configure the Flask application.
    
    Args:
        config_name (str): Environment configuration name ('development', 'testing', 'production').
                          Defaults to FLASK_ENV environment variable or 'development'.
    
    Returns:
        Flask: Configured Flask application instance.
    """
    
    # Determine configuration
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config.get(config_name, config['default']))
    
    # Initialize Flask extensions with app
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    csrf.init_app(app)
    
    # Configure login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    login_manager.session_protection = 'strong'  # Strong session protection
    app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour
    app.config['SESSION_REFRESH_EACH_REQUEST'] = True  # Refresh session on each request
    
    # Register user loader for Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        """Load user by ID for Flask-Login session management."""
        try:
            from src.models.user import User
            return db.session.get(User, int(user_id))
        except Exception:
            return None
    
    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Register database context and CLI commands
    register_database_commands(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Register template filters
    register_template_filters(app)
    
    return app


def register_database_commands(app):
    """Register database initialization and management commands."""
    
    @app.before_request
    def create_tables():
        """Create database tables if they don't exist."""
        db.create_all()
    
    @app.cli.command()
    def init_db():
        """Initialize the database."""
        db.create_all()
        print('Database initialized successfully.')
    
    @app.cli.command()
    def drop_db():
        """Drop all database tables."""
        if input('Are you sure? (y/n): ').lower() == 'y':
            db.drop_all()
            print('Database dropped.')
        else:
            print('Cancelled.')
    
    @app.cli.command()
    def seed_db():
        """Seed the database with sample data."""
        from src.models import User, Resource
        
        if User.query.first() is not None:
            print('Database already seeded.')
            return
        
        # Create admin user
        admin = User(
            name='Admin User',
            email='admin@example.com',
            role='admin'
        )
        admin.set_password('admin123')
        
        # Create staff user
        staff = User(
            name='Staff Member',
            email='staff@example.com',
            role='staff'
        )
        staff.set_password('staff123')
        
        # Create student user
        student = User(
            name='Student User',
            email='student@example.com',
            role='student'
        )
        student.set_password('student123')
        
        db.session.add_all([admin, staff, student])
        db.session.commit()
        
        print('Database seeded with sample users.')


def register_blueprints(app):
    """Register Flask blueprints for modular route organization."""
    
    # Import blueprints
    from src.controllers.auth import auth_bp
    from src.controllers.main import main_bp
    from src.controllers.resources import resources_bp
    from src.controllers.bookings import bookings_bp
    from src.controllers.messages import messages_bp
    from src.controllers.reviews import reviews_bp
    from src.controllers.admin import admin_bp
    from src.controllers.concierge import concierge_bp
    
    # Register blueprints with URL prefixes
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(resources_bp, url_prefix='/resources')
    app.register_blueprint(bookings_bp, url_prefix='/bookings')
    app.register_blueprint(messages_bp, url_prefix='/messages')
    app.register_blueprint(reviews_bp, url_prefix='/reviews')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(concierge_bp)


def register_error_handlers(app):
    """Register global error handlers."""
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        from flask import render_template
        return render_template('base.html'), 404
    
    @app.errorhandler(403)
    def forbidden(error):
        """Handle 403 errors."""
        return {
            'error': 'Forbidden',
            'message': 'You do not have permission to access this resource.',
            'status': 403
        }, 403
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        db.session.rollback()
        return {
            'error': 'Internal Server Error',
            'message': 'An unexpected error occurred.',
            'status': 500
        }, 500


def register_template_filters(app):
    """Register custom Jinja2 template filters."""
    
    @app.template_filter('datetime')
    def format_datetime(value, fmt='%Y-%m-%d %H:%M'):
        """Format datetime object to string."""
        if value is None:
            return ''
        return value.strftime(fmt)
    
    @app.template_filter('date')
    def format_date(value, fmt='%Y-%m-%d'):
        """Format date object to string."""
        if value is None:
            return ''
        return value.strftime(fmt)
    
    @app.template_filter('parse_images')
    def parse_images(value):
        """Parse JSON image array from database."""
        if not value:
            return []
        try:
            import json
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return []

    # Add CSRF token to template context
    @app.context_processor
    def inject_csrf_token():
        """Inject CSRF token into all templates."""
        from flask_wtf.csrf import generate_csrf
        return dict(csrf_token=generate_csrf)

    # Add notification data to template context
    @app.context_processor
    def inject_notifications():
        """Inject notification data into all templates."""
        from flask_login import current_user
        from src.data_access.message_dal import MessageDAL
        from sqlalchemy.exc import SQLAlchemyError
        
        if not current_user.is_authenticated:
            return dict(notifications={'unread_count': 0, 'recent_messages': []})
        
        try:
            unread_count = MessageDAL.get_unread_count(current_user.user_id)
            recent_messages = []
            
            if unread_count > 0:
                # Get recent unread messages (limit to 5 for notification)
                recent_messages = MessageDAL.get_recent_unread_messages(current_user.user_id, limit=5)
                
            return dict(notifications={
                'unread_count': unread_count,
                'recent_messages': recent_messages
            })
        except (SQLAlchemyError, Exception):
            # Fail gracefully - don't break the page if notifications fail
            return dict(notifications={'unread_count': 0, 'recent_messages': []})


if __name__ == '__main__':
    # Create application instance
    app = create_app()
    
    # Add debug route directly to app for testing
    @app.route('/debug-booking-db')
    def debug_booking_db():
        try:
            from src.models.booking import Booking
            from src.models.user import User
            from src.models.resource import Resource
            from flask_login import current_user
            
            # Get counts
            user_count = User.query.count()
            resource_count = Resource.query.count() 
            booking_count = Booking.query.count()
            
            # Get current user info
            if current_user.is_authenticated:
                current_user_info = f"ID: {current_user.user_id}, Name: {current_user.name}"
                user_bookings = Booking.query.filter_by(requester_id=current_user.user_id).count()
            else:
                current_user_info = "Not logged in"
                user_bookings = 0
                
            return f"""
            <h2>Debug Database Info:</h2>
            <p>Users: {user_count}</p>
            <p>Resources: {resource_count}</p>
            <p>Bookings: {booking_count}</p>
            <p>Current User: {current_user_info}</p>
            <p>Current User Bookings: {user_bookings}</p>
            """
        except Exception as e:
            return f"Error: {str(e)}"
    
    @app.route('/test-simple')
    def test_simple():
        return "SIMPLE TEST WORKS!"
    
    # Run development server
    # Note: use_reloader=False prevents module reload issues with Flask-SQLAlchemy
    # in development. The debugger will still work for error inspection.
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
