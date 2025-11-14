"""
Message Data Access Layer (DAL)

Encapsulates all database operations for Message model.
Handles message creation, thread management, and message retrieval.
Uses SQLAlchemy ORM exclusively - no raw SQL.
"""

from typing import Optional, List, Tuple
from datetime import datetime
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from flask import current_app

from src.models.message import Message
from src.models.user import User
from src.models.resource import Resource
from src.models.booking import Booking


def get_db():
    """Get database instance from current app."""
    return current_app.extensions['sqlalchemy']


class MessageDAL:
    """Data Access Layer for Message model operations."""

    # ==================== THREAD OPERATIONS ====================

    @staticmethod
    def create_thread(
        sender_id: int,
        receiver_id: int,
        subject: Optional[str] = None,
        related_resource_id: Optional[int] = None,
        related_booking_id: Optional[int] = None
    ) -> Optional[int]:
        """
        Create a new message thread.

        A thread is uniquely identified by a pair of users (sender, receiver).
        Messages in a thread are sorted by timestamp.

        Args:
            sender_id: ID of user initiating the thread
            receiver_id: ID of user receiving the message
            subject: Optional subject line for the thread
            related_resource_id: Optional resource this message relates to
            related_booking_id: Optional booking this message relates to

        Returns:
            thread_id of newly created thread, or None if error

        Raises:
            ValueError: If users invalid or same user
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            # Validate users
            if sender_id == receiver_id:
                raise ValueError("Cannot send message to yourself")

            sender = db.session.get(User, sender_id)
            if not sender:
                raise ValueError(f"Sender with ID {sender_id} not found")

            receiver = db.session.get(User, receiver_id)
            if not receiver:
                raise ValueError(f"Receiver with ID {receiver_id} not found")

            # Validate optional relationships
            if related_resource_id:
                resource = db.session.get(Resource, related_resource_id)
                if not resource:
                    raise ValueError(f"Resource with ID {related_resource_id} not found")

            if related_booking_id:
                booking = db.session.get(Booking, related_booking_id)
                if not booking:
                    raise ValueError(f"Booking with ID {related_booking_id} not found")

            # Create initial message (first message in thread establishes it)
            # We'll use the timestamp as a pseudo thread_id for now
            # In a full system, you might want a separate threads table
            # For simplicity, we use sender_id + receiver_id + timestamp combination
            thread_id = int(datetime.utcnow().timestamp() * 1000)

            return thread_id

        except (ValueError, SQLAlchemyError):
            raise
        except Exception as e:
            raise SQLAlchemyError(f"Unexpected error creating thread: {str(e)}")

    @staticmethod
    def get_thread_id(user_id_1: int, user_id_2: int) -> Optional[int]:
        """
        Get existing thread ID between two users.

        Args:
            user_id_1: First user ID
            user_id_2: Second user ID

        Returns:
            Thread ID if exists, None otherwise
        """
        try:
            db = get_db()
            # Find messages between these two users
            # Thread is identified by messages where both users are sender/receiver
            stmt = select(Message).where(
                or_(
                    and_(
                        Message.sender_id == user_id_1,
                        Message.receiver_id == user_id_2
                    ),
                    and_(
                        Message.sender_id == user_id_2,
                        Message.receiver_id == user_id_1
                    )
                )
            )
            message = db.session.execute(stmt).scalars().first()

            return message.thread_id if message else None

        except Exception as e:
            raise SQLAlchemyError(f"Error getting thread ID: {str(e)}")

    # ==================== CREATE OPERATIONS ====================

    @staticmethod
    def create_message(
        sender_id: int,
        receiver_id: int,
        content: str,
        subject: Optional[str] = None,
        thread_id: Optional[int] = None,
        related_resource_id: Optional[int] = None,
        related_booking_id: Optional[int] = None
    ) -> Optional[Message]:
        """
        Create a new message in a thread.

        This is the primary messaging function. Creates a message and automatically
        manages thread creation if needed.

        Args:
            sender_id: ID of message sender
            receiver_id: ID of message receiver
            content: Message body text (required, max 5000 chars)
            subject: Optional subject line (max 200 chars)
            thread_id: Optional existing thread ID. If not provided, creates new thread
            related_resource_id: Optional resource this relates to
            related_booking_id: Optional booking this relates to

        Returns:
            Created Message object, or None if error

        Raises:
            ValueError: If validation fails
            SQLAlchemyError: If database error occurs

        Example:
            >>> message = MessageDAL.create_message(
            ...     sender_id=5,
            ...     receiver_id=10,
            ...     content="Is this room available on Friday?",
            ...     subject="Room Availability Question",
            ...     related_resource_id=1
            ... )
        """
        try:
            db = get_db()
            # Validate users
            if sender_id == receiver_id:
                raise ValueError("Cannot send message to yourself")

            sender = db.session.get(User, sender_id)
            if not sender:
                raise ValueError(f"Sender with ID {sender_id} not found")

            receiver = db.session.get(User, receiver_id)
            if not receiver:
                raise ValueError(f"Receiver with ID {receiver_id} not found")

            # Validate content
            content = content.strip() if content else ""
            if not content:
                raise ValueError("Message content is required")
            if len(content) > 5000:
                raise ValueError("Message content must be 5000 characters or less")

            # Validate subject
            if subject:
                subject = subject.strip()
                if len(subject) > 200:
                    raise ValueError("Subject must be 200 characters or less")
            else:
                subject = None

            # Validate optional relationships
            if related_resource_id:
                resource = db.session.get(Resource, related_resource_id)
                if not resource:
                    raise ValueError(f"Resource with ID {related_resource_id} not found")

            if related_booking_id:
                booking = db.session.get(Booking, related_booking_id)
                if not booking:
                    raise ValueError(f"Booking with ID {related_booking_id} not found")

            # Get or create thread
            if not thread_id:
                # Check if thread already exists between these users
                thread_id = MessageDAL.get_thread_id(sender_id, receiver_id)
                if not thread_id:
                    # Create new thread
                    thread_id = MessageDAL.create_thread(
                        sender_id=sender_id,
                        receiver_id=receiver_id,
                        subject=subject,
                        related_resource_id=related_resource_id,
                        related_booking_id=related_booking_id
                    )

            # Create message
            message = Message(
                thread_id=thread_id,
                sender_id=sender_id,
                receiver_id=receiver_id,
                content=content,
                subject=subject,
                related_resource_id=related_resource_id,
                related_booking_id=related_booking_id
            )

            db.session.add(message)
            db.session.commit()
            return message

        except IntegrityError as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Failed to create message: {str(e)}")
        except (ValueError, SQLAlchemyError):
            db.session.rollback()
            raise
        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Unexpected error creating message: {str(e)}")

    # ==================== READ OPERATIONS ====================

    @staticmethod
    def get_message_by_id(message_id: int) -> Optional[Message]:
        """
        Retrieve message by ID.

        Args:
            message_id: ID of message to retrieve

        Returns:
            Message object, or None if not found
        """
        try:
            db = get_db()
            return db.session.get(Message, message_id)
        except Exception as e:
            raise SQLAlchemyError(f"Error retrieving message: {str(e)}")

    @staticmethod
    def get_thread(
        thread_id: int,
        user_id: Optional[int] = None
    ) -> List[Message]:
        """
        Get all messages in a thread.

        Optionally filters to only messages the user participates in.

        Args:
            thread_id: ID of thread to retrieve
            user_id: Optional user ID to verify participation (for access control)

        Returns:
            List of Message objects in thread, ordered by timestamp

        Raises:
            ValueError: If user_id provided and doesn't participate in thread
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = select(Message).where(Message.thread_id == thread_id)

            # Verify user participation if provided
            if user_id is not None:
                first_message = db.session.execute(stmt).scalars().first()
                if not first_message:
                    return []

                is_participant = (
                    first_message.sender_id == user_id or
                    first_message.receiver_id == user_id
                )

                if not is_participant:
                    raise ValueError(f"User {user_id} is not a participant in this thread")

            # Get all messages in thread, ordered by timestamp
            messages = db.session.execute(stmt.order_by(Message.timestamp.asc())).scalars().all()

            return messages

        except ValueError:
            raise
        except Exception as e:
            raise SQLAlchemyError(f"Error retrieving thread: {str(e)}")

    @staticmethod
    def get_threads_for_user(user_id: int) -> List[Tuple[int, Message]]:
        """
        Get all message threads for a user.

        Returns list of (thread_id, last_message) tuples for all threads
        the user participates in.

        Args:
            user_id: ID of user

        Returns:
            List of (thread_id, last_message) tuples

        Example:
            >>> threads = MessageDAL.get_threads_for_user(5)
            >>> for thread_id, last_msg in threads:
            ...     print(f"Thread {thread_id}: {last_msg.content[:50]}")
        """
        try:
            db = get_db()
            # Get all distinct thread IDs where user is sender or receiver
            stmt = select(Message.thread_id).where(
                or_(
                    Message.sender_id == user_id,
                    Message.receiver_id == user_id
                )
            ).distinct()
            
            threads = db.session.execute(stmt).all()

            result = []
            for (thread_id,) in threads:
                # Get last message in each thread
                last_stmt = select(Message).where(
                    Message.thread_id == thread_id
                ).order_by(Message.timestamp.desc())
                last_message = db.session.execute(last_stmt).scalars().first()

                if last_message:
                    result.append((thread_id, last_message))

            return result

        except Exception as e:
            raise SQLAlchemyError(f"Error retrieving threads for user: {str(e)}")

    @staticmethod
    def get_unread_count(user_id: int) -> int:
        """
        Get count of unread messages for a user.

        Args:
            user_id: ID of user

        Returns:
            Count of unread messages

        Example:
            >>> count = MessageDAL.get_unread_count(5)
            >>> print(f"You have {count} unread messages")
        """
        try:
            db = get_db()
            stmt = select(Message).where(
                and_(
                    Message.receiver_id == user_id,
                    Message.is_read == False
                )
            )
            results = db.session.execute(stmt).scalars().all()
            return len(results)

        except Exception as e:
            raise SQLAlchemyError(f"Error counting unread messages: {str(e)}")

    @staticmethod
    def get_recent_unread_messages(user_id: int, limit: int = 5) -> List[dict]:
        """
        Get recent unread messages for a user with sender information.

        Args:
            user_id: ID of user (message receiver)
            limit: Maximum number of messages to return (default 5)

        Returns:
            List of dictionaries containing message and sender info:
            [
                {
                    'message_id': int,
                    'content': str,
                    'timestamp': datetime,
                    'sender_name': str,
                    'sender_id': int,
                    'thread_id': int,
                    'subject': str
                }
            ]

        Example:
            >>> recent = MessageDAL.get_recent_unread_messages(5, limit=3)
            >>> for msg in recent:
            ...     print(f"From {msg['sender_name']}: {msg['content'][:50]}...")
        """
        try:
            db = get_db()
            
            # Join Message with User to get sender information
            stmt = (
                select(Message, User.name.label('sender_name'))
                .join(User, Message.sender_id == User.user_id)
                .where(
                    and_(
                        Message.receiver_id == user_id,
                        Message.is_read == False
                    )
                )
                .order_by(Message.timestamp.desc())
                .limit(limit)
            )
            
            results = db.session.execute(stmt).all()
            
            messages = []
            for message, sender_name in results:
                messages.append({
                    'message_id': message.message_id,
                    'content': message.content,
                    'timestamp': message.timestamp,
                    'sender_name': sender_name,
                    'sender_id': message.sender_id,
                    'thread_id': message.thread_id,
                    'subject': message.subject or 'No Subject'
                })
            
            return messages

        except Exception as e:
            raise SQLAlchemyError(f"Error getting recent unread messages: {str(e)}")

    @staticmethod
    def get_thread_with_user(
        user_id: int,
        conversation_user_id: int
    ) -> List[Message]:
        """
        Get conversation thread between two specific users.

        Args:
            user_id: Current user ID
            conversation_user_id: ID of other user

        Returns:
            List of messages between these two users

        Raises:
            ValueError: If no conversation exists between users
        """
        try:
            db = get_db()
            stmt = select(Message).where(
                or_(
                    and_(
                        Message.sender_id == user_id,
                        Message.receiver_id == conversation_user_id
                    ),
                    and_(
                        Message.sender_id == conversation_user_id,
                        Message.receiver_id == user_id
                    )
                )
            ).order_by(Message.timestamp.asc())
            
            messages = db.session.execute(stmt).scalars().all()

            if not messages:
                raise ValueError(f"No conversation exists between users {user_id} and {conversation_user_id}")

            return messages

        except ValueError:
            raise
        except Exception as e:
            raise SQLAlchemyError(f"Error retrieving thread with user: {str(e)}")

    # ==================== UPDATE OPERATIONS ====================

    @staticmethod
    def mark_message_as_read(message_id: int) -> Optional[Message]:
        """
        Mark a message as read.

        Args:
            message_id: ID of message

        Returns:
            Updated Message object, or None if not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            message = db.session.get(Message, message_id)
            if not message:
                return None

            message.mark_as_read()
            db.session.commit()
            return message

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error marking message as read: {str(e)}")

    @staticmethod
    def mark_thread_as_read(thread_id: int, user_id: int) -> int:
        """
        Mark all messages in a thread as read for a specific user.

        Args:
            thread_id: ID of thread
            user_id: ID of user (receiver only)

        Returns:
            Count of messages marked as read

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = select(Message).where(
                and_(
                    Message.thread_id == thread_id,
                    Message.receiver_id == user_id,
                    Message.is_read == False
                )
            )
            messages = db.session.execute(stmt).scalars().all()

            count = 0
            for message in messages:
                message.mark_as_read()
                count += 1

            if count > 0:
                db.session.commit()

            return count

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error marking thread as read: {str(e)}")

    # ==================== DELETE OPERATIONS ====================

    @staticmethod
    def delete_message(message_id: int) -> bool:
        """
        Hard delete a message.

        Args:
            message_id: ID of message to delete

        Returns:
            True if deleted, False if not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            message = db.session.get(Message, message_id)
            if not message:
                return False

            db.session.delete(message)
            db.session.commit()
            return True

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error deleting message: {str(e)}")

    @staticmethod
    def delete_thread(thread_id: int) -> int:
        """
        Hard delete all messages in a thread.

        Args:
            thread_id: ID of thread to delete

        Returns:
            Count of messages deleted

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = select(Message).where(Message.thread_id == thread_id)
            messages = db.session.execute(stmt).scalars().all()
            count = len(messages)

            for message in messages:
                db.session.delete(message)

            if count > 0:
                db.session.commit()

            return count

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error deleting thread: {str(e)}")
