"""
Booking Data Access Layer (DAL)

Encapsulates all database operations for Booking model.
Handles booking lifecycle: creation, approval, conflict detection, and cancellation.
Uses SQLAlchemy ORM exclusively - no raw SQL.
"""

from typing import Optional, List, Tuple
from datetime import datetime
from sqlalchemy import and_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from flask import current_app

from src.models.booking import Booking
from src.models.resource import Resource
from src.models.user import User


def get_db():
    """Get database instance from current app."""
    return current_app.extensions['sqlalchemy']


class BookingDAL:
    """Data Access Layer for Booking model operations."""

    # ==================== CREATE OPERATIONS ====================

    @staticmethod
    def create_booking(
        resource_id: int,
        requester_id: int,
        start_datetime: datetime,
        end_datetime: datetime,
        special_requests: Optional[str] = None,
        status: str = 'pending'
    ) -> Optional[Booking]:
        """
        Create a new booking with conflict checking.

        Args:
            resource_id: ID of resource to book
            requester_id: ID of user making booking
            start_datetime: Start time of booking
            end_datetime: End time of booking  
            special_requests: Optional special requests

        Returns:
            Booking: Created booking object or None if creation failed

        Raises:
            ValueError: If resource/requester invalid, dates invalid, or conflict exists
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            print(f"[DEBUG] Starting create_booking: resource_id={resource_id}, requester_id={requester_id}, start={start_datetime}, end={end_datetime}")
            current_app.logger.info(f"Starting create_booking: resource_id={resource_id}, requester_id={requester_id}, start={start_datetime}, end={end_datetime}")
            
            # Validate resource exists and is published
            resource = db.session.get(Resource, resource_id)
            if not resource:
                raise ValueError(f"Resource with ID {resource_id} not found")
            if resource.status != 'published':
                raise ValueError(f"Cannot book unpublished resource (status: {resource.status})")

            # Validate requester exists
            requester = db.session.get(User, requester_id)
            if not requester:
                raise ValueError(f"User with ID {requester_id} not found")

            # Validate dates
            if start_datetime >= end_datetime:
                raise ValueError("Start datetime must be before end datetime")
            if start_datetime < datetime.utcnow():
                raise ValueError("Cannot book in the past")

            # Check for conflicts
            conflicts = BookingDAL.check_conflict(resource_id, start_datetime, end_datetime)
            if conflicts:
                conflict_times = ", ".join([f"{c.start_datetime} to {c.end_datetime}" for c in conflicts])
                raise ValueError(f"Time slot conflicts with existing bookings: {conflict_times}")

            # Create booking
            booking = Booking(
                resource_id=resource_id,
                requester_id=requester_id,
                start_datetime=start_datetime,
                end_datetime=end_datetime,
                requester_notes=special_requests.strip() if special_requests else None,
                status=status
            )
            
            db.session.add(booking)
            db.session.commit()
            
            current_app.logger.info(f"Booking created successfully - ID: {booking.booking_id}")
            print(f"[DEBUG] Booking created successfully - ID: {booking.booking_id}")
            return booking
            
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"Integrity error creating booking: {str(e)}")
            raise SQLAlchemyError(f"Database integrity error: {str(e)}")
        except ValueError as e:
            db.session.rollback()
            current_app.logger.error(f"Validation error creating booking: {str(e)}")
            raise e
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Unexpected error creating booking: {str(e)}")
            raise SQLAlchemyError(f"Error creating booking: {str(e)}")

    # ==================== READ OPERATIONS ====================

    @staticmethod
    def check_conflict(
        resource_id: int, 
        start_datetime: datetime, 
        end_datetime: datetime,
        exclude_booking_id: Optional[int] = None
    ) -> List[Booking]:
        """
        Check for booking conflicts with a given time range.

        Args:
            resource_id: Resource to check conflicts for
            start_datetime: Start time of proposed booking
            end_datetime: End time of proposed booking
            exclude_booking_id: Optional booking ID to exclude from conflict check (for edits)

        Returns:
            List of conflicting Booking objects (empty if no conflicts)

        Note:
            - Time boundaries are EXCLUSIVE for end times (can book exactly when another ends)
            - If resource doesn't exist, query returns empty list (no false positives)
            - Always use this before creating or updating bookings
        """
        try:
            db = get_db()
            # Active statuses that can cause conflicts
            active_statuses = ['approved', 'pending']

            # Base query: find bookings for this resource in active states
            stmt = select(Booking).where(
                and_(
                    Booking.resource_id == resource_id,
                    Booking.status.in_(active_statuses)
                )
            )

            # Exclude specific booking (for edit operations)
            if exclude_booking_id is not None:
                stmt = stmt.where(Booking.booking_id != exclude_booking_id)

            # Get all potentially conflicting bookings
            existing_bookings = db.session.execute(stmt).scalars().all()

            # Filter to actual conflicts using overlap detection
            conflicts = []
            for booking in existing_bookings:
                # No overlap if: existing ends before new starts OR existing starts after new ends
                # Otherwise there IS an overlap (conflict)
                if not (booking.end_datetime <= start_datetime or 
                        booking.start_datetime >= end_datetime):
                    conflicts.append(booking)

            return conflicts

        except Exception as e:
            raise SQLAlchemyError(f"Error checking conflicts: {str(e)}")

    @staticmethod
    def get_booking(booking_id: int) -> Optional[Booking]:
        """
        Get a booking by ID.

        Args:
            booking_id: ID of booking to retrieve

        Returns:
            Booking object, or None if not found
        """
        try:
            db = get_db()
            return db.session.get(Booking, booking_id)
        except Exception as e:
            raise SQLAlchemyError(f"Error retrieving booking: {str(e)}")

    @staticmethod
    def get_bookings_for_resource(resource_id: int) -> List[Booking]:
        """
        Get all bookings for a specific resource.

        Args:
            resource_id: ID of resource

        Returns:
            List of Booking objects (empty list if none found)
        """
        try:
            db = get_db()
            stmt = select(Booking).where(
                Booking.resource_id == resource_id
            ).order_by(Booking.start_datetime.asc())
            results = db.session.execute(stmt).scalars().all()
            return results
        except Exception as e:
            raise SQLAlchemyError(f"Error retrieving resource bookings: {str(e)}")

    @staticmethod
    def get_bookings_for_user(user_id: int, status: Optional[str] = None) -> List[Booking]:
        """
        Get all bookings made by a specific user.

        Args:
            user_id: ID of user
            status: Optional status filter (pending, approved, rejected, cancelled, completed)

        Returns:
            List of Booking objects
        """
        try:
            print(f"[DEBUG] get_bookings_for_user called for user_id: {user_id}")
            db = get_db()
            print(f"[DEBUG] get_db() successful, db: {db}")
            stmt = select(Booking).where(Booking.requester_id == user_id)
            if status:
                stmt = stmt.where(Booking.status == status)
            stmt = stmt.order_by(Booking.start_datetime.desc())
            results = db.session.execute(stmt).scalars().all()
            return results
        except Exception as e:
            raise SQLAlchemyError(f"Error retrieving user bookings: {str(e)}")

    @staticmethod
    def get_pending_bookings() -> List[Booking]:
        """
        Get all pending bookings awaiting approval.

        Returns:
            List of pending Booking objects
        """
        try:
            db = get_db()
            stmt = select(Booking).where(Booking.status == 'pending').order_by(
                Booking.created_at.asc()
            )
            results = db.session.execute(stmt).scalars().all()
            return results
        except Exception as e:
            raise SQLAlchemyError(f"Error retrieving pending bookings: {str(e)}")

    # ==================== UPDATE OPERATIONS ====================

    @staticmethod
    def approve_booking(booking_id: int) -> bool:
        """
        Approve a pending booking.

        Args:
            booking_id: ID of booking to approve

        Returns:
            True if approved successfully, False otherwise
        """
        try:
            db = get_db()
            # Get the booking
            booking = db.session.get(Booking, booking_id)
            if not booking:
                return False

            booking.approve()
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error approving booking {booking_id}: {str(e)}")
            return False

    @staticmethod
    def reject_booking(booking_id: int) -> bool:
        """
        Reject a pending booking.

        Args:
            booking_id: ID of booking to reject

        Returns:
            True if rejected successfully, False otherwise
        """
        try:
            db = get_db()
            # Get the booking
            booking = db.session.get(Booking, booking_id)
            if not booking:
                return False

            booking.reject("Rejected by administrator")
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error rejecting booking {booking_id}: {str(e)}")
            return False

    @staticmethod
    def cancel_booking(booking_id: int) -> Optional[Booking]:
        """
        Cancel an active booking.

        Args:
            booking_id: ID of booking to cancel

        Returns:
            Updated Booking object, or None if not found

        Raises:
            ValueError: If booking cannot be cancelled
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            booking = db.session.get(Booking, booking_id)
            if not booking:
                return None
            if booking.status == 'completed':
                raise ValueError("Cannot cancel completed booking")

            booking.cancel()
            db.session.commit()
            return booking
            
        except ValueError as e:
            raise e
        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error cancelling booking: {str(e)}")

    @staticmethod
    def complete_booking(booking_id: int) -> Optional[Booking]:
        """
        Mark a booking as completed.

        Args:
            booking_id: ID of booking to complete

        Returns:
            Updated Booking object, or None if not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            booking = db.session.get(Booking, booking_id)
            if not booking:
                return None

            booking.complete()
            db.session.commit()
            return booking
            
        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error completing booking: {str(e)}")

    @staticmethod
    def get_bookings_by_criteria(filters: dict, date_range: tuple = None) -> List[Booking]:
        """
        Get bookings based on multiple criteria with optional date range filtering.

        Args:
            filters: Dictionary of filter criteria (requester_id, resource_id, status, etc.)
            date_range: Optional tuple of (start_date, end_date) for filtering

        Returns:
            List of Booking objects matching criteria

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            query = db.session.query(Booking)
            
            # Apply filters
            for key, value in filters.items():
                if hasattr(Booking, key):
                    query = query.filter(getattr(Booking, key) == value)
            
            # Apply date range filtering if provided
            if date_range:
                start_date, end_date = date_range
                if start_date:
                    query = query.filter(Booking.start_datetime >= start_date)
                if end_date:
                    query = query.filter(Booking.end_datetime <= end_date)
            
            # Order by start datetime
            query = query.order_by(Booking.start_datetime)
            
            return query.all()
            
        except Exception as e:
            current_app.logger.error(f"Error getting bookings by criteria {filters}: {str(e)}")
            raise SQLAlchemyError(f"Error retrieving bookings: {str(e)}")