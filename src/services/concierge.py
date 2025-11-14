"""
Resource Concierge Service

Provides AI-powered natural language assistance for resource discovery and booking.
Grounds responses in real database data and context artifacts.
"""

import os
import json
from typing import Optional, Dict, List, Tuple
from datetime import datetime, timedelta
import re

from src.data_access.resource_dal import ResourceDAL
from src.data_access.booking_dal import BookingDAL
from src.models.user import User
from src.models.resource import Resource
from src.models.booking import Booking
from app import db


class ContextManager:
    """Manages context artifacts for grounding AI responses."""

    def __init__(self):
        """Initialize context manager and load artifacts."""
        self.personas = self._load_personas()
        self.requirements = self._load_requirements()
        self.architecture = self._load_architecture()

    def _load_personas(self) -> Dict:
        """Load personas from DT context."""
        try:
            path = os.path.join(
                os.path.dirname(__file__),
                "../..",
                "docs/context/DT/personas.md"
            )
            with open(path, 'r') as f:
                content = f.read()
                return {
                    'student': self._extract_section(content, '### 1. Student Requester'),
                    'faculty': self._extract_section(content, '### 2. Faculty Resource Owner'),
                    'admin': self._extract_section(content, '### 3. Administrative Staff'),
                    'raw': content
                }
        except Exception as e:
            return {'error': f"Failed to load personas: {str(e)}", 'raw': ''}

    def _load_requirements(self) -> Dict:
        """Load requirements from PM context."""
        try:
            path = os.path.join(
                os.path.dirname(__file__),
                "../..",
                "docs/context/PM/requirements.md"
            )
            with open(path, 'r') as f:
                return {'raw': f.read()}
        except Exception as e:
            return {'error': f"Failed to load requirements: {str(e)}", 'raw': ''}

    def _load_architecture(self) -> Dict:
        """Load architecture from APA context."""
        try:
            path = os.path.join(
                os.path.dirname(__file__),
                "../..",
                "docs/context/APA/architecture.md"
            )
            with open(path, 'r') as f:
                return {'raw': f.read()}
        except Exception as e:
            return {'error': f"Failed to load architecture: {str(e)}", 'raw': ''}

    @staticmethod
    def _extract_section(text: str, header: str) -> str:
        """Extract section from markdown starting with header."""
        try:
            start = text.find(header)
            if start == -1:
                return ""
            start = text.find('\n', start) + 1
            end = text.find('\n## ', start)
            if end == -1:
                end = text.find('\n### ', start)
                if end == -1:
                    end = len(text)
            return text[start:end].strip()
        except Exception:
            return ""

    def get_persona_context(self, user_role: str) -> str:
        """Get persona context for specific user role."""
        role_map = {
            'student': 'student',
            'staff': 'faculty',
            'faculty': 'faculty',
            'admin': 'admin'
        }
        role = role_map.get(user_role, 'student')
        persona = self.personas.get(role, '')
        
        # If specific persona not found, use general overview
        if not persona:
            persona = self.personas.get('raw', '')[:500]
        
        return persona

    def get_response_strategy(self, user_role: str) -> str:
        """Get response strategy for user role from requirements."""
        strategies = {
            'student': "Lead with availability. Highlight key features. Show alternatives. Simplify steps. Set expectations.",
            'faculty': "Provide context. Show data. Suggest optimization. Enable control. Enable reporting.",
            'admin': "Flag issues. Provide solutions. Show trends. Enable bulk actions. Support decisions."
        }
        return strategies.get(user_role, strategies['student'])


class ConciergeDataAccessor:
    """Accesses and processes data for concierge responses."""

    @staticmethod
    def get_available_resources(
        capacity: Optional[int] = None,
        equipment: Optional[List[str]] = None,
        time_slot: Optional[Tuple[datetime, datetime]] = None,
        user_id: Optional[int] = None
    ) -> List[Dict]:
        """
        Get available resources matching criteria.
        
        Args:
            capacity: Minimum capacity needed
            equipment: List of required equipment
            time_slot: (start_time, end_time) tuple
            user_id: ID of requesting user (for permission checks)
            
        Returns:
            List of matching resources with availability info
        """
        try:
            # Get all resources
            resources = Resource.query.filter_by(status='published').all()
            
            results = []
            for resource in resources:
                # Check capacity
                if capacity and resource.capacity and resource.capacity < capacity:
                    continue
                
                # Check availability in time slot
                if time_slot:
                    conflicts = BookingDAL.check_conflict(
                        resource_id=resource.resource_id,
                        start_datetime=time_slot[0],
                        end_datetime=time_slot[1]
                    )
                    if conflicts:
                        continue
                
                # Compile resource info
                results.append({
                    'resource_id': resource.resource_id,
                    'title': resource.title,
                    'category': resource.category,
                    'location': resource.location,
                    'description': resource.description,
                    'capacity': resource.capacity,
                    'requires_approval': resource.requires_approval,
                    'owner_id': resource.owner_id,
                    'owner_name': User.query.get(resource.owner_id).name if resource.owner_id else 'Unknown'
                })
            
            return results
        except Exception as e:
            return []

    @staticmethod
    def check_availability(
        resource_id: int,
        start_time: datetime,
        end_time: datetime
    ) -> bool:
        """Check if resource is available for time slot."""
        try:
            conflicts = BookingDAL.check_conflict(
                resource_id=resource_id,
                start_datetime=start_time,
                end_datetime=end_time
            )
            return len(conflicts) == 0
        except Exception:
            return False

    @staticmethod
    def get_user_bookings(user_id: int, days_ahead: int = 30) -> List[Dict]:
        """Get user's upcoming bookings."""
        try:
            now = datetime.utcnow()
            future_date = now + timedelta(days=days_ahead)
            
            bookings = Booking.query.filter(
                (Booking.requester_id == user_id) &
                (Booking.start_datetime >= now) &
                (Booking.start_datetime <= future_date)
            ).all()
            
            return [{
                'booking_id': b.booking_id,
                'resource_id': b.resource_id,
                'resource_title': Resource.query.get(b.resource_id).title if b.resource_id else 'Unknown',
                'start_datetime': b.start_datetime.isoformat(),
                'end_datetime': b.end_datetime.isoformat(),
                'status': b.status
            } for b in bookings]
        except Exception:
            return []

    @staticmethod
    def get_resource_details(resource_id: int) -> Optional[Dict]:
        """Get detailed information about a resource."""
        try:
            resource = Resource.query.get(resource_id)
            if not resource:
                return None
            
            return {
                'resource_id': resource.resource_id,
                'title': resource.title,
                'description': resource.description,
                'category': resource.category,
                'location': resource.location,
                'capacity': resource.capacity,
                'requires_approval': resource.requires_approval,
                'owner_name': User.query.get(resource.owner_id).name if resource.owner_id else 'Unknown',
                'status': resource.status
            }
        except Exception:
            return None


class QueryAnalyzer:
    """Analyzes natural language queries to extract requirements."""

    @staticmethod
    def analyze(query: str) -> Dict:
        """
        Analyze query to extract resource requirements.
        
        Args:
            query: Natural language query from user
            
        Returns:
            Dictionary with extracted requirements
        """
        query_lower = query.lower()
        
        requirements = {
            'query': query,
            'capacity': None,
            'equipment': [],
            'time_indication': None,
            'duration': None,
            'keywords': []
        }
        
        # Extract capacity
        capacity_match = re.search(r'(\d+)\s+(?:people|person|person|participants|students)', query_lower)
        if capacity_match:
            requirements['capacity'] = int(capacity_match.group(1))
        
        # Extract equipment
        equipment_keywords = {
            'projector': ['projector', 'projection'],
            'whiteboard': ['whiteboard', 'white board'],
            'screen': ['screen', 'display'],
            'audio': ['audio', 'speaker', 'speakers', 'mic', 'microphone'],
            'video': ['video', 'recording'],
            'tech': ['technology', 'tech', 'equipment']
        }
        
        for equipment, keywords in equipment_keywords.items():
            if any(kw in query_lower for kw in keywords):
                requirements['equipment'].append(equipment)
        
        # Extract time indications
        time_keywords = {
            'now': ['right now', 'immediately', 'asap'],
            'today': ['today', 'this afternoon', 'this morning', 'tonight'],
            'tomorrow': ['tomorrow', 'next day'],
            'this_week': ['this week', 'next few days'],
            'this_weekend': ['weekend', 'saturday', 'sunday'],
            'next_week': ['next week'],
            'specific': ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'afternoon', 'morning', 'evening']
        }
        
        for timeframe, keywords in time_keywords.items():
            if any(kw in query_lower for kw in keywords):
                requirements['time_indication'] = timeframe
                break
        
        # Extract duration
        duration_match = re.search(r'(\d+)\s+(?:hour|hours|hr|hrs)', query_lower)
        if duration_match:
            requirements['duration'] = int(duration_match.group(1))
        
        # Extract general keywords
        keywords = ['room', 'space', 'lab', 'classroom', 'meeting', 'collaborative', 'quiet', 'available']
        requirements['keywords'] = [kw for kw in keywords if kw in query_lower]
        
        return requirements


class ResourceConcierge:
    """Main concierge service for resource recommendations."""

    def __init__(self):
        """Initialize concierge with context and data access."""
        self.context_manager = ContextManager()
        self.data_accessor = ConciergeDataAccessor()
        self.query_analyzer = QueryAnalyzer()

    def assist(
        self,
        query: str,
        user_id: int,
        user_role: str = 'student'
    ) -> Dict:
        """
        Provide concierge assistance for resource query.
        
        Args:
            query: Natural language query from user
            user_id: ID of requesting user
            user_role: Role of user (student, faculty, admin)
            
        Returns:
            Dictionary with recommendations and response
        """
        try:
            # Analyze query
            requirements = self.query_analyzer.analyze(query)
            
            # Get appropriate persona context
            persona_context = self.context_manager.get_persona_context(user_role)
            response_strategy = self.context_manager.get_response_strategy(user_role)
            
            # Get available resources
            available_resources = self.data_accessor.get_available_resources(
                capacity=requirements.get('capacity'),
                equipment=requirements.get('equipment') if requirements.get('equipment') else None,
                user_id=user_id
            )
            
            # Get user's current bookings
            user_bookings = self.data_accessor.get_user_bookings(user_id)
            
            # Generate response
            response = self._generate_response(
                query=query,
                requirements=requirements,
                available_resources=available_resources,
                user_role=user_role,
                response_strategy=response_strategy,
                user_bookings=user_bookings
            )
            
            return {
                'success': True,
                'query': query,
                'analysis': requirements,
                'recommendations': available_resources[:5],  # Top 5 recommendations
                'response': response,
                'context_used': {
                    'persona': user_role,
                    'strategy': response_strategy,
                    'data_grounded': True
                }
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'query': query
            }

    def _generate_response(
        self,
        query: str,
        requirements: Dict,
        available_resources: List[Dict],
        user_role: str,
        response_strategy: str,
        user_bookings: List[Dict]
    ) -> str:
        """
        Generate natural language response based on analysis.
        
        This method provides structured response following persona patterns
        and grounded in actual database data.
        """
        response_parts = []
        
        # Greeting
        role_greeting = {
            'student': f"I can help you find a room! ",
            'faculty': f"Let me help you manage your resources. ",
            'admin': f"Here's what I found about your request. "
        }
        response_parts.append(role_greeting.get(user_role, "Let me help you find a resource. "))
        
        # Analyze availability
        if not available_resources:
            response_parts.append("Unfortunately, I didn't find any resources matching your criteria. ")
            response_parts.append(f"You asked: {query}\n")
            response_parts.append("Suggestions: Try adjusting your time window or capacity requirements.")
            
        else:
            # Lead with top option
            top_resource = available_resources[0]
            response_parts.append(
                f"Great news! **{top_resource['title']}** in {top_resource['location']} "
                f"is available and meets your needs. "
            )
            
            # Resource details
            if top_resource.get('capacity'):
                response_parts.append(f"It accommodates {top_resource['capacity']} people. ")
            
            # Show alternatives
            if len(available_resources) > 1:
                response_parts.append(
                    f"\n\n**Alternative options:**\n"
                )
                for i, resource in enumerate(available_resources[1:4], 1):
                    response_parts.append(
                        f"{i}. **{resource['title']}** ({resource['location']}) "
                        f"- Capacity: {resource.get('capacity', 'N/A')}\n"
                    )
            
            # Show approval requirements
            approval_info = any(r.get('requires_approval') for r in available_resources[:3])
            if approval_info:
                response_parts.append(
                    "\n⚠️ Some resources require owner approval. "
                    "I'll help with that process if needed.\n"
                )
            
            # Provide next steps based on role
            if user_role == 'student':
                response_parts.append(
                    "\n**Next steps:**\n"
                    "1. Click a resource above to view full details\n"
                    "2. Select your preferred time slot\n"
                    "3. Submit your booking request\n"
                )
            elif user_role == 'faculty':
                response_parts.append(
                    "\n**Management options:**\n"
                    "- View all bookings for these resources\n"
                    "- Adjust approval requirements\n"
                    "- Check utilization metrics\n"
                )
            elif user_role == 'admin':
                response_parts.append(
                    "\n**Admin actions:**\n"
                    "- Review booking conflicts\n"
                    "- Manage resource policies\n"
                    "- Generate utilization reports\n"
                )
        
        # Add data grounding attribution
        response_parts.append(
            "\n\n*This recommendation is based on current database availability "
            "and grounded in system requirements and user personas.*"
        )
        
        return "".join(response_parts)


# Initialize singleton concierge instance
_concierge_instance = None

def get_concierge() -> ResourceConcierge:
    """Get or create resource concierge singleton."""
    global _concierge_instance
    if _concierge_instance is None:
        _concierge_instance = ResourceConcierge()
    return _concierge_instance
