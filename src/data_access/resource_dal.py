"""
Resource Data Access Layer (DAL)

Encapsulates all database operations for Resource model.
Uses SQLAlchemy ORM exclusively - no raw SQL.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy import and_, or_, select, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from flask import current_app

from src.models.resource import Resource
from src.models.user import User


def get_db():
    """Get database instance from current app."""
    return current_app.extensions['sqlalchemy']


class ResourceDAL:
    """Data Access Layer for Resource model operations."""

    # ==================== CREATE OPERATIONS ====================

    @staticmethod
    def create_resource(
        owner_id: int,
        title: str,
        category: str,
        location: str,
        description: Optional[str] = None,
        capacity: Optional[int] = None,
        images: Optional[str] = None,
        availability_rules: Optional[str] = None,
        requires_approval: bool = False,
        status: str = 'draft'
    ) -> Optional[Resource]:
        """
        Create a new resource.

        Args:
            owner_id: User ID of resource owner
            title: Resource title (max 200 chars)
            category: Resource category (room, equipment, lab, space, tutoring, etc.)
            location: Physical location or description
            description: Detailed description (optional)
            capacity: Number of people/items (optional)
            images: JSON array of image paths (optional)
            availability_rules: JSON availability configuration (optional)
            requires_approval: If True, bookings require staff approval
            status: Initial status ('draft', 'published', 'archived')

        Returns:
            Created Resource object, or None if error occurs

        Raises:
            ValueError: If owner_id is invalid or required fields missing
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            # Validate owner exists
            owner = db.session.get(User, owner_id)
            if not owner:
                raise ValueError(f"Owner with ID {owner_id} not found")

            # Validate status
            valid_statuses = ['draft', 'published', 'archived']
            if status not in valid_statuses:
                raise ValueError(f"Invalid status '{status}'. Must be one of: {valid_statuses}")

            # Create resource
            resource = Resource(
                owner_id=owner_id,
                title=title,
                category=category,
                location=location,
                description=description,
                capacity=capacity,
                images=images,
                availability_rules=availability_rules,
                requires_approval=requires_approval,
                status=status
            )

            db.session.add(resource)
            db.session.commit()
            return resource

        except IntegrityError as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Failed to create resource: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Unexpected error creating resource: {str(e)}")

    # ==================== READ OPERATIONS ====================

    @staticmethod
    def get_resource_by_id(resource_id: int) -> Optional[Resource]:
        """
        Retrieve resource by ID.

        Args:
            resource_id: Resource's primary key

        Returns:
            Resource object if found, None otherwise
        """
        try:
            db = get_db()
            return db.session.get(Resource, resource_id)
        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching resource by ID: {str(e)}")

    @staticmethod
    def get_all_resources(status: Optional[str] = None) -> List[Resource]:
        """
        Retrieve all resources, optionally filtered by status.

        Args:
            status: Optional status filter ('draft', 'published', 'archived')

        Returns:
            List of Resource objects ordered by creation date (newest first)
        """
        try:
            db = get_db()
            query = select(Resource)

            if status:
                valid_statuses = ['draft', 'published', 'archived']
                if status not in valid_statuses:
                    raise ValueError(f"Invalid status '{status}'")
                query = query.where(Resource.status == status)

            query = query.order_by(Resource.created_at.desc())
            results = db.session.execute(query).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching resources: {str(e)}")

    @staticmethod
    def get_published_resources() -> List[Resource]:
        """
        Retrieve all published resources.

        Returns:
            List of published Resource objects
        """
        return ResourceDAL.get_all_resources(status='published')

    @staticmethod
    def get_draft_resources() -> List[Resource]:
        """
        Retrieve all draft resources.

        Returns:
            List of draft Resource objects
        """
        return ResourceDAL.get_all_resources(status='draft')

    @staticmethod
    def get_archived_resources() -> List[Resource]:
        """
        Retrieve all archived resources.

        Returns:
            List of archived Resource objects
        """
        return ResourceDAL.get_all_resources(status='archived')

    @staticmethod
    def get_resources_by_owner(owner_id: int, status: Optional[str] = None) -> List[Resource]:
        """
        Retrieve all resources owned by a user.

        Args:
            owner_id: Owner's user ID
            status: Optional status filter

        Returns:
            List of Resource objects
        """
        try:
            db = get_db()
            query = select(Resource).where(Resource.owner_id == owner_id)

            if status:
                valid_statuses = ['draft', 'published', 'archived']
                if status not in valid_statuses:
                    raise ValueError(f"Invalid status '{status}'")
                query = query.where(Resource.status == status)

            query = query.order_by(Resource.created_at.desc())
            results = db.session.execute(query).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching resources by owner: {str(e)}")

    @staticmethod
    def get_resources_by_category(category: str, status: str = 'published') -> List[Resource]:
        """
        Retrieve resources by category.

        Args:
            category: Resource category
            status: Status filter (default: 'published')

        Returns:
            List of Resource objects
        """
        try:
            db = get_db()
            query = select(Resource).where(
                and_(
                    Resource.category == category,
                    Resource.status == status
                )
            ).order_by(Resource.created_at.desc())
            results = db.session.execute(query).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching resources by category: {str(e)}")

    @staticmethod
    def get_resources_by_location(location_pattern: str, status: str = 'published') -> List[Resource]:
        """
        Search resources by location (case-insensitive).

        Args:
            location_pattern: Location search term
            status: Status filter (default: 'published')

        Returns:
            List of matching Resource objects
        """
        try:
            db = get_db()
            search_pattern = f"%{location_pattern}%"
            query = select(Resource).where(
                and_(
                    Resource.location.ilike(search_pattern),
                    Resource.status == status
                )
            ).order_by(Resource.created_at.desc())
            results = db.session.execute(query).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error searching resources by location: {str(e)}")

    @staticmethod
    def search_resources(
        search_term: str,
        category: Optional[str] = None,
        location: Optional[str] = None,
        status: str = 'published',
        requires_approval: Optional[bool] = None
    ) -> List[Resource]:
        """
        Advanced search for resources.

        Searches title, description, and category for the search term.
        Results can be filtered by category, location, status, and approval requirement.

        Args:
            search_term: Text to search for
            category: Optional category filter
            location: Optional location filter (partial match)
            status: Status filter (default: 'published')
            requires_approval: Optional filter by approval requirement

        Returns:
            List of matching Resource objects
        """
        try:
            db = get_db()
            search_pattern = f"%{search_term}%"

            filters = [
                or_(
                    Resource.title.ilike(search_pattern),
                    Resource.description.ilike(search_pattern),
                    Resource.category.ilike(search_pattern)
                ),
                Resource.status == status
            ]

            if category:
                filters.append(Resource.category == category)

            if location:
                location_pattern = f"%{location}%"
                filters.append(Resource.location.ilike(location_pattern))

            if requires_approval is not None:
                filters.append(Resource.requires_approval == requires_approval)

            query = select(Resource).where(and_(*filters)).order_by(
                Resource.created_at.desc()
            )
            results = db.session.execute(query).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error searching resources: {str(e)}")

    @staticmethod
    def count_resources(status: Optional[str] = None) -> int:
        """
        Count total resources.

        Args:
            status: Optional status filter

        Returns:
            Number of resources
        """
        try:
            db = get_db()
            query = select(func.count(Resource.resource_id))

            if status:
                valid_statuses = ['draft', 'published', 'archived']
                if status not in valid_statuses:
                    raise ValueError(f"Invalid status '{status}'")
                query = query.where(Resource.status == status)

            result = db.session.execute(query).scalar()
            return result if result else 0

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error counting resources: {str(e)}")

    @staticmethod
    def get_categories() -> List[str]:
        """
        Get all unique resource categories in use.

        Returns:
            List of category names
        """
        try:
            db = get_db()
            query = select(Resource.category).where(
                Resource.status == 'published'
            ).distinct()
            results = db.session.execute(query).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching categories: {str(e)}")

    # ==================== UPDATE OPERATIONS ====================

    @staticmethod
    def update_resource(resource_id: int, **kwargs) -> Optional[Resource]:
        """
        Update resource fields.

        Args:
            resource_id: Resource's primary key
            **kwargs: Fields to update (title, description, category, location,
                     capacity, images, availability_rules, requires_approval)

        Returns:
            Updated Resource object, or None if not found

        Raises:
            ValueError: If invalid status provided
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            resource = ResourceDAL.get_resource_by_id(resource_id)
            if not resource:
                return None

            # Allowed fields for update
            allowed_fields = [
                'title', 'description', 'category', 'location', 'capacity',
                'images', 'availability_rules', 'requires_approval'
            ]

            for field, value in kwargs.items():
                if field in allowed_fields:
                    setattr(resource, field, value)

            resource.updated_at = datetime.utcnow()
            db.session.commit()
            return resource

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error updating resource: {str(e)}")

    @staticmethod
    def publish_resource(resource_id: int) -> Optional[Resource]:
        """
        Publish a resource (make it visible).

        Args:
            resource_id: Resource's primary key

        Returns:
            Updated Resource object, or None if not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            resource = ResourceDAL.get_resource_by_id(resource_id)
            if not resource:
                return None

            resource.publish()
            resource.updated_at = datetime.utcnow()
            db.session.commit()
            return resource

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error publishing resource: {str(e)}")

    @staticmethod
    def archive_resource(resource_id: int) -> Optional[Resource]:
        """
        Archive a resource (make it unavailable).

        Args:
            resource_id: Resource's primary key

        Returns:
            Updated Resource object, or None if not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            resource = ResourceDAL.get_resource_by_id(resource_id)
            if not resource:
                return None

            resource.archive()
            resource.updated_at = datetime.utcnow()
            db.session.commit()
            return resource

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error archiving resource: {str(e)}")

    @staticmethod
    def update_rating(resource_id: int, new_rating: float) -> Optional[Resource]:
        """
        Update cached average rating for a resource.

        Args:
            resource_id: Resource's primary key
            new_rating: New average rating value

        Returns:
            Updated Resource object, or None if not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            resource = ResourceDAL.get_resource_by_id(resource_id)
            if not resource:
                return None

            resource.average_rating = round(new_rating, 2) if new_rating else None
            resource.updated_at = datetime.utcnow()
            db.session.commit()
            return resource

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error updating rating: {str(e)}")

    # ==================== DELETE OPERATIONS ====================

    @staticmethod
    def delete_resource(resource_id: int) -> bool:
        """
        Delete a resource.

        Args:
            resource_id: Resource's primary key

        Returns:
            True if deleted, False if not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            resource = ResourceDAL.get_resource_by_id(resource_id)
            if not resource:
                return False

            db.session.delete(resource)
            db.session.commit()
            return True

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error deleting resource: {str(e)}")

    @staticmethod
    def delete_resources_by_owner(owner_id: int) -> int:
        """
        Delete all resources owned by a user.

        Args:
            owner_id: Owner's user ID

        Returns:
            Number of resources deleted

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = select(Resource).where(Resource.owner_id == owner_id)
            results = db.session.execute(stmt).scalars().all()
            deleted_count = len(results)
            
            for resource in results:
                db.session.delete(resource)
            
            db.session.commit()
            return deleted_count

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error deleting resources: {str(e)}")

    # ==================== APPROVAL OPERATIONS ====================

    @staticmethod
    def get_approval_required_resources() -> List[Resource]:
        """
        Get all published resources that require approval for bookings.

        Returns:
            List of Resource objects with requires_approval=True
        """
        try:
            db = get_db()
            query = select(Resource).where(
                and_(
                    Resource.status == 'published',
                    Resource.requires_approval == True
                )
            ).order_by(Resource.created_at.desc())
            results = db.session.execute(query).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching approval-required resources: {str(e)}")

    @staticmethod
    def get_open_resources() -> List[Resource]:
        """
        Get all published resources that accept bookings without approval.

        Returns:
            List of Resource objects with requires_approval=False
        """
        try:
            db = get_db()
            query = select(Resource).where(
                and_(
                    Resource.status == 'published',
                    Resource.requires_approval == False
                )
            ).order_by(Resource.created_at.desc())
            results = db.session.execute(query).scalars().all()
            return results

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error fetching open resources: {str(e)}")

    @staticmethod
    def set_approval_requirement(resource_id: int, requires_approval: bool) -> Optional[Resource]:
        """
        Enable or disable booking approval requirement.

        Args:
            resource_id: Resource's primary key
            requires_approval: True to require approval, False to allow open bookings

        Returns:
            Updated Resource object, or None if not found

        Raises:
            SQLAlchemyError: If database error occurs
        """
        return ResourceDAL.update_resource(resource_id, requires_approval=requires_approval)

    # ==================== STATISTICS ====================

    @staticmethod
    def get_resource_stats() -> Dict[str, Any]:
        """
        Get resource statistics.

        Returns:
            Dictionary with various resource counts and metrics
        """
        try:
            db = get_db()
            total_stmt = select(func.count(Resource.resource_id))
            total = db.session.execute(total_stmt).scalar() or 0
            
            published_stmt = select(func.count(Resource.resource_id)).where(Resource.status == 'published')
            published = db.session.execute(published_stmt).scalar() or 0
            
            draft_stmt = select(func.count(Resource.resource_id)).where(Resource.status == 'draft')
            draft = db.session.execute(draft_stmt).scalar() or 0
            
            archived_stmt = select(func.count(Resource.resource_id)).where(Resource.status == 'archived')
            archived = db.session.execute(archived_stmt).scalar() or 0

            approval_stmt = select(func.count(Resource.resource_id)).where(
                and_(
                    Resource.status == 'published',
                    Resource.requires_approval == True
                )
            )
            approval_required = db.session.execute(approval_stmt).scalar() or 0

            return {
                'total': total,
                'published': published,
                'draft': draft,
                'archived': archived,
                'approval_required': approval_required,
                'approval_percentage': round((approval_required / published * 100), 2) if published > 0 else 0
            }

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error getting resource statistics: {str(e)}")

    @staticmethod
    def get_categories_with_counts() -> Dict[str, int]:
        """
        Get all categories with count of published resources in each.

        Returns:
            Dictionary mapping category name to resource count
        """
        try:
            db = get_db()
            query = select(
                Resource.category,
                func.count(Resource.resource_id)
            ).where(
                Resource.status == 'published'
            ).group_by(Resource.category)
            
            results = db.session.execute(query).all()
            return {category: count for category, count in results}

        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"Error getting category counts: {str(e)}")

    # ==================== BULK OPERATIONS ====================

    @staticmethod
    def bulk_publish(resource_ids: List[int]) -> int:
        """
        Publish multiple resources at once.

        Args:
            resource_ids: List of resource IDs

        Returns:
            Number of resources updated

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = select(Resource).where(Resource.resource_id.in_(resource_ids))
            resources = db.session.execute(stmt).scalars().all()
            
            for resource in resources:
                resource.status = 'published'
            
            db.session.commit()
            return len(resources)

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error in bulk publish: {str(e)}")

    @staticmethod
    def bulk_archive(resource_ids: List[int]) -> int:
        """
        Archive multiple resources at once.

        Args:
            resource_ids: List of resource IDs

        Returns:
            Number of resources updated

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = select(Resource).where(Resource.resource_id.in_(resource_ids))
            resources = db.session.execute(stmt).scalars().all()
            
            for resource in resources:
                resource.status = 'archived'
            
            db.session.commit()
            return len(resources)

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error in bulk archive: {str(e)}")

    @staticmethod
    def bulk_update_approval(resource_ids: List[int], requires_approval: bool) -> int:
        """
        Update approval requirement for multiple resources.

        Args:
            resource_ids: List of resource IDs
            requires_approval: True to require approval

        Returns:
            Number of resources updated

        Raises:
            SQLAlchemyError: If database error occurs
        """
        try:
            db = get_db()
            stmt = select(Resource).where(Resource.resource_id.in_(resource_ids))
            resources = db.session.execute(stmt).scalars().all()
            
            for resource in resources:
                resource.requires_approval = requires_approval
            
            db.session.commit()
            return len(resources)

        except Exception as e:
            db.session.rollback()
            raise SQLAlchemyError(f"Error in bulk approval update: {str(e)}")
