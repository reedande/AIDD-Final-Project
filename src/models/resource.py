"""
Resource Model
Represents a campus resource that can be booked (study room, equipment, lab, etc.)
"""
from datetime import datetime
from app import db


class Resource(db.Model):
    """
    Resource model for campus resources.
    
    A resource can be a study room, lab equipment, tutoring service, event space, etc.
    Resources go through a lifecycle: draft → published → archived
    """
    
    __tablename__ = 'resources'
    
    # Primary Key
    resource_id = db.Column(db.Integer, primary_key=True)
    
    # Foreign Key
    owner_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False, index=True)
    
    # Resource Information
    title = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(100), nullable=False, index=True)  # room, equipment, lab, space, tutoring, etc.
    location = db.Column(db.String(200), nullable=False, index=True)
    capacity = db.Column(db.Integer, nullable=True)  # Number of people or items
    
    # Media and Configuration
    images = db.Column(db.Text, nullable=True)  # JSON array of image paths or URLs
    availability_rules = db.Column(db.Text, nullable=True)  # JSON blob describing recurring availability
    
    # Status Lifecycle
    status = db.Column(db.String(20), nullable=False, default='draft', index=True)  # draft, published, archived
    
    # Audit Fields
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Approval and Rating
    requires_approval = db.Column(db.Boolean, nullable=False, default=False)  # Staff must approve bookings
    average_rating = db.Column(db.Float, nullable=True)  # Cached average rating
    
    # Relationships
    bookings = db.relationship('Booking', backref='resource', lazy='dynamic', cascade='all, delete-orphan')
    reviews = db.relationship('Review', backref='resource', lazy='dynamic', cascade='all, delete-orphan')
    
    def is_published(self):
        """Check if resource is published and visible."""
        return self.status == 'published'
    
    def is_archived(self):
        """Check if resource is archived."""
        return self.status == 'archived'
    
    def is_draft(self):
        """Check if resource is in draft state."""
        return self.status == 'draft'
    
    def publish(self):
        """Publish the resource."""
        self.status = 'published'
    
    def archive(self):
        """Archive the resource."""
        self.status = 'archived'
    
    def get_average_rating(self):
        """
        Calculate and return average rating from reviews.
        
        Returns:
            float: Average rating or None if no reviews
        """
        if not self.reviews:
            return None
        reviews = self.reviews.filter_by().all()
        if not reviews:
            return None
        total_rating = sum(r.rating for r in reviews)
        return round(total_rating / len(reviews), 2)
    
    def __repr__(self):
        return f'<Resource {self.resource_id}: {self.title}>'
    
    def __str__(self):
        return self.title
