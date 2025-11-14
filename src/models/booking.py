"""
Booking Model
Represents a booking/reservation of a resource with approval workflow and conflict detection.
"""
from datetime import datetime
from app import db


class Booking(db.Model):
    """
    Booking model for resource reservations.
    
    Booking lifecycle:
    - pending: Awaiting approval (if required)
    - approved: Confirmed reservation
    - rejected: Denied by staff/admin
    - cancelled: Cancelled by requester
    - completed: Booking fulfilled
    """
    
    __tablename__ = 'bookings'
    
    # Primary Key
    booking_id = db.Column(db.Integer, primary_key=True)
    
    # Foreign Keys
    resource_id = db.Column(db.Integer, db.ForeignKey('resources.resource_id'), nullable=False, index=True)
    requester_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False, index=True)
    
    # Booking Details
    start_datetime = db.Column(db.DateTime, nullable=False, index=True)
    end_datetime = db.Column(db.DateTime, nullable=False, index=True)
    
    # Status Workflow
    status = db.Column(db.String(20), nullable=False, default='pending', index=True)  
    # pending, approved, rejected, cancelled, completed
    
    # Notes and Audit
    notes = db.Column(db.Text, nullable=True)  # Admin notes for rejection or approval reasoning
    requester_notes = db.Column(db.Text, nullable=True)  # Requester notes about the booking
    
    # Audit Fields
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    approved_at = db.Column(db.DateTime, nullable=True)
    rejected_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    def is_approved(self):
        """Check if booking is approved."""
        return self.status == 'approved'
    
    def is_pending(self):
        """Check if booking is pending approval."""
        return self.status == 'pending'
    
    def is_rejected(self):
        """Check if booking was rejected."""
        return self.status == 'rejected'
    
    def is_cancelled(self):
        """Check if booking was cancelled."""
        return self.status == 'cancelled'
    
    def is_completed(self):
        """Check if booking was completed."""
        return self.status == 'completed'
    
    def approve(self, admin_notes=None):
        """
        Approve the booking.
        
        Args:
            admin_notes (str, optional): Approval notes from admin
        """
        self.status = 'approved'
        self.approved_at = datetime.utcnow()
        if admin_notes:
            self.notes = admin_notes
    
    def reject(self, reason):
        """
        Reject the booking.
        
        Args:
            reason (str): Reason for rejection
        """
        self.status = 'rejected'
        self.rejected_at = datetime.utcnow()
        self.notes = reason
    
    def cancel(self):
        """Cancel the booking."""
        if self.status != 'completed':
            self.status = 'cancelled'
    
    def complete(self):
        """Mark booking as completed."""
        self.status = 'completed'
        self.completed_at = datetime.utcnow()
    
    def get_duration_hours(self):
        """Calculate booking duration in hours."""
        delta = self.end_datetime - self.start_datetime
        return delta.total_seconds() / 3600
    
    def is_conflict_with(self, other_booking):
        """
        Check if this booking conflicts with another booking.
        
        Conflicts occur when:
        1. Both bookings are for the same resource
        2. Both are in active states (approved or pending)
        3. Their time ranges overlap
        
        Args:
            other_booking (Booking): Booking to check against
            
        Returns:
            bool: True if there's a conflict, False otherwise
        """
        # Different resources - no conflict
        if self.resource_id != other_booking.resource_id:
            return False
        
        # Check if both are in active states
        active_statuses = ['approved', 'pending']
        if self.status not in active_statuses or other_booking.status not in active_statuses:
            return False
        
        # Check for time overlap
        # No overlap if: self ends before other starts OR self starts after other ends
        return not (self.end_datetime <= other_booking.start_datetime or 
                   self.start_datetime >= other_booking.end_datetime)
    
    def find_conflicts(self):
        """
        Find all bookings that conflict with this one.
        
        Returns:
            list: List of conflicting Booking objects
        """
        all_bookings = Booking.query.filter_by(resource_id=self.resource_id).all()
        conflicts = [b for b in all_bookings if b.booking_id != self.booking_id and self.is_conflict_with(b)]
        return conflicts
    
    def __repr__(self):
        return f'<Booking {self.booking_id}: {self.status}>'
    
    def __str__(self):
        return f'Booking {self.booking_id} ({self.status})'
