"""
Authentication Blueprint
Handles user registration, login, logout, and session management.

Security Features:
- CSRF protection on all forms
- Bcrypt password hashing
- Secure session management with Flask-Login
- Input validation
- Rate limiting ready
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import re

from src.data_access.user_dal import UserDAL
from src.models.user import User

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


# ==================== VALIDATION HELPERS ====================

def is_valid_email(email: str) -> bool:
    """
    Validate email format.
    
    Args:
        email: Email address to validate
        
    Returns:
        bool: True if email format is valid
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def is_valid_password(password: str) -> bool:
    """
    Validate password strength.
    
    Requirements:
    - At least 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    
    Args:
        password: Password to validate
        
    Returns:
        bool: True if password meets requirements
    """
    if len(password) < 8:
        return False
    if not re.search(r'[A-Z]', password):
        return False
    if not re.search(r'[a-z]', password):
        return False
    if not re.search(r'[0-9]', password):
        return False
    return True


def get_password_strength_feedback(password: str) -> list:
    """
    Get feedback on password strength.
    
    Args:
        password: Password to validate
        
    Returns:
        list: List of missing requirements (empty if valid)
    """
    feedback = []
    
    if len(password) < 8:
        feedback.append(f"Password must be at least 8 characters (currently {len(password)})")
    if not re.search(r'[A-Z]', password):
        feedback.append("Password must include at least one uppercase letter")
    if not re.search(r'[a-z]', password):
        feedback.append("Password must include at least one lowercase letter")
    if not re.search(r'[0-9]', password):
        feedback.append("Password must include at least one digit")
    
    return feedback


# ==================== REGISTRATION ====================

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """
    User registration endpoint.
    
    GET: Display registration form
    POST: Process registration with CSRF protection
    
    CSRF Protection: Required (form token validation)
    
    Form Fields:
    - name: Full name (required, 2-120 characters)
    - email: Email address (required, unique, valid format)
    - password: Password (required, 8+ chars, uppercase, lowercase, digit)
    - confirm_password: Password confirmation (required, must match)
    - department: Department (optional)
    
    Returns:
        GET: Rendered registration form template
        POST: Redirect to login on success, form with errors on failure
    
    Success: User created with role='student', password hashed with bcrypt
    Errors:
        - Invalid email format
        - Email already registered
        - Password too weak
        - Passwords don't match
        - Missing required fields
    """
    # Redirect if already logged in
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        # Extract form data
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        department = request.form.get('department', '').strip()
        role = request.form.get('role', 'student').strip().lower()
        
        # List to collect errors
        errors = []
        
        # ===== VALIDATION =====
        
        # Name validation
        if not name:
            errors.append("Name is required")
        elif len(name) < 2:
            errors.append("Name must be at least 2 characters")
        elif len(name) > 120:
            errors.append("Name must be 120 characters or less")
        
        # Email validation
        if not email:
            errors.append("Email is required")
        elif not is_valid_email(email):
            errors.append("Please enter a valid email address")
        elif UserDAL.verify_email_exists(email):
            errors.append("This email is already registered")
        
        # Role validation
        valid_roles = ['student', 'staff', 'admin']
        if not role or role not in valid_roles:
            errors.append(f"Please select a valid account type")
        
        # Password validation
        if not password:
            errors.append("Password is required")
        else:
            password_feedback = get_password_strength_feedback(password)
            if password_feedback:
                errors.extend(password_feedback)
        
        # Confirm password validation
        if not confirm_password:
            errors.append("Please confirm your password")
        elif password != confirm_password:
            errors.append("Passwords do not match")
        
        # Department validation (optional but length check)
        if department and len(department) > 120:
            errors.append("Department name is too long")
        
        # ===== PROCESSING =====
        
        if not errors:
            try:
                # Create user using UserDAL with selected role
                user = UserDAL.create_user(
                    name=name,
                    email=email,
                    password=password,
                    role=role,  # Use the selected role from form
                    department=department if department else None
                )
                
                if user:
                    flash('Registration successful! Please log in.', 'success')
                    return redirect(url_for('auth.login'))
                else:
                    # This shouldn't happen if email validation passed
                    # but handle it gracefully
                    flash('Registration failed. Please try again.', 'error')
                    errors.append("An unexpected error occurred")
            
            except ValueError as e:
                flash(f'Validation error: {str(e)}', 'error')
                errors.append(f"Validation error: {str(e)}")
            except Exception as e:
                flash('An error occurred during registration. Please try again.', 'error')
                errors.append(f"Server error: {str(e)}")
        
        # If there are errors, redisplay form with errors
        if errors:
            return render_template('auth/register.html',
                                 name=name,
                                 email=email,
                                 department=department,
                                 role=role,
                                 errors=errors)
    
    # GET request: Display registration form
    return render_template('auth/register.html')


# ==================== LOGIN ====================

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    User login endpoint.
    
    GET: Display login form
    POST: Process login with CSRF protection
    
    CSRF Protection: Required (form token validation)
    
    Form Fields:
    - email: Email address (required)
    - password: Password (required)
    - remember_me: Remember login (optional checkbox)
    
    Returns:
        GET: Rendered login form template
        POST: Redirect to dashboard on success, form with errors on failure
    
    Features:
        - Password verified using bcrypt
        - Session created via Flask-Login
        - Last login timestamp updated
        - Remember me functionality
        - Account status check (active only)
    
    Errors:
        - Invalid email format
        - Email not found
        - Incorrect password
        - Account inactive/deactivated
    """
    # Redirect if already logged in
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember_me = request.form.get('remember_me') is not None
        
        errors = []
        
        # ===== VALIDATION =====
        
        if not email:
            errors.append("Email is required")
        elif not is_valid_email(email):
            errors.append("Please enter a valid email address")
        
        if not password:
            errors.append("Password is required")
        
        # ===== AUTHENTICATION =====
        
        if not errors:
            try:
                # Use UserDAL for authentication
                user = UserDAL.authenticate_user(email, password)
                
                if user:
                    # User authenticated successfully
                    
                    # Update last login timestamp
                    UserDAL.update_last_login(user.user_id)
                    
                    # Log in user with Flask-Login
                    login_user(user, remember=remember_me)
                    
                    flash(f'Welcome back, {user.name}!', 'success')
                    
                    # Redirect to next page or dashboard
                    next_page = request.args.get('next')
                    if next_page and next_page.startswith('/'):
                        return redirect(next_page)
                    return redirect(url_for('main.dashboard'))
                
                else:
                    # Authentication failed
                    # Generic message for security (don't reveal if email exists)
                    errors.append("Invalid email or password")
                    
            except Exception as e:
                flash('An error occurred during login. Please try again.', 'error')
                errors.append(f"Server error: {str(e)}")
        
        # If there are errors, redisplay form
        if errors:
            return render_template('auth/login.html',
                                 email=email,
                                 errors=errors)
    
    # GET request: Display login form
    return render_template('auth/login.html')


# ==================== LOGOUT ====================

@auth_bp.route('/logout', methods=['POST', 'GET'])
@login_required
def logout():
    """
    User logout endpoint.
    
    Methods: POST (preferred), GET (fallback)
    
    Features:
        - Clears Flask-Login session
        - Clears custom session data
        - Returns to login page
    
    Returns:
        Redirect to login page
    """
    try:
        # Log out user with Flask-Login first
        logout_user()
        
        # Clear any custom session data
        session.clear()
        
        flash('You have been logged out successfully.', 'success')
        
        # Redirect to login page
        response = redirect(url_for('auth.login'))
        # Add cache headers to prevent back button issues
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    
    except Exception as e:
        flash('An error occurred during logout.', 'error')
        return redirect(url_for('auth.login'))


# ==================== PROFILE ====================

@auth_bp.route('/profile')
@login_required
def profile():
    """
    Display current user's profile.
    
    Returns:
        Rendered profile template with user data
    """
    return render_template('auth/profile.html', user=current_user)


@auth_bp.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    """
    Update current user's profile information.
    
    CSRF Protection: Required
    
    Form Fields:
    - name: Full name (required, 2-120 characters)
    - email: Email address (required, must be unique if changed)
    - role: User role ('student', 'staff', 'admin')
    - department: Department (optional)
    - bio: Biography (optional, max 500 characters)
    
    Returns:
        Redirect to profile on success, form with errors on failure
    """
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip().lower()
    role = request.form.get('role', current_user.role).strip().lower()
    department = request.form.get('department', '').strip()
    bio = request.form.get('bio', '').strip()
    
    errors = []
    
    # ===== VALIDATION =====
    
    # Name validation
    if not name:
        errors.append("Name is required")
    elif len(name) < 2:
        errors.append("Name must be at least 2 characters")
    elif len(name) > 120:
        errors.append("Name must be 120 characters or less")
    
    # Email validation
    if not email:
        errors.append("Email is required")
    elif not is_valid_email(email):
        errors.append("Please enter a valid email address")
    elif email != current_user.email and UserDAL.verify_email_exists(email):
        # Email changed and new email already exists
        errors.append("This email is already in use")
    
    # Role validation
    valid_roles = ['student', 'staff', 'admin']
    if not role or role not in valid_roles:
        errors.append("Invalid account type selected")
    
    # Department validation
    if department and len(department) > 120:
        errors.append("Department name is too long")
    
    # Bio validation
    if bio and len(bio) > 500:
        errors.append("Biography must be 500 characters or less")
    
    # ===== PROCESSING =====
    
    if not errors:
        try:
            # Update user profile
            updated_user = UserDAL.update_user_profile(
                user_id=current_user.user_id,
                name=name,
                email=email,
                role=role,
                department=department if department else None,
                bio=bio if bio else None
            )
            
            if updated_user:
                # Force reload user from database to ensure all changes are reflected
                reloaded_user = UserDAL.get_user_by_id(current_user.user_id)
                
                if reloaded_user:
                    # Update all attributes from freshly loaded user
                    current_user.name = reloaded_user.name
                    current_user.email = reloaded_user.email
                    current_user.role = reloaded_user.role
                    current_user.department = reloaded_user.department
                    current_user.bio = reloaded_user.bio
                    current_user.updated_at = reloaded_user.updated_at
                    
                    # Force Flask-Login to refresh the session
                    # by logging out and logging back in
                    logout_user()
                    login_user(reloaded_user)
                    
                    flash('Profile updated successfully!', 'success')
                    return redirect(url_for('auth.profile'))
                else:
                    flash('User not found.', 'error')
                    errors.append("User not found")
            else:
                flash('Update failed. Please try again.', 'error')
                errors.append("Profile update failed")
        
        except Exception as e:
            flash('An error occurred while updating your profile.', 'error')
            errors.append(f"Server error: {str(e)}")
    
    # If errors, return to profile with error messages
    if errors:
        for error in errors:
            flash(error, 'error')
    
    return redirect(url_for('auth.profile'))


# ==================== CHANGE PASSWORD ====================

@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """
    Change password endpoint.
    
    CSRF Protection: Required
    
    Form Fields:
    - current_password: Current password (required)
    - new_password: New password (required, 8+ chars, strong)
    - confirm_password: Confirm new password (required, must match)
    
    Returns:
        GET: Rendered change password form
        POST: Redirect to profile on success, form with errors on failure
    """
    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        errors = []
        
        # ===== VALIDATION =====
        
        # Verify current password
        if not current_password:
            errors.append("Current password is required")
        elif not current_user.check_password(current_password):
            errors.append("Current password is incorrect")
        
        # Validate new password
        if not new_password:
            errors.append("New password is required")
        else:
            password_feedback = get_password_strength_feedback(new_password)
            if password_feedback:
                errors.extend(password_feedback)
        
        # Check password confirmation
        if not confirm_password:
            errors.append("Please confirm your new password")
        elif new_password != confirm_password:
            errors.append("Passwords do not match")
        
        # ===== PROCESSING =====
        
        if not errors:
            try:
                # Update password using UserDAL
                UserDAL.update_password(current_user.user_id, new_password)
                
                flash('Password changed successfully!', 'success')
                return redirect(url_for('auth.profile'))
            
            except Exception as e:
                flash('An error occurred while changing password.', 'error')
                errors.append(f"Server error: {str(e)}")
        
        # Redisplay form with errors
        if errors:
            return render_template('auth/change_password.html', errors=errors)
    
    return render_template('auth/change_password.html')


# ==================== ERROR HANDLERS ====================

@auth_bp.errorhandler(401)
def unauthorized(error):
    """Handle unauthorized access attempts."""
    flash('You must be logged in to access this page.', 'warning')
    return redirect(url_for('auth.login', next=request.url))


@auth_bp.errorhandler(403)
def forbidden(error):
    """Handle forbidden access attempts."""
    flash('You do not have permission to access this page.', 'error')
    return redirect(url_for('main.dashboard'))
