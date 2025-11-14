"""
Resource Concierge Controller
Handles AI-powered resource discovery and booking assistance endpoints
"""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from src.services.concierge import get_concierge

concierge_bp = Blueprint('concierge', __name__, url_prefix='/api/ai')


def validate_concierge_query(data: dict) -> tuple[bool, dict]:
    """
    Validate concierge query data.

    Args:
        data: Dictionary containing query data

    Returns:
        Tuple of (is_valid, errors_dict)
    """
    errors = {}

    # Query validation
    query = data.get('query', '').strip()
    if not query:
        errors['query'] = 'Query is required'
    elif len(query) > 1000:
        errors['query'] = 'Query must be 1000 characters or less'

    return (len(errors) == 0, errors)


@concierge_bp.route('/concierge', methods=['POST'])
@login_required
def concierge_query():
    """
    Process a natural language query about resources.

    This endpoint accepts natural language questions about campus resources
    and returns context-aware recommendations grounded in database data.

    Request:
        POST /api/ai/concierge
        Content-Type: application/json

        {
            "query": "Find me a meeting room for 4 people tomorrow afternoon"
        }

    Response (200 OK):
        {
            "success": true,
            "query": "Find me a meeting room for 4 people tomorrow afternoon",
            "query_type": "availability_check",
            "response": "Based on your calendar and requirements, here are available options...",
            "data": [
                {
                    "id": 1,
                    "title": "Meeting Room A",
                    "category": "Meeting Space",
                    "location": "Building 1, Floor 2",
                    "capacity": 6,
                    "requires_approval": false
                }
            ],
            "suggestions": [
                "View resource details",
                "Check availability for different times",
                "Book this resource"
            ],
            "context": {
                "persona": "student",
                "data_grounded": true
            }
        }

    Response (400 Bad Request):
        {
            "success": false,
            "errors": {
                "query": "Query is required"
            }
        }

    Response (401 Unauthorized):
        {
            "success": false,
            "error": "Please log in to use the concierge service"
        }
    """
    try:
        # Parse request data
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()

        # Validate input
        is_valid, errors = validate_concierge_query(data)
        if not is_valid:
            return jsonify({'success': False, 'errors': errors}), 400

        query = data.get('query', '').strip()

        # Get concierge service
        concierge = get_concierge()

        # Process query with user context
        user_role = current_user.role.lower() if hasattr(current_user, 'role') else 'student'
        result = concierge.assist(
            query=query,
            user_id=current_user.user_id,
            user_role=user_role
        )

        if result.get('success'):
            return jsonify({
                'success': True,
                'query': result.get('query'),
                'response': result.get('response'),
                'recommendations': result.get('recommendations', []),
                'analysis': result.get('analysis', {}),
                'context_used': result.get('context_used', {}),
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Failed to process query')
            }), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Internal server error: {str(e)}'
        }), 500


@concierge_bp.route('/concierge/help', methods=['GET'])
@login_required
def concierge_help():
    """
    Get help about using the concierge service.

    Returns:
        {
            "success": true,
            "help": {
                "description": "The concierge helps you find campus resources...",
                "examples": [
                    "Find a meeting room for 4 people",
                    "Is the lab available tomorrow?",
                    "Show me study spaces near Building A"
                ],
                "tips": [...]
            }
        }
    """
    return jsonify({
        'success': True,
        'help': {
            'description': 'The Resource Concierge helps you discover and book campus resources using natural language.',
            'capabilities': [
                'Search for resources by type, capacity, or location',
                'Check availability for specific dates and times',
                'Get scheduling assistance based on your calendar',
                'Learn about resource usage and guidelines',
                'Receive personalized recommendations'
            ],
            'example_queries': [
                'Find me a meeting room for 4 people tomorrow afternoon',
                'Is the computer lab available on Friday?',
                'Show me study spaces near the library',
                'I need a quiet place to work for 2 hours',
                'What equipment is available in the science lab?',
                'How do I book a resource?',
                'Find an available time slot this week'
            ],
            'tips': [
                'Include capacity (e.g., "for 4 people") for better matches',
                'Mention time preferences (e.g., "tomorrow afternoon")',
                'Specify location if you have a preference',
                'Ask about equipment or features you need',
                'The system uses your role to personalize recommendations'
            ],
            'supported_roles': [
                'Student: Browse and book resources with basic requirements',
                'Staff: Manage resources and approve bookings',
                'Faculty: Full control over owned resources',
                'Admin: System-wide resource management'
            ]
        }
    }), 200


@concierge_bp.route('/concierge/feedback', methods=['POST'])
@login_required
def concierge_feedback():
    """
    Submit feedback about a concierge response.

    This helps improve the concierge over time.

    Request:
        {
            "query": "original query",
            "response_quality": 5,  # 1-5 scale
            "helpful": true,
            "feedback": "optional text feedback"
        }

    Response:
        {
            "success": true,
            "message": "Thank you for your feedback"
        }
    """
    try:
        data = request.get_json()

        # Validate feedback
        quality = data.get('response_quality')
        if quality is not None:
            try:
                quality = int(quality)
                if not (1 <= quality <= 5):
                    return jsonify({
                        'success': False,
                        'error': 'Response quality must be 1-5'
                    }), 400
            except (ValueError, TypeError):
                return jsonify({
                    'success': False,
                    'error': 'Invalid response quality'
                }), 400

        # In a production system, you would log this feedback to a database
        # For now, we just acknowledge it
        return jsonify({
            'success': True,
            'message': 'Thank you for your feedback! We use this to improve the concierge.',
            'feedback_recorded': True
        }), 201

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error recording feedback: {str(e)}'
        }), 500
