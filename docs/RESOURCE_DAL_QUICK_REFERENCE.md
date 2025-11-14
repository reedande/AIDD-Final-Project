# ResourceDAL Quick Reference

## Import
```python
from src.data_access.resource_dal import ResourceDAL
```

## Common Operations

### Create Resource
```python
resource = ResourceDAL.create_resource(
    owner_id=1,
    title='Study Room',
    category='Study rooms',
    location='Building 1, Floor 2',
    description='Quiet study space',
    capacity=6,
    requires_approval=False,
    status='draft'  # or 'published', 'archived'
)
```

### Resource Lookup
```python
# Get by ID
resource = ResourceDAL.get_resource_by_id(1)

# Get all published
published = ResourceDAL.get_published_resources()

# Get by owner
owner_resources = ResourceDAL.get_resources_by_owner(user_id=1)

# Get by category
study_rooms = ResourceDAL.get_resources_by_category('Study rooms')

# Search
results = ResourceDAL.search_resources('microscope')
results = ResourceDAL.search_resources('study', category='Study rooms', location='Building 1')
```

### Status Management
```python
# Publish resource
ResourceDAL.publish_resource(resource_id=1)

# Archive resource
ResourceDAL.archive_resource(resource_id=1)

# Get by status
draft = ResourceDAL.get_draft_resources()
archived = ResourceDAL.get_archived_resources()
```

### Update Operations
```python
# Update fields
ResourceDAL.update_resource(resource_id=1, capacity=10, description='Updated')

# Update rating
ResourceDAL.update_rating(resource_id=1, new_rating=4.5)

# Approval management
ResourceDAL.set_approval_requirement(resource_id=1, requires_approval=True)
```

### Approval Filtering
```python
# Get resources requiring approval
approval_req = ResourceDAL.get_approval_required_resources()

# Get open resources (no approval needed)
open_res = ResourceDAL.get_open_resources()
```

### Analytics
```python
stats = ResourceDAL.get_resource_stats()
# Returns: {total, published, draft, archived, approval_required, approval_percentage}

categories = ResourceDAL.get_categories()
# Returns: List of unique categories

cat_counts = ResourceDAL.get_categories_with_counts()
# Returns: {category: count, ...}
```

### Bulk Operations
```python
# Bulk publish
count = ResourceDAL.bulk_publish([1, 2, 3, 4])

# Bulk archive
count = ResourceDAL.bulk_archive([5, 6, 7])

# Bulk approval update
count = ResourceDAL.bulk_update_approval([1, 2, 3], requires_approval=True)
```

### Delete
```python
# Delete single
deleted = ResourceDAL.delete_resource(resource_id=1)

# Delete all by owner
count = ResourceDAL.delete_resources_by_owner(owner_id=1)
```

## Status Values
- **'draft'** - Resource being created, not visible to public
- **'published'** - Resource is live and bookable
- **'archived'** - Resource is no longer available

## Error Handling
```python
try:
    resource = ResourceDAL.create_resource(...)
except ValueError:
    # Invalid input (bad owner, status, etc)
except SQLAlchemyError:
    # Database error
```

## 40+ Total Methods

**Create:** 1  
**Read:** 13  
**Update:** 6  
**Delete:** 2  
**Approval:** 2  
**Analytics:** 2  
**Bulk:** 3  
**Helpers:** 10+  

---

## Test File
Run tests with: `python -c "import sys; sys.path.insert(0, '.'); exec(open('tests/test_resource_dal.py').read())"`

All 20 tests passing! ✓
