"""
iCal Export Utility
Generates iCalendar (.ics) files for bookings
"""
from datetime import datetime
import uuid


def generate_ical_content(bookings, user_name=None):
    """
    Generate iCalendar content for a list of bookings
    
    Args:
        bookings: List of booking objects with start_datetime, end_datetime, resource, etc.
        user_name: Optional user name for calendar title
    
    Returns:
        String containing iCalendar formatted content
    """
    lines = []
    
    # iCal header
    lines.append("BEGIN:VCALENDAR")
    lines.append("VERSION:2.0")
    lines.append("PRODID:-//Campus Resource Hub//Booking Calendar//EN")
    lines.append("CALSCALE:GREGORIAN")
    lines.append("METHOD:PUBLISH")
    
    # Calendar name
    calendar_name = f"{user_name}'s Bookings" if user_name else "Campus Resource Bookings"
    lines.append(f"X-WR-CALNAME:{calendar_name}")
    lines.append("X-WR-TIMEZONE:UTC")
    
    # Add each booking as an event
    for booking in bookings:
        lines.extend(create_ical_event(booking))
    
    # iCal footer
    lines.append("END:VCALENDAR")
    
    return "\r\n".join(lines) + "\r\n"


def create_ical_event(booking):
    """
    Create iCalendar event lines for a single booking
    
    Args:
        booking: Booking object with required attributes
    
    Returns:
        List of iCalendar event lines
    """
    lines = []
    
    # Event header
    lines.append("BEGIN:VEVENT")
    
    # Generate unique event ID
    event_uid = f"booking-{booking.booking_id}@campusresourcehub.local"
    lines.append(f"UID:{event_uid}")
    
    # Format datetime for iCal (UTC format: YYYYMMDDTHHMMSSZ)
    start_dt = format_ical_datetime(booking.start_datetime)
    end_dt = format_ical_datetime(booking.end_datetime)
    
    lines.append(f"DTSTART:{start_dt}")
    lines.append(f"DTEND:{end_dt}")
    
    # Event details
    summary = f"{booking.resource.title}"
    lines.append(f"SUMMARY:{escape_ical_text(summary)}")
    
    # Location
    if hasattr(booking.resource, 'location') and booking.resource.location:
        lines.append(f"LOCATION:{escape_ical_text(booking.resource.location)}")
    
    # Description
    description_parts = []
    description_parts.append(f"Resource: {booking.resource.title}")
    
    if booking.notes:
        description_parts.append(f"Notes: {booking.notes}")
    
    if booking.requester_notes:
        description_parts.append(f"Requester Notes: {booking.requester_notes}")
    
    # Add booking status
    status_text = booking.status.replace('_', ' ').title()
    description_parts.append(f"Status: {status_text}")
    
    # Add resource details
    if hasattr(booking.resource, 'description') and booking.resource.description:
        description_parts.append(f"Description: {booking.resource.description}")
    
    if hasattr(booking.resource, 'capacity') and booking.resource.capacity:
        description_parts.append(f"Capacity: {booking.resource.capacity}")
    
    description = "\\n".join(description_parts)
    lines.append(f"DESCRIPTION:{escape_ical_text(description)}")
    
    # Creation and modification timestamps
    now = format_ical_datetime(datetime.utcnow())
    lines.append(f"DTSTAMP:{now}")
    
    if booking.created_at:
        created = format_ical_datetime(booking.created_at)
        lines.append(f"CREATED:{created}")
    
    # Event status based on booking status
    if booking.status == 'approved':
        lines.append("STATUS:CONFIRMED")
    elif booking.status == 'pending':
        lines.append("STATUS:TENTATIVE")
    elif booking.status == 'rejected':
        lines.append("STATUS:CANCELLED")
    
    # Priority based on resource requirements
    if hasattr(booking.resource, 'requires_approval') and booking.resource.requires_approval:
        lines.append("PRIORITY:5")  # Medium priority for approval-required resources
    else:
        lines.append("PRIORITY:9")  # Low priority for auto-approved resources
    
    # Event footer
    lines.append("END:VEVENT")
    
    return lines


def format_ical_datetime(dt):
    """
    Format datetime object for iCalendar format (YYYYMMDDTHHMMSSZ)
    
    Args:
        dt: datetime object
    
    Returns:
        String in iCalendar datetime format
    """
    if isinstance(dt, str):
        # Parse string datetime
        try:
            dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        except:
            # Fallback parsing
            dt = datetime.strptime(dt, '%Y-%m-%d %H:%M:%S')
    
    # Convert to UTC if timezone-aware, otherwise assume UTC
    if dt.tzinfo is not None:
        dt = dt.utctimetuple()
        return f"{dt.tm_year:04d}{dt.tm_mon:02d}{dt.tm_mday:02d}T{dt.tm_hour:02d}{dt.tm_min:02d}{dt.tm_sec:02d}Z"
    else:
        # Assume local time, format as UTC
        return f"{dt.year:04d}{dt.month:02d}{dt.day:02d}T{dt.hour:02d}{dt.minute:02d}{dt.second:02d}Z"


def escape_ical_text(text):
    """
    Escape special characters in iCalendar text fields
    
    Args:
        text: String to escape
    
    Returns:
        Escaped string safe for iCalendar format
    """
    if not text:
        return ""
    
    # Replace special characters according to iCalendar spec
    text = str(text)
    text = text.replace("\\", "\\\\")  # Backslash
    text = text.replace(";", "\\;")    # Semicolon
    text = text.replace(",", "\\,")    # Comma
    text = text.replace("\n", "\\n")   # Newline
    text = text.replace("\r", "")      # Remove carriage return
    
    return text


def get_safe_filename(user_name=None, resource_name=None):
    """
    Generate a safe filename for the iCal file
    
    Args:
        user_name: Optional user name
        resource_name: Optional resource name for single resource exports
    
    Returns:
        Safe filename string
    """
    import re
    
    if resource_name:
        # Single resource export
        base_name = f"{resource_name}_bookings"
    elif user_name:
        # User's bookings
        base_name = f"{user_name}_bookings"
    else:
        # Generic export
        base_name = "campus_bookings"
    
    # Remove unsafe characters
    safe_name = re.sub(r'[^\w\-_\.]', '_', base_name)
    
    # Add timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    return f"{safe_name}_{timestamp}.ics"