"""
Messages Blueprint
Handles messaging/communication between users
"""
from flask import Blueprint, request, jsonify, flash, redirect, url_for, render_template, current_app
from flask_login import login_required, current_user

from src.data_access.message_dal import MessageDAL

messages_bp = Blueprint('messages', __name__)


def validate_message_data(data: dict) -> tuple[bool, dict]:
    """
    Validate message submission data.

    Args:
        data: Dictionary containing message data

    Returns:
        Tuple of (is_valid, errors_dict)
    """
    from src.data_access.user_dal import UserDAL
    
    errors = {}

    # Receiver ID validation
    receiver_id = data.get('receiver_id')
    if receiver_id is None:
        errors['receiver_id'] = 'Recipient is required'
    else:
        try:
            # Handle both string and int
            receiver_id = int(receiver_id)
            if receiver_id == current_user.user_id:
                errors['receiver_id'] = 'Cannot send message to yourself'
            else:
                receiver = UserDAL.get_user_by_id(receiver_id)
                if not receiver:
                    errors['receiver_id'] = 'Recipient does not exist'
        except (ValueError, TypeError):
            errors['receiver_id'] = 'Invalid recipient ID'

    # Content validation
    content = data.get('content', '').strip()
    if not content:
        errors['content'] = 'Message content is required'
    elif len(content) > 5000:
        errors['content'] = 'Message content must be 5000 characters or less'

    # Subject validation (optional)
    subject = data.get('subject', '').strip() if data.get('subject') else None
    if subject and len(subject) > 200:
        errors['subject'] = 'Subject must be 200 characters or less'

    # Thread ID validation (optional)
    thread_id = data.get('thread_id')
    if thread_id is not None:
        try:
            thread_id = int(thread_id)
        except (ValueError, TypeError):
            errors['thread_id'] = 'Invalid thread ID'

    # Resource ID validation (optional)
    resource_id = data.get('related_resource_id')
    if resource_id is not None:
        try:
            resource_id = int(resource_id)
        except (ValueError, TypeError):
            errors['related_resource_id'] = 'Invalid resource ID'

    # Booking ID validation (optional)
    booking_id = data.get('related_booking_id')
    if booking_id is not None:
        try:
            booking_id = int(booking_id)
        except (ValueError, TypeError):
            errors['related_booking_id'] = 'Invalid booking ID'

    return (len(errors) == 0, errors)


@messages_bp.route('/', methods=['GET'])
@login_required
def list_messages():
    """Display messages page with HTML template."""
    return render_template('messages/list.html')


# OLD COMPLEX BOOKING MESSAGE FUNCTION - DISABLED
# @messages_bp.route('/booking/<int:booking_id>', methods=['GET'])
# @login_required
# def message_about_booking(booking_id):
#     """Create or view messages about a specific booking."""
#     # This function has been replaced by message_from_booking() which is simpler


@messages_bp.route('/api/threads', methods=['GET'])
@login_required
def get_message_threads_api():
    """API endpoint to get message threads as JSON."""
    try:
        from src.data_access.user_dal import UserDAL
        
        # Get all threads for current user
        threads = MessageDAL.get_threads_for_user(current_user.user_id)

        thread_data = []
        for thread_id, last_message in threads:
            # Get other participant
            if last_message.sender_id == current_user.user_id:
                other_user_id = last_message.receiver_id
            else:
                other_user_id = last_message.sender_id

            other_user = UserDAL.get_user_by_id(other_user_id)

            # Count unread messages in thread
            thread_messages = MessageDAL.get_thread(thread_id)
            unread_count = sum(1 for msg in thread_messages 
                               if msg.receiver_id == current_user.user_id and not msg.is_read)

            thread_data.append({
                'thread_id': thread_id,
                'other_user': {
                    'user_id': other_user.user_id,
                    'name': other_user.name,
                    'email': other_user.email
                },
                'last_message': {
                    'message_id': last_message.message_id,
                    'content': last_message.content[:100],  # Preview
                    'timestamp': last_message.timestamp.isoformat()
                },
                'unread_count': unread_count
            })

        return jsonify({
            'success': True,
            'threads': thread_data
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@messages_bp.route('/', methods=['POST'])
@login_required
def send_message():
    """
    Send a new message.

    POST Data:
        - receiver_id (required): ID of recipient
        - content (required): Message body
        - subject (optional): Subject line
        - thread_id (optional): Existing thread ID to reply to
        - related_resource_id (optional): Resource context
        - related_booking_id (optional): Booking context

    Returns:
        JSON: {success, message_id, thread_id} or error details
        Form: Redirect to message thread view
    """
    try:
        current_app.logger.info("SEND_MESSAGE: Route accessed!")
        current_app.logger.info(f"SEND_MESSAGE: Request method={request.method}, content_type={request.content_type}")
        current_app.logger.info(f"SEND_MESSAGE: Is JSON? {request.is_json}")
        current_app.logger.info(f"Send message route accessed by user {current_user.user_id}")
        
        # Get message data from request
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()

        current_app.logger.info(f"Message data received: {data}")

        # Validate input
        is_valid, errors = validate_message_data(data)
        current_app.logger.info(f"Validation result: is_valid={is_valid}, errors={errors}")
        
        if not is_valid:
            current_app.logger.warning(f"Message validation failed: {errors}")
            if request.is_json:
                return jsonify({
                    'success': False,
                    'errors': errors
                }), 400
            else:
                for field, error_msg in errors.items():
                    flash(f"{field}: {error_msg}", 'error')
                return redirect(request.referrer or url_for('messages.list_messages'))

        # Extract validated data
        receiver_id = int(data.get('receiver_id'))
        content = data.get('content', '').strip()
        subject = data.get('subject', '').strip() if data.get('subject') else None
        thread_id = int(data.get('thread_id')) if data.get('thread_id') else None
        resource_id = int(data.get('related_resource_id')) if data.get('related_resource_id') else None
        booking_id = int(data.get('related_booking_id')) if data.get('related_booking_id') else None

        current_app.logger.info(f"Creating message: sender={current_user.user_id}, receiver={receiver_id}, content='{content[:50]}...', booking={booking_id}")

        # Create message
        message = MessageDAL.create_message(
            sender_id=current_user.user_id,
            receiver_id=receiver_id,
            content=content,
            subject=subject,
            thread_id=thread_id,
            related_resource_id=resource_id,
            related_booking_id=booking_id
        )
        
        current_app.logger.info(f"Message created successfully: ID={message.message_id}, thread={message.thread_id}")

        if request.is_json:
            return jsonify({
                'success': True,
                'message_id': message.message_id,
                'thread_id': message.thread_id,
                'timestamp': message.timestamp.isoformat()
            }), 201

        else:
            # Form submission
            flash('Message sent successfully!', 'success')
            return redirect(url_for('messages.get_thread', thread_id=message.thread_id))

    except ValueError as e:
        # Validation error from DAL (e.g., user not found)
        if request.is_json:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 400
        else:
            flash(f'Error: {str(e)}', 'error')
            return redirect(request.referrer or url_for('messages.list_messages'))

    except Exception as e:
        # Unexpected server error
        if request.is_json:
            return jsonify({
                'success': False,
                'error': f'Server error: {str(e)}'
            }), 500
        else:
            flash('Error sending message', 'error')
            return redirect(request.referrer or url_for('messages.list_messages'))


@messages_bp.route('/<int:thread_id>', methods=['GET'])
@login_required
def get_thread(thread_id):
    """
    Get a specific message thread.

    Access Control:
        Only users who are participants in the thread can view it

    Returns:
        JSON: Array of messages in thread
    """
    try:
        # Get thread with user verification
        messages = MessageDAL.get_thread(thread_id, user_id=current_user.user_id)

        if not messages:
            return jsonify({
                'success': False,
                'error': 'Thread not found or access denied'
            }), 404

        # Mark thread as read
        MessageDAL.mark_thread_as_read(thread_id, current_user.user_id)

        from src.data_access.user_dal import UserDAL
        
        message_list = [
            {
                'message_id': msg.message_id,
                'sender_id': msg.sender_id,
                'sender_name': UserDAL.get_user_by_id(msg.sender_id).name,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'is_read': msg.is_read,
                'subject': msg.subject
            }
            for msg in messages
        ]

        return jsonify({
            'success': True,
            'thread_id': thread_id,
            'messages': message_list
        }), 200

    except ValueError:
        # User not in thread
        return jsonify({
            'success': False,
            'error': 'Access denied'
        }), 403

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@messages_bp.route('/booking/<int:booking_id>')
@login_required
def message_from_booking(booking_id):
    """
    Redirect to messages page and start a conversation about a specific booking.
    This is a simple alternative to the complex booking-specific message page.
    """
    current_app.logger.info(f"message_from_booking called with booking_id={booking_id}, user={current_user.user_id}")
    try:
        from src.data_access.booking_dal import BookingDAL
        from src.data_access.resource_dal import ResourceDAL
        from src.data_access.user_dal import UserDAL
        from src.data_access.message_dal import MessageDAL
        
        # Get booking details
        current_app.logger.info(f"Getting booking details for booking_id={booking_id}")
        booking = BookingDAL.get_booking(booking_id)
        if not booking:
            current_app.logger.error(f"Booking {booking_id} not found")
            flash('Booking not found.', 'error')
            return redirect(url_for('bookings.list_bookings'))
        
        # Get resource details
        resource = ResourceDAL.get_resource_by_id(booking.resource_id)
        if not resource:
            flash('Resource not found.', 'error')
            return redirect(url_for('bookings.list_bookings'))
        
        # Determine who to message
        if current_user.user_id == booking.requester_id:
            # Requester wants to message the resource owner
            other_user_id = resource.owner_id
        elif current_user.user_id == resource.owner_id:
            # Resource owner wants to message the requester
            other_user_id = booking.requester_id
        else:
            # User is not involved in this booking
            flash('You are not authorized to message about this booking.', 'error')
            return redirect(url_for('bookings.list_bookings'))
        
        # Create or find existing message thread
        try:
            messages = MessageDAL.get_thread_with_user(current_user.user_id, other_user_id)
            has_existing_conversation = len(messages) > 0
        except Exception:
            # No conversation exists yet or error occurred
            messages = []
            has_existing_conversation = False
        
        if has_existing_conversation:
            # Existing conversation - redirect to messages page
            flash(f'Continue your conversation about {resource.title}', 'info')
        else:
            # No existing conversation - create initial message
            subject = f"Regarding booking for {resource.title}"
            content = f"Hello! I'd like to discuss the booking (#{booking_id}) for {resource.title} scheduled for {booking.start_datetime.strftime('%B %d, %Y')}."
            
            MessageDAL.create_message(
                sender_id=current_user.user_id,
                receiver_id=other_user_id,
                subject=subject,
                content=content,
                related_resource_id=resource.resource_id,
                related_booking_id=booking_id
            )
            flash(f'Started conversation about {resource.title}', 'success')
        
        return redirect(url_for('messages.list_messages'))
        
    except Exception as e:
        import traceback
        current_app.logger.error(f"Error in message_from_booking: {str(e)}")
        current_app.logger.error(f"Full traceback: {traceback.format_exc()}")
        flash('Unable to start conversation. Please try again.', 'error')
        return redirect(url_for('bookings.list_bookings'))
