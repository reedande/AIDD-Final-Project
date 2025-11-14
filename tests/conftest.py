"""
Shared pytest fixtures for all tests.

Provides:
- app: Flask app with testing config
- client: Flask test client
- db_session: Database session
- user_factory: Factory function for creating users
- resource_factory: Factory function for creating resources
"""

import pytest
from app import create_app, db
from src.models.user import User
from src.models.resource import Resource
from src.data_access.user_dal import UserDAL
from src.data_access.resource_dal import ResourceDAL


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def db_session(app):
    """Provide database session for tests."""
    with app.app_context():
        yield db


@pytest.fixture
def user_factory(app):
    """Factory function for creating users."""
    def _create_user(
        name='Test User',
        email=None,
        password='TestPassword123',
        role='student',
        department='CS'
    ):
        if email is None:
            import time
            email = f'test{int(time.time() * 1000000) % 1000000}@example.com'
        
        user = UserDAL.create_user(
            name=name,
            email=email,
            password=password,
            role=role,
            department=department
        )
        db.session.commit()
        return user
    
    return _create_user


@pytest.fixture
def resource_factory(app):
    """Factory function for creating resources."""
    def _create_resource(
        owner_id,
        title='Test Resource',
        category='room',
        location='Building A, Room 101',
        description='Test description',
        capacity=None,
        requires_approval=False,
        status='published'
    ):
        resource = ResourceDAL.create_resource(
            owner_id=owner_id,
            title=title,
            category=category,
            location=location,
            description=description,
            capacity=capacity,
            requires_approval=requires_approval,
            status=status
        )
        db.session.commit()
        return resource
    
    return _create_resource


@pytest.fixture
def user1(user_factory):
    """Create first test user."""
    return user_factory(name='User One', email='user1@example.com')


@pytest.fixture
def user2(user_factory):
    """Create second test user."""
    return user_factory(name='User Two', email='user2@example.com')


@pytest.fixture
def user3(user_factory):
    """Create third test user."""
    return user_factory(name='User Three', email='user3@example.com')


@pytest.fixture
def resource1(app, user1, resource_factory):
    """Create first test resource."""
    return resource_factory(
        owner_id=user1.user_id,
        title='Meeting Room A',
        category='room',
        requires_approval=False
    )


@pytest.fixture
def booking1(app, user1, user2, resource1):
    """Create first test booking."""
    from src.data_access.booking_dal import BookingDAL
    from datetime import datetime, timedelta
    
    start_time = datetime.utcnow() + timedelta(days=1)
    end_time = start_time + timedelta(hours=2)
    
    booking = BookingDAL.create_booking(
        resource_id=resource1.resource_id,
        requester_id=user2.user_id,
        start_datetime=start_time,
        end_datetime=end_time
    )
    db.session.commit()
    return booking


@pytest.fixture
def published_resource(app, user1, resource_factory):
    """Create a published test resource."""
    return resource_factory(
        owner_id=user1.user_id,
        title='Study Room B',
        category='study_space',
        capacity=4,
        requires_approval=False,
        status='published'
    )


@pytest.fixture
def admin_user(user_factory):
    """Create an admin test user."""
    return user_factory(
        name='Admin User',
        email='admin@example.com',
        password='AdminPassword123',
        role='admin'
    )

