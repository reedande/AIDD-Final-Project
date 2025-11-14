"""
User Model
Represents a user account with authentication and role-based access.
Implements Flask-Login UserMixin for session management.
"""
from datetime import datetime
from app import db, bcrypt
from flask_login import UserMixin


class User(UserMixin, db.Model):
    """
    User model with authentication.
    
    Roles:
    - 'student': Can request bookings, leave reviews
    - 'staff': Can approve bookings, post resources
    - 'admin': Full administrative access
    """
    
    __tablename__ = 'users'
    
    # Primary Key
    user_id = db.Column(db.Integer, primary_key=True)
    
    # User Information
    name = db.Column(db.String(120), nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Role and Department
    role = db.Column(db.String(20), nullable=False, default='student')  # student, staff, admin
    department = db.Column(db.String(120), nullable=True)
    
    # Profile
    profile_image = db.Column(db.String(255), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    
    # Audit Fields
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    
    # Status
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    
    # Relationships
    resources = db.relationship('Resource', backref='owner', lazy='dynamic', foreign_keys='Resource.owner_id')
    bookings = db.relationship('Booking', backref='requester', lazy='dynamic', foreign_keys='Booking.requester_id')
    messages_sent = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy='dynamic')
    messages_received = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver', lazy='dynamic')
    reviews = db.relationship('Review', backref='reviewer', lazy='dynamic', foreign_keys='Review.reviewer_id')
    
    def get_id(self):
        """Return user ID for Flask-Login."""
        return str(self.user_id)
    
    def set_password(self, password):
        """
        Hash and set user password using bcrypt.
        
        Args:
            password (str): Plain text password
        """
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        """
        Verify password against stored hash.
        
        Args:
            password (str): Plain text password to verify
            
        Returns:
            bool: True if password matches, False otherwise
        """
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """Check if user has admin role."""
        return self.role == 'admin'
    
    def is_staff(self):
        """Check if user has staff role."""
        return self.role == 'staff'
    
    def is_student(self):
        """Check if user has student role."""
        return self.role == 'student'
    
    def can_approve_bookings(self):
        """Check if user can approve bookings (staff or admin)."""
        return self.role in ['staff', 'admin']
    
    def can_post_resources(self):
        """Check if user can post resources (staff or admin)."""
        return self.role in ['staff', 'admin']
    
    def update_last_login(self):
        """Update last login timestamp."""
        self.last_login = datetime.utcnow()
    
    def __repr__(self):
        return f'<User {self.user_id}: {self.email}>'
    
    def __str__(self):
        return self.name
