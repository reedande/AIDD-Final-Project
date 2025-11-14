"""
Admin Blueprint
Handles admin panel operations (user management, approvals, reports)
Restricted to users with 'admin' role only.
"""
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, abort
from flask_login import login_required, current_user
from sqlalchemy import or_
from src.models.user import User
from src.models.booking import Booking
from src.models.resource import Resource
from src.data_access.user_dal import UserDAL
from src.data_access.booking_dal import BookingDAL
from flask import current_app


def get_db():
    """Get database instance from current app."""
    return current_app.extensions['sqlalchemy']
from app import db


admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """
    Decorator to ensure that the current user has admin role.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in first.', 'error')
            return redirect(url_for('auth.login'))
        
        if current_user.role != 'admin':
            flash('Access denied. Admin privileges required.', 'error')
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """
    Admin dashboard - displays key statistics and overview information.
    """
    try:
        db = get_db()
        
        # Statistics queries using db session
        total_users = db.session.query(User).count()
        pending_bookings = db.session.query(Booking).filter_by(status='pending').count()
        approved_bookings = db.session.query(Booking).filter_by(status='approved').count()
        total_resources = db.session.query(Resource).count()
        
        recent_bookings = db.session.query(Booking).order_by(Booking.created_at.desc()).limit(5).all()
        recent_users = db.session.query(User).order_by(User.created_at.desc()).limit(5).all()
        
        # Create stats object for template
        stats = {
            'total_users': total_users,
            'pending_bookings': pending_bookings,
            'approved_bookings': approved_bookings,
            'total_resources': total_resources
        }
        
        return render_template(
            'admin/dashboard.html',
            stats=stats,
            recent_bookings=recent_bookings,
            recent_users=recent_users
        )
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'error')
        # Create default stats object for template
        stats = {
            'total_users': 0,
            'pending_bookings': 0,
            'approved_bookings': 0,
            'total_resources': 0
        }
        return render_template('admin/dashboard.html', 
                             stats=stats,
                             recent_bookings=[], 
                             recent_users=[])


@admin_bp.route('/users')
@login_required
@admin_required
def manage_users():
    """
    Manage users - display all users with filters and search.
    
    Query Parameters:
    - search: Search by name or email
    - role: Filter by role (student, staff, admin)
    - status: Filter by status (active, inactive)
    - sort: Sort by (name, email, role, created_at)
    - page: Pagination (default 1, 20 per page)
    """
    try:
        db = get_db()
        # Handle search
        search_query = request.args.get('search', '').strip()
        page = request.args.get('page', 1, type=int)
        
        # Build query using db session
        query = db.session.query(User)
        
        # Apply search filter
        if search_query:
            query = query.filter(
                or_(
                    User.name.ilike(f'%{search_query}%'),
                    User.email.ilike(f'%{search_query}%')
                )
            )
        
        # Apply sorting - newest first
        query = query.order_by(User.created_at.desc())
        
        # Paginate
        paginated = query.paginate(page=page, per_page=20, error_out=False)
        
        return render_template(
            'admin/users.html',
            users=paginated.items,
            pagination=paginated,
            search_query=search_query
        )
    except Exception as e:
        flash(f'Error retrieving users: {str(e)}', 'error')
        return render_template('admin/users.html', users=[], pagination=None, search_query='')


@admin_bp.route('/bookings')
@login_required
@admin_required
def manage_bookings():
    """
    Manage bookings and approvals - display pending and recent bookings.
    
    Query Parameters:
    - status: Filter by status (pending, approved, rejected, cancelled, completed)
    - search: Search by resource or user
    - page: Pagination (default 1, 15 per page)
    """
    try:
        db = get_db()
        # Get filter parameters
        status_filter = request.args.get('status', 'all')
        search_query = request.args.get('search', '').strip()
        page = request.args.get('page', 1, type=int)
        
        # Build query using db session
        query = db.session.query(Booking)
        
        # Apply status filter
        if status_filter != 'all' and status_filter in ['pending', 'approved', 'rejected', 'cancelled', 'completed']:
            query = query.filter_by(status=status_filter)
        
        # Apply search filter
        if search_query:
            query = query.join(Resource).join(User).filter(
                or_(
                    Resource.name.ilike(f'%{search_query}%'),
                    User.name.ilike(f'%{search_query}%'),
                    User.email.ilike(f'%{search_query}%')
                )
            )
        
        # Order by newest first
        query = query.order_by(Booking.created_at.desc())
        
        # Paginate
        paginated = query.paginate(page=page, per_page=15, error_out=False)
        
        # Get status counts
        status_counts = {
            'pending': db.session.query(Booking).filter_by(status='pending').count(),
            'approved': db.session.query(Booking).filter_by(status='approved').count(),
            'rejected': db.session.query(Booking).filter_by(status='rejected').count(),
            'cancelled': db.session.query(Booking).filter_by(status='cancelled').count(),
            'completed': db.session.query(Booking).filter_by(status='completed').count()
        }
        
        return render_template(
            'admin/bookings.html',
            bookings=paginated.items,
            pagination=paginated,
            current_status=status_filter,
            search_query=search_query,
            status_counts=status_counts
        )
    except Exception as e:
        flash(f'Error retrieving bookings: {str(e)}', 'error')
        return render_template('admin/bookings.html', 
                             bookings=[], pagination=None, 
                             current_status='all', search_query='',
                             status_counts={})


@admin_bp.route('/booking/<int:booking_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_booking(booking_id):
    """Approve a pending booking."""
    try:
        booking_dal = BookingDAL()
        success = booking_dal.approve_booking(booking_id)
        
        if success:
            flash('Booking approved successfully!', 'success')
        else:
            flash('Error approving booking. Please try again.', 'error')
            
    except Exception as e:
        flash(f'Error approving booking: {str(e)}', 'error')
    
    return redirect(url_for('admin.manage_bookings'))


@admin_bp.route('/booking/<int:booking_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_booking(booking_id):
    """Reject a pending booking."""
    try:
        booking_dal = BookingDAL()
        success = booking_dal.reject_booking(booking_id)
        
        if success:
            flash('Booking rejected successfully!', 'success')
        else:
            flash('Error rejecting booking. Please try again.', 'error')
            
    except Exception as e:
        flash(f'Error rejecting booking: {str(e)}', 'error')
    
    return redirect(url_for('admin.manage_bookings'))


@admin_bp.route('/user/<int:user_id>/toggle-status', methods=['POST'])
@login_required
@admin_required
def toggle_user_status(user_id):
    """Toggle user active status."""
    try:
        db = get_db()
        user = db.session.get(User, user_id)
        if not user:
            flash('User not found.', 'error')
            return redirect(url_for('admin.manage_users'))
        
        # Don't allow deactivating the current admin
        if user.id == current_user.id:
            flash('Cannot deactivate your own account.', 'error')
            return redirect(url_for('admin.manage_users'))
        
        user.is_active = not user.is_active
        db.session.commit()
        
        status = 'activated' if user.is_active else 'deactivated'
        flash(f'User {user.name} has been {status}.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating user status: {str(e)}', 'error')
    
    return redirect(url_for('admin.manage_users'))


@admin_bp.route('/user/<int:user_id>/change-role', methods=['POST'])
@login_required
@admin_required
def change_user_role(user_id):
    """Change user role."""
    try:
        db = get_db()
        user = db.session.get(User, user_id)
        if not user:
            flash('User not found.', 'error')
            return redirect(url_for('admin.manage_users'))
            
        new_role = request.form.get('role')
        
        # Don't allow changing your own role
        if user.id == current_user.id:
            flash('Cannot change your own role.', 'error')
            return redirect(url_for('admin.manage_users'))
        
        if new_role not in ['student', 'staff', 'admin']:
            flash('Invalid role specified.', 'error')
            return redirect(url_for('admin.manage_users'))
        
        old_role = user.role
        user.role = new_role
        db.session.commit()
        
        flash(f'User {user.name} role changed from {old_role} to {new_role}.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error changing user role: {str(e)}', 'error')
    
    return redirect(url_for('admin.manage_users'))


@admin_bp.route('/user/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """Delete a user account (soft delete by deactivation)."""
    try:
        db = get_db()
        user = db.session.get(User, user_id)
        if not user:
            flash('User not found.', 'error')
            return redirect(url_for('admin.manage_users'))
        
        # Don't allow deleting the current admin
        if user.id == current_user.id:
            flash('Cannot delete your own account.', 'error')
            return redirect(url_for('admin.manage_users'))
        
        # Soft delete by deactivation
        user.is_active = False
        db.session.commit()
        
        flash(f'User {user.name} has been deactivated.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}', 'error')
    
    return redirect(url_for('admin.manage_users'))


# Error handlers
@admin_bp.errorhandler(403)
def admin_forbidden(e):
    """Handle 403 Forbidden errors in admin blueprint."""
    flash('Access denied. Admin privileges required.', 'error')
    return redirect(url_for('main.index'))