"""
Clean Reviews Controller - Fresh Start
Simple, working implementation without complexity
"""
from flask import Blueprint, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from sqlalchemy import text

reviews_bp = Blueprint('reviews', __name__)


@reviews_bp.route('/resource/<int:resource_id>/review', methods=['POST'])
@login_required
def submit_review(resource_id):
    """Submit a review - clean, simple implementation"""
    current_app.logger.info(f"=== REVIEW SUBMISSION START ===")
    current_app.logger.info(f"User: {current_user.user_id} ({current_user.name})")
    current_app.logger.info(f"Resource: {resource_id}")
    current_app.logger.info(f"Form data: {dict(request.form)}")
    
    try:
        # Get form data
        rating = request.form.get('rating', type=int)
        comment = request.form.get('comment', '').strip()
        
        current_app.logger.info(f"Parsed - Rating: {rating}, Comment: '{comment}'")
        
        # Basic validation
        if not rating or rating < 1 or rating > 5:
            current_app.logger.error(f"Invalid rating: {rating}")
            flash('Please select a rating between 1-5 stars.', 'error')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        
        # Get database
        current_app.logger.info("Getting database connection...")
        db = current_app.extensions['sqlalchemy']
        current_app.logger.info("Database connection obtained")
        
        # Check for existing review
        current_app.logger.info("Checking for existing review...")
        existing = db.session.execute(
            text("SELECT review_id FROM reviews WHERE reviewer_id = :uid AND resource_id = :rid"),
            {"uid": current_user.user_id, "rid": resource_id}
        ).fetchone()
        current_app.logger.info(f"Existing review: {existing}")
        
        if existing:
            # Update existing
            current_app.logger.info(f"Updating existing review {existing[0]}")
            db.session.execute(
                text("UPDATE reviews SET rating = :r, comment = :c, edited_at = datetime('now') WHERE review_id = :id"),
                {"r": rating, "c": comment, "id": existing[0]}
            )
            flash('Review updated!', 'success')
        else:
            # Create new
            current_app.logger.info("Creating new review")
            db.session.execute(
                text("INSERT INTO reviews (resource_id, reviewer_id, rating, comment, timestamp, is_approved, is_flagged) VALUES (:rid, :uid, :r, :c, datetime('now'), 1, 0)"),
                {"rid": resource_id, "uid": current_user.user_id, "r": rating, "c": comment}
            )
            flash('Review submitted!', 'success')
        
        current_app.logger.info("Committing database changes...")
        db.session.commit()
        
        # Update resource average rating
        current_app.logger.info("Updating resource average rating...")
        avg_result = db.session.execute(
            text("SELECT AVG(CAST(rating AS FLOAT)) FROM reviews WHERE resource_id = :rid AND is_approved = 1"),
            {"rid": resource_id}
        ).fetchone()
        avg_rating = avg_result[0] if avg_result and avg_result[0] else None
        
        db.session.execute(
            text("UPDATE resources SET average_rating = :avg WHERE resource_id = :rid"),
            {"avg": avg_rating, "rid": resource_id}
        )
        db.session.commit()
        current_app.logger.info(f"Updated average rating to: {avg_rating}")
        
        current_app.logger.info("=== REVIEW SUBMISSION SUCCESS ===")
        return redirect(url_for('resources.get_resource', resource_id=resource_id))
        
    except Exception as e:
        current_app.logger.error(f"=== REVIEW SUBMISSION ERROR ===")
        current_app.logger.error(f"Error type: {type(e).__name__}")
        current_app.logger.error(f"Error message: {str(e)}")
        current_app.logger.exception("Full traceback:")
        try:
            db.session.rollback()
        except:
            pass
        flash('Error submitting review.', 'error')
        return redirect(url_for('resources.get_resource', resource_id=resource_id))


@reviews_bp.route('/debug/test-review/<int:resource_id>')
@login_required
def debug_review(resource_id):
    """Debug endpoint to test review submission"""
    try:
        db = current_app.extensions['sqlalchemy']
        
        # Insert test review
        db.session.execute(
            text("INSERT INTO reviews (resource_id, reviewer_id, rating, comment, timestamp, is_approved, is_flagged) VALUES (:rid, :uid, 5, 'Debug test', datetime('now'), 1, 0)"),
            {"rid": resource_id, "uid": current_user.user_id}
        )
        db.session.commit()
        
        return f"Debug review created for resource {resource_id} by user {current_user.user_id}"
    except Exception as e:
        return f"Debug error: {e}"