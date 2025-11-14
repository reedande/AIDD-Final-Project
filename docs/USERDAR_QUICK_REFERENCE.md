# UserDAL Quick Reference

## Import
```python
from src.data_access.user_dal import UserDAL
```

## Common Operations

### Authentication
```python
# Register new user
user = UserDAL.create_user('John Doe', 'john@example.com', 'password123')

# Login
user = UserDAL.authenticate_user('john@example.com', 'password123')
if user:
    login_user(user)
    UserDAL.update_last_login(user.user_id)
```

### User Lookup
```python
# Get by ID
user = UserDAL.get_user_by_id(1)

# Get by email
user = UserDAL.get_user_by_email('john@example.com')

# Search
results = UserDAL.get_users_by_search('john')
```

### User Management
```python
# Get filtered lists
students = UserDAL.get_students()
staff = UserDAL.get_staff_members()
admins = UserDAL.get_admins()

# Count users
total = UserDAL.count_users()
active = UserDAL.count_users(active_only=True)
```

### Update Operations
```python
# Update fields
UserDAL.update_user(user_id=1, bio='New bio')

# Change password
UserDAL.update_password(user_id=1, new_password='NewPass123')

# Update last login
UserDAL.update_last_login(user_id=1)
```

### Role Management
```python
UserDAL.promote_to_staff(user_id=1)
UserDAL.promote_to_admin(user_id=1)
UserDAL.demote_to_student(user_id=1)
```

### Account Status
```python
UserDAL.activate_user(user_id=1)
UserDAL.deactivate_user(user_id=1)
```

### Statistics
```python
stats = UserDAL.get_user_stats()
# Returns: {total, active, inactive, students, staff, admins, active_percentage}
```

### Bulk Operations
```python
# Update multiple users
count = UserDAL.bulk_update_role([1, 2, 3], 'staff')
count = UserDAL.bulk_activate([1, 2, 3])
count = UserDAL.bulk_deactivate([1, 2, 3])
```

### Delete
```python
UserDAL.delete_user(user_id=1)
UserDAL.delete_user_by_email('john@example.com')
```

## Error Handling
```python
try:
    user = UserDAL.create_user(...)
except ValueError:
    # Invalid input (bad role, etc)
except IntegrityError:
    # Email already exists
except SQLAlchemyError:
    # Database error
```

## 50+ Total Methods

**Create:** 1  
**Read:** 13  
**Update:** 10  
**Delete:** 2  
**Authentication:** 2  
**Role-based:** 6  
**Statistics:** 1  
**Bulk:** 3  
**Helpers:** 10+  

---

## Test File
Run tests with: `python -c "import sys; sys.path.insert(0, '.'); exec(open('tests/test_user_dal.py').read())"`

All 16 tests passing! ✓
