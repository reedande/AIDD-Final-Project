"""
Minimal Authentication Flow Integration Tests

Tests the complete authentication flow: register → login → access protected route
This validates the full user authentication pipeline end-to-end.
"""

import pytest
from src.data_access.user_dal import UserDAL
from app import db


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


class TestAuthenticationFlow:
    """Integration tests for complete auth flow."""
    
    def test_complete_auth_flow_register_login_access(self, app, client):
        """Test complete flow: register → login → access protected route."""
        with app.app_context():
            # Step 1: Register new user
            register_response = client.post('/auth/register', data={
                'name': 'Integration Test User',
                'email': 'integration@example.com',
                'password': 'SecurePass123',
                'confirm_password': 'SecurePass123',
                'department': 'Testing'
            }, follow_redirects=True)
            
            # Should succeed (redirect to login or dashboard)
            assert register_response.status_code == 200
            
            # Verify user was created in database
            user = UserDAL.get_user_by_email('integration@example.com')
            assert user is not None
            assert user.name == 'Integration Test User'
            
            # Step 2: Login with registered credentials
            login_response = client.post('/auth/login', data={
                'email': 'integration@example.com',
                'password': 'SecurePass123'
            }, follow_redirects=True)
            
            # Should succeed
            assert login_response.status_code == 200
            
            # Step 3: Access protected route (requires authentication)
            protected_response = client.get('/resources/create')
            
            # Should be accessible (200) or redirect to actual page
            # If not logged in, would redirect to login (302)
            assert protected_response.status_code in [200, 302]
            
            # If it's a redirect, it should NOT be to login page
            if protected_response.status_code == 302:
                # Should not redirect to login if properly authenticated
                assert '/auth/login' not in protected_response.location
            
            # Cleanup
            UserDAL.delete_user(user.user_id)
    
    def test_unauthenticated_access_redirects(self, app, client):
        """Test that unauthenticated users are redirected from protected routes."""
        # Try to access protected route without login
        response = client.get('/resources/create', follow_redirects=False)
        
        # Should redirect to login
        assert response.status_code == 302
        assert '/auth/login' in response.location
    
    def test_login_with_invalid_credentials(self, app, client):
        """Test login with invalid credentials fails."""
        response = client.post('/auth/login', data={
            'email': 'nonexistent@example.com',
            'password': 'wrongpassword'
        })
        
        # Should show error (stay on login page)
        assert response.status_code == 200
        assert b'Invalid' in response.data or b'invalid' in response.data
    
    def test_logout_clears_session(self, app, client):
        """Test that logout clears session and prevents access."""
        with app.app_context():
            # Create and login user
            user = UserDAL.create_user(
                email='logout@example.com',
                password='password123',
                name='Logout Test',
                department='Testing'
            )
            
            client.post('/auth/login', data={
                'email': 'logout@example.com',
                'password': 'password123'
            })
            
            # Verify we can access protected route
            protected_response = client.get('/resources/create')
            assert protected_response.status_code in [200, 302]
            if protected_response.status_code == 302:
                assert '/auth/login' not in protected_response.location
            
            # Logout
            logout_response = client.get('/auth/logout', follow_redirects=True)
            assert logout_response.status_code == 200
            
            # Try to access protected route again - should redirect to login
            after_logout_response = client.get('/resources/create', follow_redirects=False)
            assert after_logout_response.status_code == 302
            assert '/auth/login' in after_logout_response.location
            
            # Cleanup
            UserDAL.delete_user(user.user_id)
    
    def test_password_hashing_security(self, app):
        """Test that passwords are properly hashed."""
        with app.app_context():
            user = UserDAL.create_user(
                email='security@example.com',
                password='TestPassword123',
                name='Security Test',
                department='Testing'
            )
            
            # Password should be hashed (not stored as plain text)
            assert user.password_hash != 'TestPassword123'
            assert user.password_hash.startswith('$2')  # bcrypt hash format
            
            # Password verification should work
            assert user.check_password('TestPassword123')
            assert not user.check_password('WrongPassword')
            
            # Cleanup
            UserDAL.delete_user(user.user_id)
    
    def test_session_persistence(self, app, client):
        """Test that login session persists across requests."""
        with app.app_context():
            # Create user
            user = UserDAL.create_user(
                email='session@example.com',
                password='password123',
                name='Session Test',
                department='Testing'
            )
            
            # Login
            client.post('/auth/login', data={
                'email': 'session@example.com',
                'password': 'password123'
            })
            
            # Make multiple requests to verify session persistence
            for _ in range(3):
                response = client.get('/resources/create')
                # Should not redirect to login if session is maintained
                if response.status_code == 302:
                    assert '/auth/login' not in response.location
            
            # Cleanup
            UserDAL.delete_user(user.user_id)