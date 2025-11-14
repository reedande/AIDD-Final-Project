"""
Minimal Data Access Layer CRUD Tests

Tests essential CRUD operations independently from Flask routes:
- User DAL CRUD operations
- Resource DAL CRUD operations  
- Booking DAL CRUD operations

Focused on core functionality verification only.
"""

import pytest
from datetime import datetime, timedelta
from src.data_access.user_dal import UserDAL
from src.data_access.resource_dal import ResourceDAL
from src.data_access.booking_dal import BookingDAL
from app import db


class TestUserDALCRUD:
    """Essential User DAL CRUD tests."""
    
    def test_create_and_get_user(self, app):
        """Test user creation and retrieval."""
        with app.app_context():
            user = UserDAL.create_user(
                email='test@example.com',
                password='password123',
                name='Test User',
                department='Engineering'
            )
            assert user is not None
            assert user.email == 'test@example.com'
            assert user.name == 'Test User'
            
            # Test retrieval
            retrieved = UserDAL.get_user_by_id(user.user_id)
            assert retrieved is not None
            assert retrieved.user_id == user.user_id
            
            # Cleanup
            UserDAL.delete_user(user.user_id)
    
    def test_update_user(self, app):
        """Test user update."""
        with app.app_context():
            user = UserDAL.create_user(
                email='test@example.com',
                password='password123',
                name='Test User',
                department='Engineering'
            )
            
            updated = UserDAL.update_user(user.user_id, bio='Updated bio')
            assert updated.bio == 'Updated bio'
            
            # Cleanup
            UserDAL.delete_user(user.user_id)
    
    def test_authenticate_user(self, app):
        """Test user authentication."""
        with app.app_context():
            user = UserDAL.create_user(
                email='test@example.com',
                password='password123',
                name='Test User',
                department='Engineering'
            )
            
            # Test successful auth
            auth_user = UserDAL.authenticate_user('test@example.com', 'password123')
            assert auth_user is not None
            assert auth_user.user_id == user.user_id
            
            # Test failed auth
            failed_auth = UserDAL.authenticate_user('test@example.com', 'wrongpass')
            assert failed_auth is None
            
            # Cleanup
            UserDAL.delete_user(user.user_id)


class TestResourceDALCRUD:
    """Essential Resource DAL CRUD tests."""
    
    def test_create_and_get_resource(self, app):
        """Test resource creation and retrieval."""
        with app.app_context():
            # Create owner user first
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
                location='Building 1',
                description='Test description'
            )
            
            assert resource is not None
            assert resource.title == 'Test Room'
            assert resource.owner_id == owner.user_id
            
            # Test retrieval
            retrieved = ResourceDAL.get_resource_by_id(resource.resource_id)
            assert retrieved is not None
            assert retrieved.resource_id == resource.resource_id
            
            # Cleanup
            ResourceDAL.delete_resource(resource.resource_id)
            UserDAL.delete_user(owner.user_id)
    
    def test_publish_resource(self, app):
        """Test resource publishing."""
        with app.app_context():
            # Create owner user first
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
            
            published = ResourceDAL.publish_resource(resource.resource_id)
            assert published.status == 'published'
            
            # Cleanup
            ResourceDAL.delete_resource(resource.resource_id)
            UserDAL.delete_user(owner.user_id)


class TestBookingDALCRUD:
    """Essential Booking DAL CRUD tests."""
    
    def test_create_and_get_booking(self, app):
        """Test booking creation and retrieval."""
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
            # Must publish resource before booking
            ResourceDAL.publish_resource(resource.resource_id)
            
            booking = BookingDAL.create_booking(
                resource_id=resource.resource_id,
                requester_id=requester.user_id,
                start_datetime=datetime(2025, 11, 15, 10, 0),
                end_datetime=datetime(2025, 11, 15, 11, 0)
            )
            
            assert booking is not None
            assert booking.resource_id == resource.resource_id
            assert booking.requester_id == requester.user_id
            
            # Test retrieval
            retrieved = BookingDAL.get_booking(booking.booking_id)
            assert retrieved is not None
            assert retrieved.booking_id == booking.booking_id
            
            # Cleanup in reverse order
            ResourceDAL.delete_resource(resource.resource_id)
            UserDAL.delete_user(owner.user_id)
            UserDAL.delete_user(requester.user_id)