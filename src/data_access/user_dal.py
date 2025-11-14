"""
User Data Access Layer (DAL)

Encapsulates all database operations for User model.
Uses SQLAlchemy ORM exclusively - no raw SQL.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from functools import wraps
from sqlalchemy import and_, or_, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.models.user import User


def get_db():
    """Get the SQLAlchemy db instance from current app."""
    from flask import current_app
    if 'sqlalchemy' not in current_app.extensions:
        raise RuntimeError("SQLAlchemy not initialized with this app")
    return current_app.extensions['sqlalchemy']


def ensure_app_context(f):
    """Decorator to ensure database operations run within Flask app context."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Import here to avoid circular imports
        from flask import has_app_context
        
        if has_app_context():
            # Already in app context, just run the function
            return f(*args, **kwargs)
        else:
            # This shouldn't happen in normal request context
            raise RuntimeError(
                f"No Flask app context for {f.__name__}. "
                "This method must be called within a Flask request context or app context."
            )
    return decorated_function


class UserDAL:
    """Data Access Layer for User model operations."""

    # ==================== CREATE OPERATIONS ====================

    @staticmethod
    @ensure_app_context
    def create_user(
        name: str,
        email: str,
        password: str,
        role: str = 'student',
        department: Optional[str] = None,
        bio: Optional[str] = None
    ) -> Optional[User]:
        """
        Create a new user.

        Args:
            name: User's full name
            email: User's email (must be unique)
            password: Plain text password (will be hashed)
            role: User role ('student', 'staff', 'admin')
            department: Optional department
            bio: Optional biography

        Returns:
            Created User object, or None if email already exists

        Raises:
            ValueError: If role is invalid
            SQLAlchemyError: If database error occurs
        """
        # Validate role
        valid_roles = ['student', 'staff', 'admin']
        if role not in valid_roles:
            raise ValueError(f"Invalid role '{role}'. Must be one of: {valid_roles}")

        try:
            # Check if email already exists
            if UserDAL.get_user_by_email(email):
                return None  # Email already in use

            # Create new user
            user = User(
                name=name,
                email=email,
                role=role,
                department=department,
                bio=bio,
                is_active=True
            )

            # Hash password using User model's method
            user.set_password(password)

            # Add to session
            db = get_db()
            db.session.add(user)
            db.session.commit()

            return user

        except IntegrityError as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Failed to create user: {str(e)}")
        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Unexpected error creating user: {str(e)}")

    # ==================== READ OPERATIONS ====================

    @staticmethod
    @ensure_app_context
    def get_user_by_id(user_id: int) -> Optional[User]:
        """
        Retrieve user by ID.

        Args:
            user_id: User's ID

        Returns:
            User object if found, None otherwise
        """
        try:
            db = get_db()
            return db.session.get(User, user_id)
        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching user by ID: {str(e)}")

    @staticmethod
    @ensure_app_context
    def get_user_by_email(email: str) -> Optional[User]:
        """
        Retrieve user by email address.

        Args:
            email: User's email

        Returns:
            User object if found, None otherwise
        """
        try:
            db = get_db()
            stmt = select(User).where(User.email == email)
            return db.session.execute(stmt).scalar_one_or_none()
        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching user by email: {str(e)}")

    @staticmethod
    def get_all_users(active_only: bool = False) -> List[User]:
        """
        Retrieve all users.

        Args:
            active_only: If True, return only active users

        Returns:
            List of User objects
        """
        try:
            db = get_db()
            stmt = select(User)

            if active_only:
                stmt = stmt.where(User.is_active == True)

            stmt = stmt.order_by(User.created_at.desc())
            results = db.session.execute(stmt).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching users: {str(e)}")

    @staticmethod
    def get_users_by_role(role: str) -> List[User]:
        """
        Retrieve all users with a specific role.

        Args:
            role: Role to filter by ('student', 'staff', 'admin')

        Returns:
            List of User objects
        """
        try:
            valid_roles = ['student', 'staff', 'admin']
            if role not in valid_roles:
                raise ValueError(f"Invalid role '{role}'")

            db = get_db()
            stmt = select(User).where(User.role == role).order_by(User.created_at.desc())
            results = db.session.execute(stmt).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching users by role: {str(e)}")

    @staticmethod
    def get_users_by_department(department: str) -> List[User]:
        """
        Retrieve all users in a specific department.

        Args:
            department: Department name

        Returns:
            List of User objects
        """
        try:
            db = get_db()
            stmt = select(User).where(User.department == department).order_by(User.created_at.desc())
            results = db.session.execute(stmt).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching users by department: {str(e)}")

    @staticmethod
    def get_users_by_search(search_term: str) -> List[User]:
        """
        Search users by name or email.

        Args:
            search_term: Name or email to search for

        Returns:
            List of matching User objects
        """
        try:
            db = get_db()
            search_pattern = f"%{search_term}%"
            stmt = select(User).where(
                or_(
                    User.name.ilike(search_pattern),
                    User.email.ilike(search_pattern)
                )
            ).order_by(User.created_at.desc())
            results = db.session.execute(stmt).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error searching users: {str(e)}")

    @staticmethod
    def count_users(active_only: bool = False) -> int:
        """
        Count total users.

        Args:
            active_only: If True, count only active users

        Returns:
            Number of users
        """
        try:
            db = get_db()
            stmt = select(User)

            if active_only:
                stmt = stmt.where(User.is_active == True)

            results = db.session.execute(stmt).scalars().all()
            return len(results)

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error counting users: {str(e)}")

    # ==================== UPDATE OPERATIONS ====================

    @staticmethod
    def update_user(user_id: int, **kwargs) -> Optional[User]:
        """
        Update user fields.

        Args:
            user_id: User's primary key
            **kwargs: Fields to update (name, email, role, department, bio, etc.)

        Returns:
            Updated User object, or None if user not found

        Raises:
            ValueError: If invalid role provided
            IntegrityError: If email already in use
            SQLAlchemyError: If database error occurs
        """
        try:
            user = UserDAL.get_user_by_id(user_id)
            if not user:
                return None

            # Validate role if provided
            if 'role' in kwargs:
                valid_roles = ['student', 'staff', 'admin']
                if kwargs['role'] not in valid_roles:
                    raise ValueError(f"Invalid role '{kwargs['role']}'")

            # Update allowed fields
            allowed_fields = ['name', 'email', 'role', 'department', 'bio', 'is_active', 'profile_image']
            for field, value in kwargs.items():
                if field in allowed_fields:
                    setattr(user, field, value)

            db = get_db()
            db.session.commit()
            return user

        except IntegrityError as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Failed to update user (duplicate email?): {str(e)}")
        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Unexpected error updating user: {str(e)}")

    @staticmethod
    def update_password(user_id: int, new_password: str) -> Optional[User]:
        """
        Update user's password.

        Args:
            user_id: User's primary key
            new_password: New plain text password

        Returns:
            Updated User object, or None if user not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            user = UserDAL.get_user_by_id(user_id)
            if not user:
                return None

            user.set_password(new_password)
            db = get_db()
            db.session.commit()
            return user

        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Error updating password: {str(e)}")

    @staticmethod
    def update_last_login(user_id: int) -> Optional[User]:
        """
        Update user's last login timestamp.

        Args:
            user_id: User's primary key

        Returns:
            Updated User object, or None if user not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            user = UserDAL.get_user_by_id(user_id)
            if not user:
                return None

            user.update_last_login()
            db = get_db()
            db.session.commit()
            return user

        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Error updating last login: {str(e)}")

    @staticmethod
    def update_user_profile(
        user_id: int,
        name: Optional[str] = None,
        email: Optional[str] = None,
        role: Optional[str] = None,
        department: Optional[str] = None,
        bio: Optional[str] = None
    ) -> Optional[User]:
        """
        Update user's profile information.

        Args:
            user_id: User's primary key
            name: New name (optional)
            email: New email (optional)
            role: New role (optional) - 'student', 'staff', 'admin'
            department: New department (optional)
            bio: New biography (optional)

        Returns:
            Updated User object, or None if user not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            user = UserDAL.get_user_by_id(user_id)
            if not user:
                return None

            # Update only provided fields
            if name is not None:
                user.name = name
            if email is not None:
                user.email = email
            if role is not None:
                # Validate role
                valid_roles = ['student', 'staff', 'admin']
                if role not in valid_roles:
                    raise ValueError(f"Invalid role '{role}'. Must be one of: {valid_roles}")
                user.role = role
            if department is not None:
                user.department = department
            if bio is not None:
                user.bio = bio

            db = get_db()
            db.session.commit()
            return user

        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Error updating user profile: {str(e)}")

    @staticmethod
    def activate_user(user_id: int) -> Optional[User]:
        """
        Activate a user account.

        Args:
            user_id: User's primary key

        Returns:
            Updated User object, or None if user not found
        """
        return UserDAL.update_user(user_id, is_active=True)

    @staticmethod
    def deactivate_user(user_id: int) -> Optional[User]:
        """
        Deactivate a user account.

        Args:
            user_id: User's primary key

        Returns:
            Updated User object, or None if user not found
        """
        return UserDAL.update_user(user_id, is_active=False)

    @staticmethod
    def promote_to_staff(user_id: int) -> Optional[User]:
        """
        Promote user to staff role.

        Args:
            user_id: User's primary key

        Returns:
            Updated User object, or None if user not found
        """
        return UserDAL.update_user(user_id, role='staff')

    @staticmethod
    def promote_to_admin(user_id: int) -> Optional[User]:
        """
        Promote user to admin role.

        Args:
            user_id: User's primary key

        Returns:
            Updated User object, or None if user not found
        """
        return UserDAL.update_user(user_id, role='admin')

    @staticmethod
    def demote_to_student(user_id: int) -> Optional[User]:
        """
        Demote user to student role.

        Args:
            user_id: User's primary key

        Returns:
            Updated User object, or None if user not found
        """
        return UserDAL.update_user(user_id, role='student')

    # ==================== DELETE OPERATIONS ====================

    @staticmethod
    def delete_user(user_id: int) -> bool:
        """
        Delete a user.

        Args:
            user_id: User's primary key

        Returns:
            True if deleted, False if user not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            user = UserDAL.get_user_by_id(user_id)
            if not user:
                return False

            db = get_db()
            db.session.delete(user)
            db.session.commit()
            return True

        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Error deleting user: {str(e)}")

    @staticmethod
    def delete_user_by_email(email: str) -> bool:
        """
        Delete a user by email.

        Args:
            email: User's email

        Returns:
            True if deleted, False if user not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            user = UserDAL.get_user_by_email(email)
            if not user:
                return False

            db = get_db()
            db.session.delete(user)
            db.session.commit()
            return True

        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Error deleting user: {str(e)}")

    # ==================== AUTHENTICATION OPERATIONS ====================

    @staticmethod
    @ensure_app_context
    def authenticate_user(email: str, password: str) -> Optional[User]:
        """
        Authenticate user by email and password.

        Args:
            email: User's email
            password: Plain text password

        Returns:
            User object if authenticated, None if credentials invalid

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            user = UserDAL.get_user_by_email(email)
            if not user:
                return None

            # Check if user is active
            if not user.is_active:
                return None

            # Verify password
            if user.check_password(password):
                return user

            return None

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error authenticating user: {str(e)}")

    @staticmethod
    @ensure_app_context
    def verify_email_exists(email: str) -> bool:
        """
        Check if an email is already registered.

        Args:
            email: Email to check

        Returns:
            True if email exists, False otherwise
        """
        return UserDAL.get_user_by_email(email) is not None

    # ==================== ROLE-BASED QUERIES ====================

    @staticmethod
    def get_staff_members() -> List[User]:
        """
        Get all staff members.

        Returns:
            List of staff User objects
        """
        return UserDAL.get_users_by_role('staff')

    @staticmethod
    def get_admins() -> List[User]:
        """
        Get all administrators.

        Returns:
            List of admin User objects
        """
        return UserDAL.get_users_by_role('admin')

    @staticmethod
    def get_students() -> List[User]:
        """
        Get all students.

        Returns:
            List of student User objects
        """
        return UserDAL.get_users_by_role('student')

    @staticmethod
    def get_active_staff() -> List[User]:
        """
        Get all active staff members.

        Returns:
            List of active staff User objects
        """
        try:
            db = get_db()
            stmt = select(User).where(
                and_(User.role == 'staff', User.is_active == True)
            ).order_by(User.created_at.desc())
            results = db.session.execute(stmt).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching active staff: {str(e)}")

    # ==================== STATISTICS ====================

    @staticmethod
    def get_user_stats() -> Dict[str, Any]:
        """
        Get user statistics.

        Returns:
            Dictionary with user counts by role and status
        """
        try:
            db = get_db()
            
            # Get total count
            total_stmt = select(User)
            total = len(db.session.execute(total_stmt).scalars().all())
            
            # Get active count
            active_stmt = select(User).where(User.is_active == True)
            active = len(db.session.execute(active_stmt).scalars().all())
            
            # Get inactive count
            inactive_stmt = select(User).where(User.is_active == False)
            inactive = len(db.session.execute(inactive_stmt).scalars().all())

            # Get role counts
            student_stmt = select(User).where(User.role == 'student')
            student_count = len(db.session.execute(student_stmt).scalars().all())
            
            staff_stmt = select(User).where(User.role == 'staff')
            staff_count = len(db.session.execute(staff_stmt).scalars().all())
            
            admin_stmt = select(User).where(User.role == 'admin')
            admin_count = len(db.session.execute(admin_stmt).scalars().all())

            return {
                'total': total,
                'active': active,
                'inactive': inactive,
                'students': student_count,
                'staff': staff_count,
                'admins': admin_count,
                'active_percentage': round((active / total * 100), 2) if total > 0 else 0
            }

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error getting user statistics: {str(e)}")

    # ==================== BULK OPERATIONS ====================

    @staticmethod
    def bulk_update_role(user_ids: List[int], new_role: str) -> int:
        """
        Update role for multiple users.

        Args:
            user_ids: List of user IDs
            new_role: Role to assign

        Returns:
            Number of users updated

        Raises:
            ValueError: If invalid role
            SQLAlchemyError: If database error occurs
        """
        try:
            valid_roles = ['student', 'staff', 'admin']
            if new_role not in valid_roles:
                raise ValueError(f"Invalid role '{new_role}'")

            db = get_db()
            stmt = update(User).where(User.user_id.in_(user_ids)).values(role=new_role)
            result = db.session.execute(stmt)
            db.session.commit()
            return result.rowcount

        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Error in bulk role update: {str(e)}")

    @staticmethod
    def bulk_deactivate(user_ids: List[int]) -> int:
        """
        Deactivate multiple users.

        Args:
            user_ids: List of user IDs

        Returns:
            Number of users deactivated

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = update(User).where(User.user_id.in_(user_ids)).values(is_active=False)
            result = db.session.execute(stmt)
            db.session.commit()
            return result.rowcount

        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Error in bulk deactivate: {str(e)}")

    @staticmethod
    def bulk_activate(user_ids: List[int]) -> int:
        """
        Activate multiple users.

        Args:
            user_ids: List of user IDs

        Returns:
            Number of users activated

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = update(User).where(User.user_id.in_(user_ids)).values(is_active=True)
            result = db.session.execute(stmt)
            db.session.commit()
            return result.rowcount

        except Exception as e:
            db = get_db()
            db.session.rollback()
            raise SQLAlchemyError(f"Error in bulk activate: {str(e)}")
