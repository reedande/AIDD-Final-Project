"""
Resources Blueprint
Handles resource CRUD operations (list, detail, create, update, delete)

Security:
- Resource creation restricted to authenticated staff/admin users
- Server-side validation on all required fields
- CSRF protection on all forms
- Owner ID verified from current user
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from flask_wtf.csrf import CSRFProtect
from functools import wraps
from sqlalchemy import select, or_
import os
import json
import uuid
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge

from src.data_access.resource_dal import ResourceDAL
from src.models.resource import Resource


def get_db():
    """Get database instance from current app."""
    return current_app.extensions['sqlalchemy']


# ==================== FILE UPLOAD HELPER ====================

def allowed_file(filename):
    """Check if file has an allowed extension."""
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_uploaded_image(file):
    """
    Save uploaded image to the uploads directory.
    
    Args:
        file: FileStorage object from request.files
        
    Returns:
        str: Relative path to saved file, or None if save failed
    """
    if not file or file.filename == '':
        return None
    
    if not allowed_file(file.filename):
        return None
    
    try:
        # Generate unique filename
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        unique_filename = f"{name}_{uuid.uuid4().hex[:8]}{ext}"
        
        # Create uploads directory if it doesn't exist
        upload_dir = os.path.join(current_app.root_path, 'static', 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save file
        file_path = os.path.join(upload_dir, unique_filename)
        file.save(file_path)
        
        # Return relative path for database storage
        return f"uploads/{unique_filename}"
        
    except Exception as e:
        current_app.logger.error(f"Error saving uploaded file: {str(e)}")
        return None


resources_bp = Blueprint('resources', __name__)


# ==================== ACCESS CONTROL DECORATOR ====================

def requires_role(*roles):
    """
    Decorator to require specific user roles.
    
    Args:
        *roles: One or more role names (e.g., 'staff', 'admin')
    
    Returns:
        Decorated function that checks user role before execution
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please log in to access this resource.', 'warning')
                return redirect(url_for('auth.login'))
            
            if current_user.role not in roles:
                flash(f'You do not have permission to access this resource. Required roles: {", ".join(roles)}', 'error')
                return redirect(url_for('main.index'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# ==================== VALIDATION HELPERS ====================

def validate_resource_creation_data(data):
    """
    Validate resource creation form data.
    
    Args:
        data: Dictionary of form data
        
    Returns:
        tuple: (is_valid, errors_list)
    """
    errors = []
    
    # Title validation
    title = data.get('title', '').strip()
    if not title:
        errors.append("Title is required")
    elif len(title) < 3:
        errors.append("Title must be at least 3 characters")
    elif len(title) > 200:
        errors.append("Title must be 200 characters or less")
    
    # Category validation
    category = data.get('category', '').strip()
    valid_categories = ['room', 'equipment', 'lab', 'space', 'tutoring', 'other']
    if not category:
        errors.append("Category is required")
    elif category not in valid_categories:
        errors.append(f"Invalid category. Must be one of: {', '.join(valid_categories)}")
    
    # Location validation
    location = data.get('location', '').strip()
    if not location:
        errors.append("Location is required")
    elif len(location) < 2:
        errors.append("Location must be at least 2 characters")
    elif len(location) > 200:
        errors.append("Location must be 200 characters or less")
    
    # Capacity validation (optional but must be valid if provided)
    capacity = data.get('capacity', '').strip()
    if capacity:
        try:
            capacity_int = int(capacity)
            if capacity_int < 1:
                errors.append("Capacity must be at least 1")
            elif capacity_int > 10000:
                errors.append("Capacity must be 10000 or less")
        except ValueError:
            errors.append("Capacity must be a valid number")
    
    # Description validation (optional but length check)
    description = data.get('description', '').strip()
    if description and len(description) > 5000:
        errors.append("Description must be 5000 characters or less")
    
    # Requires approval validation (optional boolean)
    requires_approval = data.get('requires_approval') == 'on'  # Checkbox
    
    return len(errors) == 0, errors


# ==================== RESOURCE LISTING ====================

@resources_bp.route('/', methods=['GET'])
def list_resources():
    """
    List all published resources with advanced filtering and search.
    
    Query Parameters:
        - search: Keyword search in title, description, category
        - category: Filter by resource category
        - location: Filter by location (partial match)
        - approval_only: Filter to only resources requiring approval (checkbox)
        - sort: Sort order (recent, popular, rating) - default: recent
        - page: Pagination (default 1, 12 per page)
    
    Returns:
        Paginated list of published resources with filter options
    """
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '', type=str).strip()
        category = request.args.get('category', '', type=str).strip()
        location = request.args.get('location', '', type=str).strip()
        approval_only = request.args.get('approval_only') == 'on'
        sort_by = request.args.get('sort', 'recent', type=str)
        
        # Debug logging
        current_app.logger.info(f"Resource filter params - search: '{search}', category: '{category}', location: '{location}', sort: '{sort_by}'")
        
        # Validate page
        if page < 1:
            page = 1
        
        # Build filters
        from sqlalchemy import and_
        filters = [Resource.status == 'published']
        
        if search:
            search_pattern = f'%{search}%'
            filters.append(
                or_(
                    Resource.title.ilike(search_pattern),
                    Resource.description.ilike(search_pattern),
                    Resource.category.ilike(search_pattern)
                )
            )
        
        if category:
            # Allow any category that exists in the database
            filters.append(Resource.category == category)
        
        if location:
            location_pattern = f'%{location}%'
            filters.append(Resource.location.ilike(location_pattern))
        
        if approval_only:
            filters.append(Resource.requires_approval == True)
        
        # Apply sorting
        order_clause = Resource.created_at.desc()
        if sort_by == 'popular':
            order_clause = Resource.created_at.desc()
        elif sort_by == 'rating':
            order_clause = Resource.average_rating.desc().nullslast()
        
        # Execute query
        db = get_db()
        stmt = select(Resource).where(and_(*filters)).order_by(order_clause)
        all_results = db.session.execute(stmt).scalars().all()
        
        # Manual pagination
        per_page = 12
        total_items = len(all_results)
        total_pages = (total_items + per_page - 1) // per_page if total_items > 0 else 1
        
        # Validate page number
        if page > total_pages:
            page = total_pages
        
        start = (page - 1) * per_page
        end = start + per_page
        paginated_results = all_results[start:end]
        
        # Create a pagination-like object that the template can use
        class PagedResults:
            def __init__(self, items, page_num, total_pages, total_items):
                self.items = items
                self.page = page_num
                self.pages = total_pages
                self.total = total_items
                self.per_page = per_page
            
            @property
            def has_prev(self):
                return self.page > 1
            
            @property
            def has_next(self):
                return self.page < self.pages
            
            @property
            def prev_num(self):
                return self.page - 1 if self.has_prev else None
            
            @property
            def next_num(self):
                return self.page + 1 if self.has_next else None
            
            def iter_pages(self, left_edge=1, left_margin=1, right_margin=1, right_edge=1):
                """Yield page numbers for pagination."""
                last = 0
                for num in range(1, self.pages + 1):
                    if (num <= left_edge or 
                        (self.page - left_margin <= num <= self.page + right_margin) or
                        num > self.pages - right_edge):
                        if last + 1 != num:
                            yield None
                        yield num
                        last = num
        
        resources = PagedResults(paginated_results, page, total_pages, total_items)
        
        # Get all categories for filter dropdown
        categories = ResourceDAL.get_categories()
        
        # Count total results
        total_count = total_items
        
        # Render template
        return render_template('resources/list.html',
                             resources=resources,
                             search=search,
                             category=category,
                             location=location,
                             approval_only=approval_only,
                             sort_by=sort_by,
                             categories=categories,
                             total_count=total_count)
    
    except Exception as e:
        flash(f'An error occurred while fetching resources: {str(e)}', 'error')
        return redirect(url_for('main.index'))


@resources_bp.route('/<int:resource_id>', methods=['GET'])
def get_resource(resource_id):
    """
    Get resource detail page.
    
    Access:
        - Anyone can view published resources
        - Owner can view their own draft/archived resources
        - Admin can view any resource
    """
    resource = ResourceDAL.get_resource_by_id(resource_id)
    
    if not resource:
        flash('Resource not found.', 'error')
        return redirect(url_for('resources.list_resources'))
    
    # Check visibility based on status and user role
    is_owner = current_user.is_authenticated and current_user.user_id == resource.owner_id
    is_admin = current_user.is_authenticated and current_user.role == 'admin'
    is_published = resource.status == 'published'
    
    if not is_published and not is_owner and not is_admin:
        flash('Resource not found.', 'error')
        return redirect(url_for('resources.list_resources'))
    
    return render_template('resources/detail.html', resource=resource)


# ==================== RESOURCE CREATION ====================

@resources_bp.route('/create', methods=['GET', 'POST'])
@login_required
@requires_role('staff', 'admin')
def create_resource():
    """
    Create a new resource.
    
    Access: Staff and Admin users only
    
    Form Fields (Required):
        - title: Resource title (3-200 chars)
        - category: room, equipment, lab, space, tutoring, other
        - location: Physical location (2-200 chars)
        - image: Optional image file (max 5MB)
    
    Form Fields (Optional):
        - description: Detailed description (max 5000 chars)
        - capacity: Number of people/items (1-10000)
        - requires_approval: Checkbox for approval workflow
    
    Returns:
        POST: Redirect to resource detail on success, or form with errors
        GET: Display resource creation form
    """
    # Handle file upload size errors
    try:
        # This will trigger if request exceeds MAX_CONTENT_LENGTH
        _ = request.content_length
    except RequestEntityTooLarge:
        flash('File too large. Maximum file size is 5MB.', 'error')
        return render_template('resources/create.html'), 413
    
    if request.method == 'GET':
        return render_template('resources/create.html')
    
    # POST: Process form submission
    # Validate form data
    is_valid, errors = validate_resource_creation_data(request.form)
    
    if not is_valid:
        return render_template('resources/create.html',
                             title=request.form.get('title', ''),
                             category=request.form.get('category', ''),
                             location=request.form.get('location', ''),
                             description=request.form.get('description', ''),
                             capacity=request.form.get('capacity', ''),
                             requires_approval=request.form.get('requires_approval') == 'on',
                             errors=errors), 400
    
    try:
        # Extract form data
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip() or None
        capacity = request.form.get('capacity', '').strip()
        requires_approval = request.form.get('requires_approval') == 'on'
        
        # Convert capacity to int if provided
        capacity_int = int(capacity) if capacity else None
        
        # Handle image upload
        images_json = None
        if 'image' in request.files:
            image_file = request.files['image']
            if image_file and image_file.filename != '':
                # Validate file size (5MB limit)
                if hasattr(image_file, 'content_length') and image_file.content_length > 5 * 1024 * 1024:
                    flash('Image file must be smaller than 5MB.', 'error')
                    return render_template('resources/create.html',
                                         title=title,
                                         category=category,
                                         location=location,
                                         description=description,
                                         capacity=capacity,
                                         requires_approval=requires_approval,
                                         errors=['Image file too large']), 400
                
                # Save the uploaded image
                image_path = save_uploaded_image(image_file)
                if image_path:
                    # Store as JSON array for future multi-image support
                    images_json = json.dumps([image_path])
                else:
                    flash('Failed to upload image. Please try again with a valid image file.', 'error')
                    return render_template('resources/create.html',
                                         title=title,
                                         category=category,
                                         location=location,
                                         description=description,
                                         capacity=capacity,
                                         requires_approval=requires_approval,
                                         errors=['Image upload failed']), 400
        
        # Create resource using ResourceDAL
        # Resources start in 'published' status for immediate use
        resource = ResourceDAL.create_resource(
            owner_id=current_user.user_id,
            title=title,
            category=category,
            location=location,
            description=description,
            capacity=capacity_int,
            requires_approval=requires_approval,
            status='published',  # Publish immediately
            images=images_json
        )
        
        if resource:
            flash(f'Resource "{title}" created successfully and published!', 'success')
            return redirect(url_for('resources.get_resource', resource_id=resource.resource_id))
        else:
            flash('Failed to create resource. Please try again.', 'error')
            return render_template('resources/create.html',
                                 title=title,
                                 category=category,
                                 location=location,
                                 description=description,
                                 capacity=capacity,
                                 requires_approval=requires_approval,
                                 errors=['Failed to create resource']), 500
    
    except ValueError as e:
        flash(f'Validation error: {str(e)}', 'error')
        return render_template('resources/create.html',
                             title=request.form.get('title', ''),
                             category=request.form.get('category', ''),
                             location=request.form.get('location', ''),
                             description=request.form.get('description', ''),
                             capacity=request.form.get('capacity', ''),
                             requires_approval=request.form.get('requires_approval') == 'on',
                             errors=[str(e)]), 400
    
    except Exception as e:
        flash('An error occurred while creating the resource.', 'error')
        return render_template('resources/create.html',
                             title=request.form.get('title', ''),
                             category=request.form.get('category', ''),
                             location=request.form.get('location', ''),
                             description=request.form.get('description', ''),
                             capacity=request.form.get('capacity', ''),
                             requires_approval=request.form.get('requires_approval') == 'on',
                             errors=[f'Server error: {str(e)}']), 500


# ==================== RESOURCE UPDATE ====================

@resources_bp.route('/<int:resource_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_resource(resource_id):
    """
    Edit an existing resource.
    
    Access Control:
    - Admins can edit any resource
    - Staff can only edit resources they created
    - Students cannot edit resources
    """
    resource = ResourceDAL.get_resource_by_id(resource_id)
    
    if not resource:
        flash('Resource not found.', 'error')
        return redirect(url_for('resources.list_resources'))
    
    # Check permissions
    is_owner = current_user.user_id == resource.owner_id
    is_admin = current_user.role == 'admin'
    is_staff = current_user.role == 'staff'
    
    if not (is_admin or (is_staff and is_owner)):
        flash('You do not have permission to edit this resource.', 'error')
        return redirect(url_for('resources.get_resource', resource_id=resource_id))
    
    if request.method == 'GET':
        return render_template('resources/edit.html', resource=resource)
    
    # POST: Process form submission
    is_valid, errors = validate_resource_creation_data(request.form)
    
    if not is_valid:
        return render_template('resources/edit.html',
                             resource=resource,
                             errors=errors), 400
    
    try:
        # Extract form data
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip() or None
        capacity = request.form.get('capacity', '').strip()
        requires_approval = request.form.get('requires_approval') == 'on'
        
        # Convert capacity to int if provided
        capacity_int = int(capacity) if capacity else None
        
        # Update resource using ResourceDAL
        updated_resource = ResourceDAL.update_resource(
            resource_id=resource_id,
            title=title,
            category=category,
            location=location,
            description=description,
            capacity=capacity_int,
            requires_approval=requires_approval
        )
        
        if updated_resource:
            flash(f'Resource "{title}" updated successfully!', 'success')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        else:
            flash('Failed to update resource. Please try again.', 'error')
            return render_template('resources/edit.html',
                                 resource=resource,
                                 errors=['Failed to update resource']), 500
    
    except Exception as e:
        flash('An error occurred while updating the resource.', 'error')
        return render_template('resources/edit.html',
                             resource=resource,
                             errors=[f'Server error: {str(e)}']), 500


# ==================== RESOURCE DELETION ====================

@resources_bp.route('/<int:resource_id>/delete', methods=['POST'])
@login_required
def delete_resource(resource_id):
    """
    Delete a resource.
    
    Access Control:
    - Admins can delete any resource
    - Staff can only delete resources they created
    - Students cannot delete resources
    """
    resource = ResourceDAL.get_resource_by_id(resource_id)
    
    if not resource:
        flash('Resource not found.', 'error')
        return redirect(url_for('resources.list_resources'))
    
    # Check permissions
    is_owner = current_user.user_id == resource.owner_id
    is_admin = current_user.role == 'admin'
    is_staff = current_user.role == 'staff'
    
    if not (is_admin or (is_staff and is_owner)):
        flash('You do not have permission to delete this resource.', 'error')
        return redirect(url_for('resources.get_resource', resource_id=resource_id))
    
    try:
        # Store title for success message
        resource_title = resource.title
        
        # Delete resource using ResourceDAL
        success = ResourceDAL.delete_resource(resource_id)
        
        if success:
            flash(f'Resource "{resource_title}" deleted successfully!', 'success')
            return redirect(url_for('resources.list_resources'))
        else:
            flash('Failed to delete resource. Please try again.', 'error')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
    
    except Exception as e:
        flash('An error occurred while deleting the resource.', 'error')
        return redirect(url_for('resources.get_resource', resource_id=resource_id))


# ==================== BOOKING CREATION ====================

@resources_bp.route('/<int:resource_id>/book', methods=['GET', 'POST'])
@login_required
def create_booking(resource_id):
    """
    Create a booking for a resource.
    """
    current_app.logger.info(f"Booking route accessed! Method: {request.method}, Resource ID: {resource_id}")
    
    # Verify resource exists
    resource = ResourceDAL.get_resource_by_id(resource_id)
    if not resource:
        flash('Resource not found.', 'error')
        return redirect(url_for('resources.list_resources'))
    
    if request.method == 'GET':
        return redirect(url_for('resources.get_resource', resource_id=resource_id))
    
    # POST: Process booking form
    try:
        from datetime import datetime, timedelta
        from src.data_access.booking_dal import BookingDAL
        
        current_app.logger.info(f"Processing booking form submission for resource {resource_id}")
        
        # Extract form data
        booking_date = request.form.get('booking_date', '').strip()
        start_time = request.form.get('start_time', '').strip() 
        duration = request.form.get('duration', '').strip()
        requester_notes = request.form.get('requester_notes', '').strip()
        
        current_app.logger.info(f"Form data: date={booking_date}, time={start_time}, duration={duration}, notes={requester_notes}")
        
        # Validate required fields
        if not all([booking_date, start_time, duration]):
            current_app.logger.warning("Missing required fields")
            flash('Please fill in all required booking fields.', 'error')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        
        current_app.logger.info("Form validation passed, parsing dates...")
        
        # Parse date and time
        try:
            # Parse booking date (format: YYYY-MM-DD)
            date_obj = datetime.strptime(booking_date, '%Y-%m-%d').date()
            
            # Parse start time (format: HH:MM)
            time_obj = datetime.strptime(start_time, '%H:%M').time()
            
            # Combine date and time
            start_datetime = datetime.combine(date_obj, time_obj)
            
            # Calculate end datetime based on duration
            duration_hours = float(duration)
            end_datetime = start_datetime + timedelta(hours=duration_hours)
            
            current_app.logger.info(f"Parsed datetime: {start_datetime} to {end_datetime}")
            
        except ValueError as e:
            current_app.logger.error(f"Date parsing error: {str(e)}")
            flash(f'Invalid date/time format: {str(e)}', 'error')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        
        # Validate booking is in the future
        if start_datetime <= datetime.now():
            current_app.logger.warning("Booking time is in the past")
            flash('Booking time must be in the future.', 'error')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        
        current_app.logger.info("Checking for conflicts...")
        
        # Check for conflicts
        conflicts = BookingDAL.check_conflict(resource_id, start_datetime, end_datetime)
        if conflicts:
            current_app.logger.warning(f"Found {len(conflicts)} conflicts")
            conflict_list = []
            for conflict in conflicts:
                conflict_list.append(f"{conflict.start_datetime.strftime('%Y-%m-%d %H:%M')} - {conflict.end_datetime.strftime('%H:%M')}")
            flash(f'Time slot conflicts with existing bookings: {"; ".join(conflict_list)}', 'error')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        
        current_app.logger.info("No conflicts found, determining status...")
        
        # Determine initial status based on approval requirements
        initial_status = 'pending' if resource.requires_approval else 'approved'
        current_app.logger.info(f"Initial status will be: {initial_status}")
        
        current_app.logger.info("Creating booking...")
        
        # Create the booking
        print(f"[DEBUG] About to call BookingDAL.create_booking with params:")
        print(f"[DEBUG] - resource_id: {resource_id}")
        print(f"[DEBUG] - requester_id: {current_user.user_id}")
        print(f"[DEBUG] - start_datetime: {start_datetime}")
        print(f"[DEBUG] - end_datetime: {end_datetime}")
        print(f"[DEBUG] - special_requests: {requester_notes}")
        
        booking = BookingDAL.create_booking(
            resource_id=resource_id,
            requester_id=current_user.user_id,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            special_requests=requester_notes,
            status=initial_status
        )
        
        current_app.logger.info(f"BookingDAL.create_booking returned: {booking}")
        
        if booking:
            current_app.logger.info(f"Booking created successfully with ID: {booking.booking_id}")
            
            if resource.requires_approval:
                flash(f'Booking request submitted for approval! Date: {booking_date}, Time: {start_time}, Duration: {duration} hours. Booking ID: {booking.booking_id}', 'info')
            else:
                flash(f'Booking confirmed! Date: {booking_date}, Time: {start_time}, Duration: {duration} hours. Booking ID: {booking.booking_id}', 'success')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        else:
            current_app.logger.error("BookingDAL.create_booking returned None")
            flash('Failed to create booking. BookingDAL.create_booking returned None.', 'error')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        
    except ValueError as e:
        current_app.logger.error(f"Validation error in booking: {str(e)}")
        flash(f'Booking error: {str(e)}', 'error')
        return redirect(url_for('resources.get_resource', resource_id=resource_id))
    except Exception as e:
        current_app.logger.error(f"Error processing booking: {str(e)}")
        flash('An error occurred while processing your booking. Please try again.', 'error')
        return redirect(url_for('resources.get_resource', resource_id=resource_id))
