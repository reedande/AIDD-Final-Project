"""
Bookings Blueprint
Handles booking operations (create, approve, reject, cancel)

Security:
- Booking creation requires authentication
- Server-side validation on all required fields
- CSRF protection on all forms
- User cannot book draft/archived resources
- Conflict checking prevents double-booking
- Approval workflow based on resource requirements
"""
from flask import Blueprint, request, redirect, url_for, flash, jsonify, current_app, Response
from flask_login import login_required, current_user
from datetime import datetime
from functools import wraps

from src.data_access.booking_dal import BookingDAL
from src.data_access.resource_dal import ResourceDAL
from src.data_access.message_dal import MessageDAL
from src.utils.ical_generator import generate_ical_content, get_safe_filename

bookings_bp = Blueprint('bookings', __name__, url_prefix='/bookings')


# ==================== BOOKING LISTING ====================

@bookings_bp.route('/', methods=['GET'])
@login_required
def list_bookings():
    """
    List user's bookings.
    
    Returns:
        Rendered template with user's bookings and pending approvals for owned resources
    """
    try:
        from flask import render_template
        
        current_app.logger.info(f"My Bookings accessed by user {current_user.user_id} ({current_user.name})")
        
        # Get all bookings where user is requester
        my_bookings = BookingDAL.get_bookings_for_user(current_user.user_id) or []
        current_app.logger.info(f"Found {len(my_bookings)} bookings for user {current_user.user_id}")
        
        # Get pending bookings that need approval from resource owner
        pending_approvals = BookingDAL.get_pending_bookings() or []
        # Filter to only those for user's resources
        pending_for_user = [b for b in pending_approvals if b.resource.owner_id == current_user.user_id]
        current_app.logger.info(f"Found {len(pending_for_user)} pending approvals for user's resources")
        
        return render_template('bookings/list.html',
                             my_bookings=my_bookings,
                             pending_approvals=pending_for_user)
    
    except Exception as e:
        flash(f'An error occurred while fetching bookings: {str(e)}', 'error')
        return redirect(url_for('main.index'))


# ==================== VALIDATION HELPERS ====================

def validate_booking_form_data(data):
    """
    Validate booking form data from the booking modal.
    
    Args:
        data: Dictionary of form data (booking_date, start_time, duration, etc.)
        
    Returns:
        tuple: (is_valid, errors_list, parsed_data)
    """
    errors = []
    parsed_data = {}
    
    # Resource ID validation
    resource_id_str = data.get('resource_id', '').strip()
    if not resource_id_str:
        errors.append("Resource ID is required")
    else:
        try:
            resource_id = int(resource_id_str)
            if resource_id < 1:
                errors.append("Resource ID must be a positive number")
            else:
                parsed_data['resource_id'] = resource_id
        except ValueError:
            errors.append("Resource ID must be a valid number")
    
    # Date validation
    booking_date_str = data.get('booking_date', '').strip()
    if not booking_date_str:
        errors.append("Booking date is required")
    
    # Time validation
    start_time_str = data.get('start_time', '').strip()
    if not start_time_str:
        errors.append("Start time is required")
    
    # Duration validation
    duration_str = data.get('duration', '').strip()
    if not duration_str:
        errors.append("Duration is required")
    else:
        try:
            duration = int(duration_str)
            if duration < 1 or duration > 12:
                errors.append("Duration must be between 1 and 12 hours")
            else:
                parsed_data['duration'] = duration
        except ValueError:
            errors.append("Duration must be a valid number")
    
    # If we have date, time, and duration, create datetime objects
    if booking_date_str and start_time_str and 'duration' in parsed_data:
        try:
            from datetime import datetime, timedelta
            
            # Parse date and time
            date_obj = datetime.strptime(booking_date_str, '%Y-%m-%d').date()
            time_obj = datetime.strptime(start_time_str, '%H:%M').time()
            
            # Create start datetime
            start_datetime = datetime.combine(date_obj, time_obj)
            
            # Create end datetime
            end_datetime = start_datetime + timedelta(hours=parsed_data['duration'])
            
            # Check if booking is in the past
            now = datetime.now()
            if start_datetime < now:
                errors.append("Cannot book in the past")
            
            # Check if booking is too far in future (optional limit: 6 months)
            max_future = now + timedelta(days=180)
            if start_datetime > max_future:
                errors.append("Cannot book more than 6 months in advance")
            
            parsed_data['start_datetime'] = start_datetime
            parsed_data['end_datetime'] = end_datetime
            
        except ValueError as e:
            errors.append(f"Invalid date or time format: {str(e)}")
    
    # Notes validation (optional)
    requester_notes = data.get('requester_notes', '').strip()
    if requester_notes:
        if len(requester_notes) > 500:
            errors.append("Notes must be 500 characters or less")
        else:
            parsed_data['requester_notes'] = requester_notes
    
    # Attendees validation (optional)
    attendees_str = data.get('attendees', '').strip()
    if attendees_str:
        try:
            attendees = int(attendees_str)
            if attendees < 1:
                errors.append("Number of attendees must be at least 1")
            else:
                parsed_data['attendees'] = attendees
        except ValueError:
            errors.append("Number of attendees must be a valid number")
    
    return len(errors) == 0, errors, parsed_data


def validate_booking_data(data):
    """
    Validate booking form data.
    
    Args:
        data: Dictionary of form data (dict-like, can be form data or JSON)
        
    Returns:
        tuple: (is_valid, errors_list, parsed_data)
    """
    errors = []
    parsed_data = {}
    
    # Resource ID validation
    resource_id_str = data.get('resource_id', '')
    # Handle both string (form) and int (JSON) formats
    if isinstance(resource_id_str, int):
        resource_id_str = str(resource_id_str)
    else:
        resource_id_str = resource_id_str.strip() if resource_id_str else ''
    
    if not resource_id_str:
        errors.append("Resource ID is required")
    else:
        try:
            resource_id = int(resource_id_str)
            if resource_id < 1:
                errors.append("Resource ID must be a positive number")
            else:
                parsed_data['resource_id'] = resource_id
        except ValueError:
            errors.append("Resource ID must be a valid number")
    
    # Start datetime validation
    start_datetime_str = data.get('start_datetime', '')
    if isinstance(start_datetime_str, str):
        start_datetime_str = start_datetime_str.strip()
    else:
        start_datetime_str = str(start_datetime_str)
    
    if not start_datetime_str:
        errors.append("Start date/time is required")
    else:
        try:
            # Support formats: "2025-11-15T14:00" (HTML datetime input)
            # or "2025-11-15 14:00" (fallback)
            # or datetime object (shouldn't happen but handle it)
            if isinstance(start_datetime_str, datetime):
                start_datetime = start_datetime_str
            elif 'T' in start_datetime_str:
                start_datetime = datetime.fromisoformat(start_datetime_str)
            else:
                start_datetime = datetime.strptime(start_datetime_str, '%Y-%m-%d %H:%M')
            parsed_data['start_datetime'] = start_datetime
        except (ValueError, AttributeError):
            errors.append(f"Invalid start date/time format. Use format: YYYY-MM-DD HH:MM")
    
    # End datetime validation
    end_datetime_str = data.get('end_datetime', '')
    if isinstance(end_datetime_str, str):
        end_datetime_str = end_datetime_str.strip()
    else:
        end_datetime_str = str(end_datetime_str)
    
    if not end_datetime_str:
        errors.append("End date/time is required")
    else:
        try:
            # Support formats: "2025-11-15T14:00" (HTML datetime input)
            # or "2025-11-15 14:00" (fallback)
            # or datetime object (shouldn't happen but handle it)
            if isinstance(end_datetime_str, datetime):
                end_datetime = end_datetime_str
            elif 'T' in end_datetime_str:
                end_datetime = datetime.fromisoformat(end_datetime_str)
            else:
                end_datetime = datetime.strptime(end_datetime_str, '%Y-%m-%d %H:%M')
            parsed_data['end_datetime'] = end_datetime
        except (ValueError, AttributeError):
            errors.append(f"Invalid end date/time format. Use format: YYYY-MM-DD HH:MM")
    
    # Date validation (if both were parsed successfully)
    if 'start_datetime' in parsed_data and 'end_datetime' in parsed_data:
        if parsed_data['start_datetime'] >= parsed_data['end_datetime']:
            errors.append("Start time must be before end time")
        
        # Check if booking is in the past (allow current time, but not past)
        if parsed_data['start_datetime'] < datetime.utcnow():
            errors.append("Cannot book in the past")
    
    # Notes validation (optional)
    requester_notes = data.get('requester_notes', '')
    if isinstance(requester_notes, str):
        requester_notes = requester_notes.strip()
    else:
        requester_notes = str(requester_notes).strip()
    
    if requester_notes:
        if len(requester_notes) > 1000:
            errors.append("Notes must be 1000 characters or less")
        parsed_data['requester_notes'] = requester_notes
    else:
        parsed_data['requester_notes'] = None
    
    return len(errors) == 0, errors, parsed_data


# ==================== BOOKING CREATION ====================

@bookings_bp.route('/test', methods=['GET'])
def test_route():
    """Simple test route to verify blueprint is working"""
    current_app.logger.info("Test route accessed")
    return "Bookings blueprint is working!"

@bookings_bp.route('/minimal', methods=['GET'])
def minimal():
    """Absolutely minimal route"""
    return "MINIMAL WORKS"
def simple_debug():
    """Very simple debug route"""
    try:
        from flask import current_app
        current_app.logger.info("Simple debug route accessed")
        try:
            user_auth = current_user.is_authenticated if hasattr(current_user, 'is_authenticated') else False
            user_id = current_user.user_id if hasattr(current_user, 'user_id') and current_user.is_authenticated else 'None'
        except:
            user_auth = False
            user_id = 'Error accessing current_user'
        
        return f"Simple debug working. User authenticated: {user_auth}, User ID: {user_id}"
    except Exception as e:
        return f"Error: {str(e)}"

@bookings_bp.route('/db-test', methods=['GET'])
def db_test():
    """Test database connectivity"""
    try:
        from src.models.booking import Booking
        from src.models.user import User
        from src.models.resource import Resource
        
        # Try to query something simple
        user_count = User.query.count()
        resource_count = Resource.query.count()
        booking_count = Booking.query.count()
        
        try:
            current_user_id = current_user.user_id if hasattr(current_user, 'user_id') and current_user.is_authenticated else 'Not logged in'
        except:
            current_user_id = 'Error accessing current_user'
        
        return f"""
        Database Test Results:
        - Users: {user_count}
        - Resources: {resource_count} 
        - Bookings: {booking_count}
        - Current user ID: {current_user_id}
        """
    except Exception as e:
        return f"Database error: {str(e)}"

@bookings_bp.route('/debug', methods=['GET'])
@login_required
def debug_bookings():
    """Debug route to check what bookings exist in database"""
    from flask import jsonify
    try:
        from src.models.booking import Booking
        
        current_app.logger.info(f"Debug endpoint accessed by user {current_user.user_id}")
        
        # Get all bookings
        all_bookings = Booking.query.all()
        current_app.logger.info(f"Total bookings in database: {len(all_bookings)}")
        
        # Get current user's bookings
        user_bookings = Booking.query.filter_by(requester_id=current_user.user_id).all()
        current_app.logger.info(f"User {current_user.user_id} has {len(user_bookings)} bookings")
        
        debug_info = {
            'current_user_id': current_user.user_id,
            'current_user_name': current_user.name,
            'total_bookings_in_db': len(all_bookings),
            'user_bookings_count': len(user_bookings),
            'all_bookings': [
                {
                    'id': b.booking_id,
                    'requester_id': b.requester_id,
                    'resource_id': b.resource_id,
                    'status': b.status,
                    'start': b.start_datetime.isoformat() if b.start_datetime else None,
                    'end': b.end_datetime.isoformat() if b.end_datetime else None
                } for b in all_bookings
            ],
            'user_bookings': [
                {
                    'id': b.booking_id,
                    'resource_id': b.resource_id,
                    'status': b.status,
                    'start': b.start_datetime.isoformat() if b.start_datetime else None,
                    'end': b.end_datetime.isoformat() if b.end_datetime else None
                } for b in user_bookings
            ]
        }
        
        return jsonify(debug_info)
        
    except Exception as e:
        current_app.logger.error(f"Error in debug endpoint: {str(e)}")
        return jsonify({'error': str(e), 'user_id': current_user.user_id if current_user else 'None'})

@bookings_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_booking():
    """
    Create a new booking from the booking form.
    """
    if request.method == 'GET':
        return "GET request to booking create route - this should be a POST"
        
    try:
        # Simple test response first
        flash("Booking route hit! This is a test message.", 'info')
        
        # Get resource_id to redirect back
        resource_id = request.form.get('resource_id')
        if resource_id:
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        else:
            return redirect(url_for('resources.list_resources'))
            
    except Exception as e:
        flash(f"Error: {str(e)}", 'error')
        return redirect(url_for('resources.list_resources'))


@bookings_bp.route('/', methods=['POST'])
@login_required
def create_booking_api():
    """
    Request a new booking (create/reserve a resource).
    
    Access: Authenticated users only
    
    Form Fields (Required):
        - resource_id: ID of resource to book
        - start_datetime: Start time (datetime string or HTML datetime input)
        - end_datetime: End time (datetime string or HTML datetime input)
    
    Form Fields (Optional):
        - requester_notes: User notes about the booking (max 1000 chars)
    
    Returns:
        - POST (form submission): JSON with success/error or redirect on conflict
        - GET: Display booking form for resource
    
    Status Assignment:
        - If resource.requires_approval = False: Booking immediately 'approved'
        - If resource.requires_approval = True: Booking stays 'pending' (awaits approval)
    
    Conflict Handling:
        - If time slot conflicts with existing booking: Error message returned
        - User sees available/unavailable times
        - Suggestion: Try different time or different resource
    """
    # Validate JSON or form data
    if request.is_json:
        data = request.get_json()
        content_type = 'json'
    else:
        data = request.form
        content_type = 'form'
    
    # Validate booking data
    is_valid, errors, parsed_data = validate_booking_data(data)
    
    if not is_valid:
        error_msg = "; ".join(errors)
        
        # Return appropriate response based on content type
        if content_type == 'json':
            return jsonify({
                'success': False,
                'error': 'Validation error',
                'errors': errors
            }), 400
        else:
            # For form submission, redirect back with flash messages
            for error in errors:
                flash(error, 'error')
            return redirect(request.referrer or url_for('resources.list_resources')), 400
    
    try:
        # Get resource to verify it exists and is published
        resource_id = parsed_data['resource_id']
        resource = ResourceDAL.get_resource_by_id(resource_id)
        
        if not resource:
            msg = "Resource not found"
            if content_type == 'json':
                return jsonify({'success': False, 'error': msg}), 404
            else:
                flash(msg, 'error')
                return redirect(request.referrer or url_for('resources.list_resources')), 404
        
        # Check if resource is published
        if resource.status != 'published':
            msg = f"Cannot book {resource.status} resource"
            if content_type == 'json':
                return jsonify({'success': False, 'error': msg}), 400
            else:
                flash(msg, 'error')
                return redirect(request.referrer or url_for('resources.list_resources')), 400
        
        # Check for conflicts using BookingDAL.check_conflict()
        conflicts = BookingDAL.check_conflict(
            resource_id=resource_id,
            start_datetime=parsed_data['start_datetime'],
            end_datetime=parsed_data['end_datetime']
        )
        
        if conflicts:
            # Time slot has conflicts
            conflict_times = []
            for conflict in conflicts:
                conflict_times.append(f"{conflict.start_datetime.strftime('%Y-%m-%d %H:%M')} to {conflict.end_datetime.strftime('%Y-%m-%d %H:%M')}")
            
            msg = f"Time slot is not available. Conflicting bookings: {', '.join(conflict_times)}"
            
            if content_type == 'json':
                return jsonify({
                    'success': False,
                    'error': 'Booking conflict',
                    'message': msg,
                    'conflicts': [
                        {
                            'start': conflict.start_datetime.isoformat(),
                            'end': conflict.end_datetime.isoformat(),
                            'requester': conflict.requester.name if conflict.requester else 'Unknown'
                        }
                        for conflict in conflicts
                    ]
                }), 409
            else:
                flash(msg, 'warning')
                return redirect(request.referrer or url_for('resources.get_resource', resource_id=resource_id)), 409
        
        # Determine initial status based on resource requirements
        # If resource requires approval -> 'pending'
        # If resource doesn't require approval -> 'approved'
        initial_status = 'pending' if resource.requires_approval else 'approved'
        
        # Create booking using BookingDAL.create_booking()
        booking = BookingDAL.create_booking(
            resource_id=resource_id,
            requester_id=current_user.user_id,
            start_datetime=parsed_data['start_datetime'],
            end_datetime=parsed_data['end_datetime'],
            special_requests=parsed_data.get('requester_notes'),
            status=initial_status
        )
        
        if not booking:
            msg = "Failed to create booking"
            if content_type == 'json':
                return jsonify({'success': False, 'error': msg}), 500
            else:
                flash(msg, 'error')
                return redirect(request.referrer or url_for('resources.get_resource', resource_id=resource_id)), 500
        
        # If resource requires approval, create message thread between booker and resource owner
        if resource.requires_approval and resource.owner_id != current_user.user_id:
            try:
                # Create initial message thread for booking discussion
                start_time = parsed_data['start_datetime'].strftime('%Y-%m-%d %H:%M')
                end_time = parsed_data['end_datetime'].strftime('%Y-%m-%d %H:%M')
                
                initial_message = f"""Hello! I've requested to book "{resource.title}" from {start_time} to {end_time}.

{parsed_data.get('requester_notes', 'No additional notes provided.')}

Please let me know if you need any additional information or have any questions about this booking request.

Thanks!"""
                
                # Create message within the same database session
                message = MessageDAL.create_message(
                    sender_id=current_user.user_id,
                    receiver_id=resource.owner_id,
                    content=initial_message,
                    subject=f"Booking Request: {resource.title}",
                    related_booking_id=booking.booking_id,
                    related_resource_id=resource_id
                )
                
                if message:
                    current_app.logger.info(f"Created message thread {message.thread_id} for booking {booking.booking_id}")
                else:
                    current_app.logger.warning(f"Message creation returned None for booking {booking.booking_id}")
                
            except Exception as e:
                # Don't fail the booking if message creation fails, but log the error
                current_app.logger.error(f"Failed to create message thread for booking {booking.booking_id}: {str(e)}")
                import traceback
                current_app.logger.error(f"Message creation traceback: {traceback.format_exc()}")
                pass
        
        # Success response
        if initial_status == 'pending':
            success_msg = f"Booking request submitted! Waiting for approval from {resource.owner.name}."
            if resource.requires_approval and resource.owner_id != current_user.user_id:
                success_msg += f" A message thread has been created so you can communicate with {resource.owner.name} about your request."
        else:
            success_msg = f"Booking confirmed! {resource.title} is reserved for you."
        
        if content_type == 'json':
            return jsonify({
                'success': True,
                'message': success_msg,
                'booking_id': booking.booking_id,
                'status': booking.status,
                'requires_approval': resource.requires_approval
            }), 201
        else:
            flash(success_msg, 'success')
            return redirect(url_for('resources.get_resource', resource_id=resource_id)), 201
    
    except ValueError as e:
        # Caught by BookingDAL validation
        msg = str(e)
        if content_type == 'json':
            return jsonify({'success': False, 'error': msg}), 400
        else:
            flash(msg, 'error')
            return redirect(request.referrer or url_for('resources.list_resources')), 400
    
    except Exception as e:
        # Unexpected error
        msg = f"An error occurred while creating the booking: {str(e)}"
        if content_type == 'json':
            return jsonify({'success': False, 'error': msg}), 500
        else:
            flash(msg, 'error')
            return redirect(request.referrer or url_for('resources.list_resources')), 500


@bookings_bp.route('/<int:booking_id>', methods=['GET'])
@login_required
def get_booking(booking_id):
    """
    Get booking details.
    
    Access:
        - Booking requester can view their own booking
        - Resource owner can view bookings for their resources
        - Admin can view any booking
    """
    try:
        booking = BookingDAL.get_booking(booking_id)
        
        if not booking:
            flash('Booking not found.', 'error')
            return redirect(url_for('main.index')), 404
        
        # Check access permissions
        is_requester = current_user.user_id == booking.requester_id
        is_resource_owner = current_user.user_id == booking.resource.owner_id
        is_admin = current_user.role == 'admin'
        
        if not (is_requester or is_resource_owner or is_admin):
            flash('You do not have permission to view this booking.', 'error')
            return redirect(url_for('main.index')), 403
        
        return jsonify({
            'booking_id': booking.booking_id,
            'resource_id': booking.resource_id,
            'resource_title': booking.resource.title,
            'requester_id': booking.requester_id,
            'requester_name': booking.requester.name,
            'start_datetime': booking.start_datetime.isoformat(),
            'end_datetime': booking.end_datetime.isoformat(),
            'status': booking.status,
            'requester_notes': booking.requester_notes,
            'created_at': booking.created_at.isoformat(),
            'approved_at': booking.approved_at.isoformat() if booking.approved_at else None
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bookings_bp.route('/<int:booking_id>/approve', methods=['PUT', 'POST'])
@login_required
def approve_booking(booking_id):
    """
    Approve a pending booking.
    
    Access: Resource owner or admin only
    
    Request Body (JSON):
        - admin_notes: Optional approval notes
    """
    try:
        booking = BookingDAL.get_booking(booking_id)
        
        if not booking:
            return jsonify({'success': False, 'error': 'Booking not found'}), 404
        
        # Check access permissions (resource owner or admin)
        is_resource_owner = current_user.user_id == booking.resource.owner_id
        is_admin = current_user.role == 'admin'
        
        if not (is_resource_owner or is_admin):
            return jsonify({'success': False, 'error': 'You do not have permission to approve this booking'}), 403
        
        # Check if booking is pending
        if booking.status != 'pending':
            return jsonify({'success': False, 'error': f'Cannot approve booking with status "{booking.status}"'}), 400
        
        # Get approval notes from request (support both JSON and form data)
        if request.is_json:
            data = request.get_json()
            admin_notes = data.get('admin_notes', '').strip() or None
        else:
            admin_notes = request.form.get('admin_notes', '').strip() or None
        
        # Approve booking
        approved = BookingDAL.approve_booking(booking.booking_id)
        
        if approved:
            # Handle different response types
            if request.is_json:
                return jsonify({
                    'success': True,
                    'message': f'Booking #{booking.booking_id} approved',
                    'booking_id': booking.booking_id,
                    'status': 'approved',
                    'approved_at': approved.approved_at.isoformat()
                }), 200
            else:
                flash(f'Booking #{booking.booking_id} has been approved successfully!', 'success')
                return redirect(url_for('bookings.list_bookings'))
        else:
            if request.is_json:
                return jsonify({'success': False, 'error': 'Failed to approve booking'}), 500
            else:
                flash('Failed to approve booking. Please try again.', 'error')
                return redirect(url_for('bookings.list_bookings'))
    
    except Exception as e:
        if request.is_json:
            return jsonify({'success': False, 'error': str(e)}), 500
        else:
            flash(f'Error approving booking: {str(e)}', 'error')
            return redirect(url_for('bookings.list_bookings'))


@bookings_bp.route('/<int:booking_id>/reject', methods=['PUT', 'POST'])
@login_required
def reject_booking(booking_id):
    """
    Reject a pending booking.
    
    Access: Resource owner or admin only
    
    Request Body (JSON):
        - reason: Required reason for rejection
    """
    try:
        booking = BookingDAL.get_booking(booking_id)
        
        if not booking:
            return jsonify({'success': False, 'error': 'Booking not found'}), 404
        
        # Check access permissions (resource owner or admin)
        is_resource_owner = current_user.user_id == booking.resource.owner_id
        is_admin = current_user.role == 'admin'
        
        if not (is_resource_owner or is_admin):
            return jsonify({'success': False, 'error': 'You do not have permission to reject this booking'}), 403
        
        # Check if booking is pending
        if booking.status != 'pending':
            return jsonify({'success': False, 'error': f'Cannot reject booking with status "{booking.status}"'}), 400
        
        # Get reason from request (support both JSON and form data)
        if request.is_json:
            data = request.get_json()
            reason = data.get('reason', '').strip()
        else:
            reason = request.form.get('reason', '').strip()
        
        if not reason:
            return jsonify({'success': False, 'error': 'Rejection reason is required'}), 400
        
        # Reject booking
        rejected = BookingDAL.reject_booking(booking.booking_id)
        
        if rejected:
            # Handle different response types
            if request.is_json:
                return jsonify({
                    'success': True,
                    'message': f'Booking #{booking.booking_id} rejected',
                    'booking_id': booking.booking_id,
                    'status': 'rejected'
                }), 200
            else:
                flash(f'Booking #{booking.booking_id} has been rejected successfully!', 'success')
                return redirect(url_for('bookings.list_bookings'))
        else:
            if request.is_json:
                return jsonify({'success': False, 'error': 'Failed to reject booking'}), 500
            else:
                flash('Failed to reject booking. Please try again.', 'error')
                return redirect(url_for('bookings.list_bookings'))
    
    except Exception as e:
        if request.is_json:
            return jsonify({'success': False, 'error': str(e)}), 500
        else:
            flash(f'Error rejecting booking: {str(e)}', 'error')
            return redirect(url_for('bookings.list_bookings'))


@bookings_bp.route('/<int:booking_id>/cancel', methods=['PUT', 'POST'])
@login_required
def cancel_booking(booking_id):
    """
    Cancel a booking.
    
    Access:
        - Booking requester can cancel their own booking
        - Resource owner can cancel bookings for their resources
        - Admin can cancel any booking
    """
    try:
        booking = BookingDAL.get_booking(booking_id)
        
        if not booking:
            if request.is_json:
                return jsonify({'success': False, 'error': 'Booking not found'}), 404
            else:
                flash('Booking not found.', 'error')
                return redirect(url_for('bookings.list_bookings'))
        
        # Check access permissions
        is_requester = current_user.user_id == booking.requester_id
        is_resource_owner = current_user.user_id == booking.resource.owner_id
        is_admin = current_user.role == 'admin'
        
        if not (is_requester or is_resource_owner or is_admin):
            if request.is_json:
                return jsonify({'success': False, 'error': 'You do not have permission to cancel this booking'}), 403
            else:
                flash('You do not have permission to cancel this booking.', 'error')
                return redirect(url_for('bookings.list_bookings'))
        
        # Check if booking can be cancelled
        if booking.status == 'completed':
            if request.is_json:
                return jsonify({'success': False, 'error': 'Cannot cancel a completed booking'}), 400
            else:
                flash('Cannot cancel a completed booking.', 'error')
                return redirect(url_for('bookings.list_bookings'))
        if booking.status == 'cancelled':
            if request.is_json:
                return jsonify({'success': False, 'error': 'Booking is already cancelled'}), 400
            else:
                flash('Booking is already cancelled.', 'warning')
                return redirect(url_for('bookings.list_bookings'))
        
        # Cancel booking
        cancelled = BookingDAL.cancel_booking(booking.booking_id)
        
        if cancelled:
            # Handle different response types
            if request.is_json:
                return jsonify({
                    'success': True,
                    'message': f'Booking #{booking.booking_id} cancelled',
                    'booking_id': booking.booking_id,
                    'status': 'cancelled'
                }), 200
            else:
                flash(f'Booking #{booking.booking_id} has been cancelled successfully!', 'success')
                return redirect(url_for('bookings.list_bookings'))
        else:
            if request.is_json:
                return jsonify({'success': False, 'error': 'Failed to cancel booking'}), 500
            else:
                flash('Failed to cancel booking. Please try again.', 'error')
                return redirect(url_for('bookings.list_bookings'))
    
    except Exception as e:
        if request.is_json:
            return jsonify({'success': False, 'error': str(e)}), 500
        else:
            flash(f'Error cancelling booking: {str(e)}', 'error')
            return redirect(url_for('bookings.list_bookings'))


# ==================== iCAL EXPORT ====================

@bookings_bp.route('/export/ical', methods=['GET'])
@login_required
def export_ical():
    """
    Export user's bookings as iCal file
    
    Query Parameters:
        - status: Filter by booking status (optional)
        - resource_id: Filter by specific resource (optional)
        - start_date: Filter bookings from date (YYYY-MM-DD, optional)
        - end_date: Filter bookings to date (YYYY-MM-DD, optional)
    
    Returns:
        iCal (.ics) file download
    """
    try:
        # Get filter parameters
        status_filter = request.args.get('status')
        resource_id = request.args.get('resource_id', type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # Build filter criteria
        filters = {'requester_id': current_user.user_id}
        
        if status_filter and status_filter in ['pending', 'approved', 'rejected', 'cancelled', 'completed']:
            filters['status'] = status_filter
            
        if resource_id:
            filters['resource_id'] = resource_id
            
        # Date filtering (if provided)
        date_range = None
        if start_date or end_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
                end = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None
                if start or end:
                    date_range = (start, end)
            except ValueError:
                flash('Invalid date format. Use YYYY-MM-DD.', 'error')
                return redirect(url_for('bookings.list_bookings'))
        
        # Get bookings
        bookings = BookingDAL.get_bookings_by_criteria(filters, date_range=date_range)
        
        if not bookings:
            flash('No bookings found matching the specified criteria.', 'warning')
            return redirect(url_for('bookings.list_bookings'))
        
        # Generate iCal content
        ical_content = generate_ical_content(bookings, current_user.name)
        
        # Determine filename
        resource_name = None
        if resource_id and bookings:
            resource_name = bookings[0].resource.title
            
        filename = get_safe_filename(current_user.name, resource_name)
        
        # Create response with proper headers
        response = Response(
            ical_content,
            mimetype='text/calendar',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
                'Content-Type': 'text/calendar; charset=utf-8'
            }
        )
        
        current_app.logger.info(f"User {current_user.name} exported {len(bookings)} bookings to iCal")
        
        return response
        
    except Exception as e:
        current_app.logger.error(f"Error exporting iCal for user {current_user.user_id}: {e}")
        flash(f'Error exporting calendar: {str(e)}', 'error')
        return redirect(url_for('bookings.list_bookings'))


@bookings_bp.route('/export/ical/resource/<int:resource_id>', methods=['GET'])
@login_required  
def export_resource_ical(resource_id):
    """
    Export all user's bookings for a specific resource as iCal
    
    Args:
        resource_id: ID of the resource to export bookings for
        
    Returns:
        iCal (.ics) file download
    """
    try:
        # Get the resource first to validate it exists
        resource_dal = ResourceDAL()
        resource = resource_dal.get_resource_by_id(resource_id)
        
        if not resource:
            flash('Resource not found.', 'error')
            return redirect(url_for('bookings.list_bookings'))
        
        # Get user's bookings for this resource
        filters = {
            'requester_id': current_user.user_id,
            'resource_id': resource_id
        }
        bookings = BookingDAL.get_bookings_by_criteria(filters)
        
        if not bookings:
            flash(f'No bookings found for {resource.title}.', 'warning')
            return redirect(url_for('resources.get_resource', resource_id=resource_id))
        
        # Generate iCal content
        ical_content = generate_ical_content(bookings, current_user.name)
        
        # Create filename with resource name
        filename = get_safe_filename(current_user.name, resource.title)
        
        # Create response
        response = Response(
            ical_content,
            mimetype='text/calendar',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
                'Content-Type': 'text/calendar; charset=utf-8'
            }
        )
        
        current_app.logger.info(f"User {current_user.name} exported {len(bookings)} bookings for resource {resource.title}")
        
        return response
        
    except Exception as e:
        current_app.logger.error(f"Error exporting resource iCal: {e}")
        flash(f'Error exporting calendar: {str(e)}', 'error')
        return redirect(url_for('bookings.list_bookings'))
