"""
Review Data Access Layer (DAL)

Encapsulates all database operations for Review model.
Uses SQLAlchemy ORM exclusively - no raw SQL.
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from flask import current_app

from src.models.review import Review
from src.models.resource import Resource


def get_db():
    """Get database instance from current app."""
    return current_app.extensions['sqlalchemy']


class ReviewDAL:
    """Data Access Layer for Review model operations."""

    @staticmethod
    def create_review(resource_id: int, reviewer_id: int, rating: int, comment: Optional[str] = None) -> Optional[Review]:
        """
        Create a new review for a resource.
        
        Args:
            resource_id: ID of the resource being reviewed
            reviewer_id: ID of the user creating the review
            rating: Rating value (1-5)
            comment: Optional review comment
            
        Returns:
            Review: Created review object or None if creation failed
        """
        try:
            db = get_db()
            
            # Create new review
            review = Review(
                resource_id=resource_id,
                reviewer_id=reviewer_id,
                rating=rating,
                comment=comment.strip() if comment else None
            )
            
            db.session.add(review)
            db.session.commit()
            
            current_app.logger.info(f"Review created successfully - ID: {review.review_id}")
            return review
            
        except IntegrityError as e:
            db.session.rollback()
            current_app.logger.error(f"Integrity error creating review: {str(e)}")
            return None
        except SQLAlchemyError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error creating review: {str(e)}")
            return None
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Unexpected error creating review: {str(e)}")
            return None

    @staticmethod
    def update_review(review_id: int, rating: int, comment: Optional[str] = None) -> Optional[Review]:
        """
        Update an existing review.
        
        Args:
            review_id: ID of the review to update
            rating: New rating value (1-5)
            comment: New review comment
            
        Returns:
            Review: Updated review object or None if update failed
        """
        try:
            db = get_db()
            
            review = Review.query.get(review_id)
            if not review:
                return None
                
            review.rating = rating
            review.comment = comment.strip() if comment else None
            review.edited_at = datetime.utcnow()
            
            db.session.commit()
            
            current_app.logger.info(f"Review updated successfully - ID: {review_id}")
            return review
            
        except SQLAlchemyError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error updating review: {str(e)}")
            return None
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Unexpected error updating review: {str(e)}")
            return None

    @staticmethod
    def get_existing_review(resource_id: int, reviewer_id: int) -> Optional[Review]:
        """
        Get existing review for a resource by a specific user.
        
        Args:
            resource_id: ID of the resource
            reviewer_id: ID of the reviewer
            
        Returns:
            Review: Existing review or None if not found
        """
        try:
            return Review.query.filter_by(
                resource_id=resource_id,
                reviewer_id=reviewer_id
            ).first()
        except SQLAlchemyError as e:
            current_app.logger.error(f"Database error getting existing review: {str(e)}")
            return None

    @staticmethod
    def delete_review(review_id: int) -> bool:
        """
        Delete a review.
        
        Args:
            review_id: ID of the review to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        try:
            db = get_db()
            
            review = Review.query.get(review_id)
            if not review:
                return False
                
            resource_id = review.resource_id
            db.session.delete(review)
            db.session.commit()
            
            current_app.logger.info(f"Review deleted successfully - ID: {review_id}")
            return True
            
        except SQLAlchemyError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error deleting review: {str(e)}")
            return False
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Unexpected error deleting review: {str(e)}")
            return False

    @staticmethod
    def update_resource_rating(resource_id: int) -> bool:
        """
        Update the average rating for a resource.
        
        Args:
            resource_id: ID of the resource to update
            
        Returns:
            bool: True if update successful, False otherwise
        """
        try:
            db = get_db()
            
            # Calculate new average rating
            reviews = Review.query.filter_by(
                resource_id=resource_id,
                is_approved=True
            ).all()
            
            if reviews:
                total_rating = sum(review.rating for review in reviews)
                average_rating = total_rating / len(reviews)
            else:
                average_rating = None
            
            # Update resource
            resource = Resource.query.get(resource_id)
            if resource:
                resource.average_rating = average_rating
                db.session.commit()
                current_app.logger.info(f"Resource rating updated - Resource ID: {resource_id}, Average: {average_rating}")
                return True
                
        except SQLAlchemyError as e:
            db.session.rollback()
            current_app.logger.error(f"Database error updating resource rating: {str(e)}")
            return False
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Unexpected error updating resource rating: {str(e)}")
            return False
            
        return False