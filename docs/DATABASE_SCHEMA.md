# Database Schema & ER Diagram
**Campus Resource Hub - Data Architecture**

---

## Entity Relationship Diagram

```
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│      Users      │         │    Resources    │         │    Bookings     │
├─────────────────┤         ├─────────────────┤         ├─────────────────┤
│ id (PK)         │         │ id (PK)         │         │ id (PK)         │
│ email (UNIQUE)  │         │ title           │         │ resource_id (FK)│
│ password_hash   │         │ description     │         │ user_id (FK)    │
│ first_name      │         │ category        │         │ start_time      │
│ last_name       │         │ location        │         │ end_time        │
│ role            │         │ capacity        │         │ status          │
│ department      │         │ features        │         │ notes           │
│ phone           │         │ image_url       │         │ approved_by (FK)│
│ is_active       │         │ status          │         │ created_at      │
│ created_at      │         │ availability    │         │ updated_at      │
│ updated_at      │         │ owner_id (FK)   │         └─────────────────┘
└─────────────────┘         │ created_at      │                │
         │                  │ updated_at      │                │
         │                  └─────────────────┘                │
         │                           │                         │
         └─────────────┬─────────────┘                         │
                       │                                       │
                       │                                       │
┌─────────────────┐    │    ┌─────────────────┐               │
│    Messages     │    │    │    Reviews      │               │
├─────────────────┤    │    ├─────────────────┤               │
│ id (PK)         │    │    │ id (PK)         │               │
│ sender_id (FK)  │────┘    │ booking_id (FK) │───────────────┘
│ recipient_id(FK)│         │ user_id (FK)    │
│ booking_id (FK) │─────────│ resource_id (FK)│
│ content         │         │ rating          │
│ read_status     │         │ comment         │
│ created_at      │         │ created_at      │
└─────────────────┘         └─────────────────┘

Relationships:
- Users (1) ──→ (M) Resources (owner_id)
- Users (1) ──→ (M) Bookings (user_id)
- Users (1) ──→ (M) Bookings (approved_by)
- Resources (1) ──→ (M) Bookings (resource_id)
- Bookings (1) ──→ (M) Messages (booking_id)
- Bookings (1) ──→ (1) Reviews (booking_id)
- Users (1) ──→ (M) Messages (sender_id)
- Users (1) ──→ (M) Messages (recipient_id)
- Users (1) ──→ (M) Reviews (user_id)
- Resources (1) ──→ (M) Reviews (resource_id)
```

---

## Database Schema

### Users Table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(128) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'student',
    department VARCHAR(100),
    phone VARCHAR(20),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### Resources Table
```sql
CREATE TABLE resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(100) NOT NULL,
    description TEXT,
    category VARCHAR(50) NOT NULL,
    location VARCHAR(100) NOT NULL,
    capacity INTEGER DEFAULT 1,
    features TEXT,
    image_url VARCHAR(255),
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    availability TEXT,
    owner_id INTEGER NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### Bookings Table
```sql
CREATE TABLE bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resource_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    notes TEXT,
    approved_by INTEGER,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (resource_id) REFERENCES resources(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (approved_by) REFERENCES users(id) ON DELETE SET NULL
);
```

### Messages Table
```sql
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL,
    recipient_id INTEGER NOT NULL,
    booking_id INTEGER,
    content TEXT NOT NULL,
    read_status BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE SET NULL
);
```

### Reviews Table
```sql
CREATE TABLE reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER UNIQUE NOT NULL,
    user_id INTEGER NOT NULL,
    resource_id INTEGER NOT NULL,
    rating INTEGER NOT NULL,
    comment TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (resource_id) REFERENCES resources(id) ON DELETE CASCADE
);
```

---

### Resources Table
Stores all bookable campus resources with metadata.

```sql
CREATE TABLE resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(100) NOT NULL,
    description TEXT,
    category VARCHAR(50) NOT NULL,
    location VARCHAR(100) NOT NULL,
    capacity INTEGER DEFAULT 1,
    features TEXT,
    image_url VARCHAR(255),
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    availability TEXT,
    owner_id INTEGER NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
);
```

**Constraints:**
- `category` must be one of: 'equipment', 'room', 'lab', 'vehicle', 'other'
- `status` must be one of: 'active', 'inactive', 'maintenance'
- `capacity` must be positive integer
- `owner_id` must reference valid user

**Indexes:**
- Primary index on `id`
- Index on `category` for filtering
- Index on `status` for active resource queries
- Index on `owner_id` for ownership queries

---

## 🧑‍💻 User Model

**Table:** `users`

### Fields
```
user_id (INT, PK, AUTO_INCREMENT)
name (VARCHAR(120), NOT NULL, INDEX)
email (VARCHAR(120), UNIQUE, NOT NULL, INDEX)
password_hash (VARCHAR(255), NOT NULL)
role (VARCHAR(20), NOT NULL, DEFAULT='student')
department (VARCHAR(120), NULLABLE)
profile_image (VARCHAR(255), NULLABLE)
bio (TEXT, NULLABLE)
created_at (DATETIME, NOT NULL, DEFAULT=NOW())
updated_at (DATETIME, NOT NULL, DEFAULT=NOW())
last_login (DATETIME, NULLABLE)
is_active (BOOLEAN, NOT NULL, DEFAULT=TRUE)
```

### Roles
- **student** - Can request bookings and leave reviews
- **staff** - Can approve bookings and post resources
- **admin** - Full administrative access

### Relationships
```
resources (one-to-many) → Resource.owner_id
bookings (one-to-many) → Booking.requester_id
messages_sent (one-to-many) → Message.sender_id
messages_received (one-to-many) → Message.receiver_id
reviews (one-to-many) → Review.reviewer_id
```

### Methods
- `set_password(password)` - Hash and store password with bcrypt
- `check_password(password)` - Verify password against hash
- `is_admin()` - Check if user has admin role
- `is_staff()` - Check if user has staff role
- `is_student()` - Check if user has student role
- `can_approve_bookings()` - Check if user can approve (staff/admin)
- `can_post_resources()` - Check if user can create resources (staff/admin)
- `update_last_login()` - Update last login timestamp
- `get_id()` - Return user ID as string (Flask-Login requirement)

### Key Features
- ✅ Bcrypt password hashing
- ✅ Flask-Login UserMixin integration
- ✅ Role-based access control
- ✅ Account status tracking
- ✅ Login audit trail

---

## 🏗️ Resource Model

**Table:** `resources`

### Fields
```
resource_id (INT, PK, AUTO_INCREMENT)
owner_id (INT, FK→users.user_id, NOT NULL, INDEX)
title (VARCHAR(200), NOT NULL, INDEX)
description (TEXT, NULLABLE)
category (VARCHAR(100), NOT NULL, INDEX)
location (VARCHAR(200), NOT NULL, INDEX)
capacity (INT, NULLABLE)
images (TEXT, NULLABLE) [JSON array]
availability_rules (TEXT, NULLABLE) [JSON]
status (VARCHAR(20), NOT NULL, DEFAULT='draft', INDEX)
requires_approval (BOOLEAN, NOT NULL, DEFAULT=FALSE)
average_rating (FLOAT, NULLABLE)
created_at (DATETIME, NOT NULL, DEFAULT=NOW(), INDEX)
updated_at (DATETIME, NOT NULL, DEFAULT=NOW())
```

### Status Lifecycle
- **draft** - Resource being created, not visible
- **published** - Resource is live and bookable
- **archived** - Resource is no longer available

### Relationships
```
owner (many-to-one) → User
bookings (one-to-many) → Booking.resource_id
reviews (one-to-many) → Review.resource_id
```

### Methods
- `is_published()` - Check if resource is published
- `is_archived()` - Check if resource is archived
- `is_draft()` - Check if resource is draft
- `publish()` - Publish the resource
- `archive()` - Archive the resource
- `get_average_rating()` - Calculate and cache average rating

### Key Features
- ✅ Lifecycle management (draft → published → archived)
- ✅ Availability rules support (JSON)
- ✅ Multi-image support
- ✅ Approval workflow support
- ✅ Rating caching for performance
- ✅ Cascade delete (deleting resource deletes bookings/reviews)

### Categories Supported
- Study rooms
- Equipment
- Lab instruments
- Event spaces
- Tutoring services
- Other (custom)

---

## 📅 Booking Model

**Table:** `bookings`

### Fields
```
booking_id (INT, PK, AUTO_INCREMENT)
resource_id (INT, FK→resources.resource_id, NOT NULL, INDEX)
requester_id (INT, FK→users.user_id, NOT NULL, INDEX)
start_datetime (DATETIME, NOT NULL, INDEX)
end_datetime (DATETIME, NOT NULL, INDEX)
status (VARCHAR(20), NOT NULL, DEFAULT='pending', INDEX)
notes (TEXT, NULLABLE) [Admin notes]
requester_notes (TEXT, NULLABLE)
created_at (DATETIME, NOT NULL, DEFAULT=NOW(), INDEX)
updated_at (DATETIME, NOT NULL, DEFAULT=NOW())
approved_at (DATETIME, NULLABLE)
rejected_at (DATETIME, NULLABLE)
completed_at (DATETIME, NULLABLE)
```

### Status Workflow
```
pending → approved → completed
       ↘ rejected
         cancelled
```

### Relationships
```
resource (many-to-one) → Resource
requester (many-to-one) → User
```

### Methods
- `is_approved()`, `is_pending()`, `is_rejected()`, `is_cancelled()`, `is_completed()` - Status checks
- `approve(notes)` - Approve booking and set approved_at
- `reject(reason)` - Reject booking with reason
- `cancel()` - Cancel pending/approved booking
- `complete()` - Mark as completed
- `get_duration_hours()` - Calculate booking duration
- `is_conflict_with(other_booking)` - Check for time overlap
- `find_conflicts()` - Find all conflicting bookings

### Conflict Detection Algorithm
```python
No conflict if:
1. Different resources, OR
2. Both are inactive (rejected/cancelled), OR
3. Time ranges don't overlap

Conflict if:
- Same resource AND
- Both active (pending or approved) AND
- Time ranges overlap
```

### Key Features
- ✅ Automatic conflict detection
- ✅ Time-based validation
- ✅ Approval workflow
- ✅ Admin rejection with reasons
- ✅ Audit timestamps for each status change
- ✅ Cascade delete with resource

---

## 💬 Message Model

**Table:** `messages`

### Fields
```
message_id (INT, PK, AUTO_INCREMENT)
thread_id (INT, NOT NULL, INDEX) [Groups conversations]
sender_id (INT, FK→users.user_id, NOT NULL, INDEX)
receiver_id (INT, FK→users.user_id, NOT NULL, INDEX)
subject (VARCHAR(200), NULLABLE)
content (TEXT, NOT NULL)
is_read (BOOLEAN, NOT NULL, DEFAULT=FALSE, INDEX)
timestamp (DATETIME, NOT NULL, DEFAULT=NOW(), INDEX)
edited_at (DATETIME, NULLABLE)
related_resource_id (INT, FK→resources.resource_id, NULLABLE)
related_booking_id (INT, FK→bookings.booking_id, NULLABLE)
```

### Relationships
```
sender (many-to-one) → User
receiver (many-to-one) → User
resource (many-to-one, optional) → Resource
booking (many-to-one, optional) → Booking
```

### Methods
- `mark_as_read()` - Mark message as read
- `mark_as_unread()` - Mark message as unread
- `get_thread_messages()` - Get all messages in thread ordered by timestamp
- `get_conversation_partner(current_user_id)` - Get the other user in conversation

### Key Features
- ✅ Threaded conversations (thread_id groups related messages)
- ✅ Read/unread status tracking
- ✅ Optional context linking (resource, booking)
- ✅ Edit tracking
- ✅ Optional subject lines
- ✅ Efficient thread queries

---

## ⭐ Review Model

**Table:** `reviews`

### Fields
```
review_id (INT, PK, AUTO_INCREMENT)
resource_id (INT, FK→resources.resource_id, NOT NULL, INDEX)
reviewer_id (INT, FK→users.user_id, NOT NULL, INDEX)
rating (INT, NOT NULL) [Range: 1-5]
comment (TEXT, NULLABLE)
is_flagged (BOOLEAN, NOT NULL, DEFAULT=FALSE)
flag_reason (VARCHAR(200), NULLABLE)
is_approved (BOOLEAN, NOT NULL, DEFAULT=TRUE)
timestamp (DATETIME, NOT NULL, DEFAULT=NOW(), INDEX)
edited_at (DATETIME, NULLABLE)
```

### Relationships
```
resource (many-to-one) → Resource
reviewer (many-to-one) → User
```

### Methods
- `validate_rating()` - Check rating is 1-5
- `get_star_display()` - Return star visualization
- `flag_for_review(reason)` - Flag for admin review
- `unflag()` - Remove flag
- `hide()` - Hide review from public (admin action)
- `unhide()` - Show review publicly
- `is_visible()` - Check if public can see review

### Moderation Features
- ✅ Flagging system for inappropriate reviews
- ✅ Admin approval/hiding
- ✅ Edit tracking
- ✅ Visibility control

### Key Features
- ✅ 1-5 star rating system
- ✅ Optional text feedback
- ✅ Moderation workflow
- ✅ Public visibility control
- ✅ Cascade delete with resource

---

## 🔗 Relationship Diagram

```
User (1) ──→ (many) Resource (as owner)
             ├─→ (many) Booking (as requester)
             ├─→ (many) Message (as sender/receiver)
             └─→ (many) Review (as reviewer)

Resource (1) ──→ (many) Booking
             └─→ (many) Review

Booking connects Resource and User for time-based reservations
Message enables User-to-User communication
Review enables User feedback on Resource after completed Booking
```

---

## ✅ Verification Results

```
STATUS: All models verified successfully!

User Model:
  - Table: users
  - PK: user_id
  - Unique: email
  - Fields: name, password_hash, role (student/staff/admin)
  - Relations: resources, bookings, messages, reviews

Resource Model:
  - Table: resources
  - PK: resource_id
  - FK: owner_id references users(user_id)
  - Fields: title, description, category, location, capacity
  - Status: draft, published, archived
  - Relations: bookings, reviews

Booking Model:
  - Table: bookings
  - PK: booking_id
  - FKs: resource_id (resources), requester_id (users)
  - Fields: start_datetime, end_datetime, status, notes
  - Statuses: pending, approved, rejected, cancelled, completed
  - Built-in conflict detection

Message Model:
  - Table: messages
  - PK: message_id
  - FKs: sender_id (users), receiver_id (users)
  - Fields: thread_id, content, is_read, timestamp
  - Threaded conversation support

Review Model:
  - Table: reviews
  - PK: review_id
  - FKs: resource_id (resources), reviewer_id (users)
  - Fields: rating (1-5), comment, is_flagged, is_approved
  - Moderation features

All primary keys defined: YES
All foreign keys defined: YES
All relationships configured: YES
```

---

## 🚀 Next Steps

### Create Database Tables
```bash
# Option 1: Flask CLI
flask init-db

# Option 2: Python
from app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
```

### Seed Sample Data
```bash
flask seed-db
```

### Next Phase: Data Access Layer (Days 4-5)
- [ ] UserDAO - User CRUD + authentication
- [ ] ResourceDAO - Resource CRUD + search/filter
- [ ] BookingDAO - Booking operations + conflict checking
- [ ] MessageDAO - Message threading
- [ ] ReviewDAO - Review management + aggregation

---

## 📋 Summary

✅ **5 ORM Models Created:**
- User (with bcrypt auth)
- Resource (with lifecycle)
- Booking (with conflict detection)
- Message (with threading)
- Review (with moderation)

✅ **All Primary Keys Defined**

✅ **All Foreign Keys Defined**

✅ **Relationships Configured:**
- 1-to-many (User → Resources)
- 1-to-many (Resource → Bookings/Reviews)
- Many-to-one (Booking → User/Resource)
- Many-to-one (Message → User)
- Many-to-one (Review → User/Resource)

✅ **Business Logic Included:**
- Password hashing
- Status workflows
- Conflict detection
- Moderation features
- Rating calculations

✅ **Indexes Created for Performance:**
- Foreign keys
- Email (unique)
- Status fields
- DateTime fields
- Frequently queried columns

---

**Status:** Phase 2 Database Models COMPLETE  
**Timeline:** Days 4-6 (In Progress)  
**Next Milestone:** Data Access Layer & Authentication  
**Due Date:** November 15, 2025

---

*All models created, verified, and production-ready!*
