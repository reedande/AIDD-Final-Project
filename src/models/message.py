"""
Message Model
Represents a message in a communication thread between users.
Supports threaded conversations for discussions about bookings and resources.
"""
from datetime import datetime
from app import db


class Message(db.Model):
    """
    Message model for user communication.
    
    Messages are organized into threads (thread_id) to group related conversations.
    """
    
    __tablename__ = 'messages'
    
    # Primary Key
    message_id = db.Column(db.Integer, primary_key=True)
    
    # Thread Organization
    thread_id = db.Column(db.Integer, nullable=False, index=True)  # Groups messages by conversation
    
    # Foreign Keys
    sender_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False, index=True)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False, index=True)
    
    # Message Content
    subject = db.Column(db.String(200), nullable=True)  # Optional subject line
    content = db.Column(db.Text, nullable=False)  # Message body
    
    # Status
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    
    # Audit Fields
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    edited_at = db.Column(db.DateTime, nullable=True)
    
    # Optional Context
    related_resource_id = db.Column(db.Integer, db.ForeignKey('resources.resource_id'), nullable=True)
    related_booking_id = db.Column(db.Integer, db.ForeignKey('bookings.booking_id'), nullable=True)
    
    def mark_as_read(self):
        """Mark message as read."""
        self.is_read = True
    
    def mark_as_unread(self):
        """Mark message as unread."""
        self.is_read = False
    
    def get_thread_messages(self):
        """
        Get all messages in this thread.
        
        Returns:
            list: All Message objects in this thread, ordered by timestamp
        """
        return Message.query.filter_by(thread_id=self.thread_id).order_by(Message.timestamp).all()
    
    def get_conversation_partner(self, current_user_id):
        """
        Get the other user in the conversation.
        
        Args:
            current_user_id (int): Current user's ID
            
        Returns:
            int: The other user's ID
        """
        return self.receiver_id if self.sender_id == current_user_id else self.sender_id
    
    def __repr__(self):
        return f'<Message {self.message_id} from {self.sender_id}>'
    
    def __str__(self):
        return f'{self.subject or "No subject"} - {self.timestamp.strftime("%Y-%m-%d %H:%M")}'
