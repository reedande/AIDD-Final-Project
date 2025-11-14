"""
Review Model
Represents a review/rating of a resource after booking completion.
"""
from datetime import datetime
from app import db


class Review(db.Model):
    """
    Review model for resource ratings and feedback.
    
    Reviews can only be submitted after a booking is completed.
    Contains 1-5 star ratings and optional text feedback.
    """
    
    __tablename__ = 'reviews'
    
    # Primary Key
    review_id = db.Column(db.Integer, primary_key=True)
    
    # Foreign Keys
    resource_id = db.Column(db.Integer, db.ForeignKey('resources.resource_id'), nullable=False, index=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False, index=True)
    
    # Review Content
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    comment = db.Column(db.Text, nullable=True)  # Optional feedback
    
    # Moderation
    is_flagged = db.Column(db.Boolean, nullable=False, default=False)  # For admin review
    flag_reason = db.Column(db.String(200), nullable=True)  # Why it was flagged
    is_approved = db.Column(db.Boolean, nullable=False, default=True)  # Default to approved, admins can hide
    
    # Audit Fields
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    edited_at = db.Column(db.DateTime, nullable=True)
    
    def validate_rating(self):
        """
        Validate that rating is between 1-5.
        
        Returns:
            bool: True if valid, False otherwise
        """
        return isinstance(self.rating, int) and 1 <= self.rating <= 5
    
    def get_star_display(self):
        """
        Get star display representation.
        
        Returns:
            str: Stars representation (e.g., "★★★★☆")
        """
        filled = "★" * self.rating
        empty = "☆" * (5 - self.rating)
        return filled + empty
    
    def flag_for_review(self, reason):
        """
        Flag review for admin moderation.
        
        Args:
            reason (str): Reason for flagging
        """
        self.is_flagged = True
        self.flag_reason = reason
    
    def unflag(self):
        """Remove flag from review."""
        self.is_flagged = False
        self.flag_reason = None
    
    def hide(self):
        """Hide review from public view (admin action)."""
        self.is_approved = False
    
    def unhide(self):
        """Show review publicly (admin action)."""
        self.is_approved = True
    
    def is_visible(self):
        """Check if review is visible to public."""
        return self.is_approved and not self.is_flagged
    
    def __repr__(self):
        return f'<Review {self.review_id}: {self.rating}/5>'
    
    def __str__(self):
        return f'{self.rating}/5 stars - {self.timestamp.strftime("%Y-%m-%d")}'
