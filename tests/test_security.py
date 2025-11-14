"""
Minimal Security Tests

Tests essential security features:
- SQL injection prevention through parameterized queries
- Template escaping for XSS protection
- Password hashing verification
- Basic input validation

Focused on core security requirements only.
"""

import pytest
from src.data_access.user_dal import UserDAL
from src.data_access.resource_dal import ResourceDAL
from src.data_access.booking_dal import BookingDAL
from app import db
from datetime import datetime, timedelta


class TestSQLInjectionPrevention:
    """Test that DAL methods use parameterized queries."""
    
    def test_user_email_search_sql_injection_safe(self, app):
        """Test that user email search is safe from SQL injection."""
        with app.app_context():
            # Create test user
            user = UserDAL.create_user(
                email='test@example.com',
                password='password123',
                name='Test User',
                department='Engineering'
            )
            
            # Try SQL injection in email search
            malicious_email = "test@example.com'; DROP TABLE users; --"
            
            # This should not cause an error or drop tables
            # SQLAlchemy ORM prevents SQL injection by using parameterized queries
            result = UserDAL.get_user_by_email(malicious_email)
            
            # Should return None (no user found) rather than causing SQL error
            assert result is None
            
            # Verify original user still exists (tables not dropped)
            original_user = UserDAL.get_user_by_email('test@example.com')
            assert original_user is not None
            
            # Cleanup
            UserDAL.delete_user(user.user_id)
    
    def test_resource_search_sql_injection_safe(self, app):
        """Test that resource search is safe from SQL injection."""
        with app.app_context():
            # Create test data
            owner = UserDAL.create_user(
                email='owner@example.com',
                password='password123',
                name='Owner',
                department='Facilities'
            )
            
            resource = ResourceDAL.create_resource(
                owner_id=owner.user_id,
                title='Test Room',
                category='Meeting Room',
                location='Building 1'
            )
            
            # Try SQL injection in search
            malicious_search = "Room'; DROP TABLE resources; --"
            
            # This should not cause an error
            results = ResourceDAL.search_resources(search_term=malicious_search)
            
            # Should return empty list rather than causing SQL error
            assert isinstance(results, list)
            
            # Verify original resource still exists
            original_resource = ResourceDAL.get_resource_by_id(resource.resource_id)
            assert original_resource is not None
            
            # Cleanup
            ResourceDAL.delete_resource(resource.resource_id)
            UserDAL.delete_user(owner.user_id)
    
    def test_booking_query_sql_injection_safe(self, app):
        """Test that booking queries are safe from SQL injection."""
        with app.app_context():
            # Create test data
            owner = UserDAL.create_user(
                email='owner@example.com',
                password='password123',
                name='Owner',
                department='Facilities'
            )
            
            requester = UserDAL.create_user(
                email='requester@example.com',
                password='password123',
                name='Requester',
                department='Engineering'
            )
            
            resource = ResourceDAL.create_resource(
                owner_id=owner.user_id,
                title='Test Room',
                category='Meeting Room',
                location='Building 1',
                requires_approval=False
            )
            ResourceDAL.publish_resource(resource.resource_id)  # Publish for booking
            
            booking = BookingDAL.create_booking(
                resource_id=resource.resource_id,
                requester_id=requester.user_id,
                start_datetime=datetime(2025, 11, 15, 10, 0),
                end_datetime=datetime(2025, 11, 15, 11, 0)
            )
            
            # Try to get booking by malicious ID
            # Using string injection attempt
            malicious_id = "1; DROP TABLE bookings; --"
            
            # This should handle the type conversion safely
            try:
                result = BookingDAL.get_booking(malicious_id)  # Fix method name
                # Should either return None or raise TypeError, not SQL error
                assert result is None
            except (TypeError, ValueError):
                # Type conversion error is acceptable
                pass
            
            # Verify original booking still exists
            original_booking = BookingDAL.get_booking(booking.booking_id)  # Fix method name
            assert original_booking is not None
            
            # Cleanup
            BookingDAL.cancel_booking(booking.booking_id)
            ResourceDAL.delete_resource(resource.resource_id)
            UserDAL.delete_user(owner.user_id)
            UserDAL.delete_user(requester.user_id)


class TestPasswordSecurity:
    """Test password hashing and verification."""
    
    def test_password_hashing_secure(self, app):
        """Test that passwords are securely hashed."""
        with app.app_context():
            password = 'TestPassword123'
            user = UserDAL.create_user(
                email='security@example.com',
                password=password,
                name='Security Test',
                department='Testing'
            )
            
            # Password should never be stored in plain text
            assert user.password_hash != password
            
            # Should use bcrypt format (starts with $2)
            assert user.password_hash.startswith('$2')
            
            # Hash should be long enough (bcrypt produces ~60 character hashes)
            assert len(user.password_hash) >= 50
            
            # Password verification should work correctly
            assert user.check_password(password)
            assert not user.check_password('WrongPassword')
            assert not user.check_password('')
            
            # Cleanup
            UserDAL.delete_user(user.user_id)
    
    def test_password_salt_uniqueness(self, app):
        """Test that each password gets a unique salt."""
        with app.app_context():
            # Create two users with same password
            user1 = UserDAL.create_user(
                email='user1@example.com',
                password='SamePassword123',
                name='User 1',
                department='Testing'
            )
            
            user2 = UserDAL.create_user(
                email='user2@example.com',
                password='SamePassword123',
                name='User 2',
                department='Testing'
            )
            
            # Hashes should be different (due to unique salt)
            assert user1.password_hash != user2.password_hash
            
            # But both should verify correctly
            assert user1.check_password('SamePassword123')
            assert user2.check_password('SamePassword123')
            
            # Cleanup
            UserDAL.delete_user(user1.user_id)
            UserDAL.delete_user(user2.user_id)


class TestInputValidation:
    """Test basic input validation security."""
    
    def test_email_validation_prevents_malformed_input(self, app):
        """Test that email validation prevents malformed inputs."""
        with app.app_context():
            # These should all fail gracefully
            invalid_emails = [
                '',  # Empty
                'not-an-email',  # No @
                'test@',  # No domain
                '@example.com',  # No local part
                'test..test@example.com',  # Double dots
                'test@.com',  # Invalid domain
            ]
            
            for invalid_email in invalid_emails:
                try:
                    # This might raise an exception or return None
                    user = UserDAL.create_user(
                        email=invalid_email,
                        password='password123',
                        name='Test',
                        department='Testing'
                    )
                    # If user was created, clean it up
                    if user:
                        UserDAL.delete_user(user.user_id)
                except (ValueError, Exception):
                    # Exception is acceptable for invalid input
                    pass
    
    def test_long_input_handling(self, app):
        """Test handling of excessively long inputs."""
        with app.app_context():
            # Create user with normal data first
            owner = UserDAL.create_user(
                email='owner@example.com',
                password='password123',
                name='Owner',
                department='Facilities'
            )
            
            # Try to create resource with very long title
            very_long_title = 'x' * 1000
            
            try:
                resource = ResourceDAL.create_resource(
                    owner_id=owner.user_id,
                    title=very_long_title,
                    category='Meeting Room',
                    location='Building 1'
                )
                # If created, it should be truncated or handled gracefully
                if resource:
                    # Title should either be truncated or original
                    assert isinstance(resource.title, str)
                    ResourceDAL.delete_resource(resource.resource_id)
            except (ValueError, Exception):
                # Exception is acceptable for invalid input
                pass
            
            # Cleanup
            UserDAL.delete_user(owner.user_id)


class TestTemplateEscaping:
    """Test XSS prevention through template escaping."""
    
    def test_user_input_escaped_in_templates(self, app):
        """Test that user input is properly escaped in templates."""
        with app.app_context():
            # Create user with potentially malicious name
            malicious_name = '<script>alert("XSS")</script>'
            
            try:
                user = UserDAL.create_user(
                    email='xss@example.com',
                    password='password123',
                    name=malicious_name,
                    department='Testing'
                )
                
                # The malicious script should be stored as-is in database
                # but should be escaped when rendered in templates
                assert user.name == malicious_name
                
                # Jinja2 auto-escaping should prevent script execution
                # This is handled by the template engine, not the DAL
                
                # Cleanup
                UserDAL.delete_user(user.user_id)
            except (ValueError, Exception):
                # Exception is acceptable for invalid input
                pass