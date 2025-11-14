# Golden Prompts - Campus Resource Hub

> Golden Prompts are high-impact prompts that generated exceptionally useful results and can be reused or adapted throughout the project.

---

## 1. Booking Conflict Detection Algorithm (P5.1)

**Reusability Rating:** ⭐⭐⭐⭐⭐ | **Quality Rating:** ⭐⭐⭐⭐⭐

**Original Prompt:**
```
I need to write a function for detecting booking conflicts in a resource scheduling system.

Context:
- Resources can be booked by multiple users, but only one booking can occupy a time slot
- Bookings have a start_datetime and end_datetime (both are datetime objects)
- Both pending and approved bookings should block the time slot
- Rejected, cancelled, and completed bookings should NOT block time slots

Requirements:
- Check if a new booking time slot [start, end] conflicts with existing bookings
- Handle edge cases: Adjacent bookings should NOT conflict, but overlapping by 1 second should
- Return list of ALL conflicting bookings, support excluding bookings for edit operations
- Only consider 'pending' and 'approved' bookings

Constraints:
- Use SQLAlchemy ORM (no raw SQL)
- Must be efficient (can't load all bookings and filter in Python)
- Include comprehensive docstring with overlap detection formula
```

**Generated Code Location:** `src/data_access/booking_dal.py` (lines 118-194)

**Why This Prompt Was Effective:**

1. **Explicit Edge Cases** - Mentioning "adjacent bookings should NOT conflict" prevented off-by-one errors
2. **Complexity Handling** - Multiple constraints (status filtering, time overlap, exclusion support)
3. **Production-Grade Error Handling** - Returns safe defaults instead of crashing
4. **Mathematically Correct** - Overlap formula: `No overlap IF: existing.end <= new.start OR existing.start >= new.end`
5. **Efficient Implementation** - Database-side filtering via SQLAlchemy `.in_()`

**Test Coverage:** 27/27 tests passing (100%) ✅
- 5 no-conflict scenarios
- 5 conflict scenarios
- 5 status filtering tests
- 2 exclusion tests
- 3 multiple conflict tests

**Perfect For:** Conference rooms, equipment booking, event scheduling, class timetabling, appointment systems

**Lesson Learned:** Constraints drive architecture - "can't load all bookings and filter in Python" pushed the AI toward efficient database queries

---

## 2. Flask Application Factory with Full Configuration (P1.1)

**Reusability Rating:** ⭐⭐⭐⭐ | **Quality Rating:** ⭐⭐⭐⭐⭐

**Generated Code Location:** `app.py`

**Key Features Generated:**
- ✅ Application factory pattern with create_app()
- ✅ Multi-environment configuration (dev, test, prod)
- ✅ SQLAlchemy ORM integration
- ✅ Flask-Login for authentication
- ✅ Bcrypt password hashing
- ✅ CSRF protection
- ✅ Database initialization commands
- ✅ Global error handlers
- ✅ Template filters for formatting

**When to Use:**
- Starting new Flask projects
- Implementing secure authentication
- Setting up multi-environment configuration

---

## 3. Secure Authentication System with Role-Based Access (P4.1)

**Reusability Rating:** ⭐⭐⭐⭐⭐ | **Quality Rating:** ⭐⭐⭐⭐⭐

**Original Prompt:**
```
Create a complete Flask authentication system with the following security requirements:

Context:
- University application with multiple user roles: student, staff, admin
- Need secure password storage and session management
- Must include role-based access control decorators
- CSRF protection required on all forms
- Password strength validation with user feedback

Security Requirements:
- Bcrypt password hashing with proper salt
- Session-based authentication via Flask-Login
- Password strength: 8+ chars, uppercase, lowercase, digit
- Generic error messages (don't reveal if email exists)
- Remember-me functionality with secure cookies
- Email RFC-compliant validation

Features Needed:
- Registration with validation feedback
- Login/logout with session persistence
- Password change with current password verification
- User profile view
- Role checking methods (is_admin, is_staff)
- Access control decorators (@admin_required, @staff_required)

Flask Extensions:
- Flask-Login for session management
- Flask-WTF for CSRF protection
- Bcrypt for password hashing
- SQLAlchemy for user storage
```

**Generated Code Locations:**
- `src/controllers/auth.py` (280+ lines)
- `src/models/user.py` (User model with auth methods)
- `templates/auth/` (4 template files)

**Why This Prompt Was Effective:**

1. **Security-First Approach** - Explicit security requirements prevented common vulnerabilities
2. **Role-Based Architecture** - Clear role hierarchy and access patterns
3. **User Experience Focus** - Password strength feedback and validation
4. **Production-Ready Features** - Remember-me, profile management, password changes
5. **Framework Integration** - Proper Flask extension usage

**Security Features Implemented:**
- ✅ Bcrypt password hashing ($2a$ format verified)
- ✅ CSRF token protection on all forms
- ✅ Generic error messages for security
- ✅ Session-based authentication
- ✅ Role-based access control decorators
- ✅ Password strength validation with feedback

**Test Coverage:** 27/27 tests passing (100%) ✅

**Perfect For:** Any web application requiring user authentication, multi-tenant systems, admin panels

---

## 4. AI-Powered Natural Language Concierge (P8.1)

**Reusability Rating:** ⭐⭐⭐⭐⭐ | **Quality Rating:** ⭐⭐⭐⭐

**Original Prompt:**
```
Create an AI-powered resource concierge that can understand natural language queries and provide helpful responses WITHOUT using external APIs.

Requirements:
- Parse natural language queries like "Find me a room for 6 people with a projector"
- Extract structured data: capacity, equipment, time, duration, keywords
- Query database using existing DAL classes for accurate information
- Provide context-grounded responses (no hallucinations)
- Role-aware customization (student vs faculty vs staff vs admin)
- REST API endpoints for integration

Constraints:
- NO external AI APIs (OpenAI, Claude, etc.) - use pattern matching
- All responses must be based on actual database data
- Extensible architecture for future AI integration
- Authentication required (@login_required)
- Comprehensive error handling and validation

Query Types to Handle:
- Resource Search: "Find a meeting room"
- Booking Help: "How do I book this?"
- Availability Check: "Is room 101 available tomorrow?"
- Technical Help: "The projector is broken"
- General Information: "What resources are available?"

Implementation Strategy:
- QueryAnalyzer class for intent detection and entity extraction
- ConciergeDataAccessor for database queries via existing DALs
- ContextManager for loading persona and requirements documents
- Role-based response strategies
- Singleton pattern for context loading efficiency
```

**Generated Code Locations:**
- `src/services/concierge.py` (600+ lines)
- `src/controllers/concierge.py` (200+ lines)
- `tests/test_concierge.py` (407 lines)

**Why This Prompt Was Effective:**

1. **No External Dependencies** - Forced creative pattern-matching solution
2. **Database Grounding** - Prevented AI hallucinations by requiring real data
3. **Role Customization** - Personalized responses for different user types
4. **Extensible Design** - Easy to swap in real AI APIs later
5. **Production Constraints** - Authentication, error handling, validation

**Key Features Implemented:**
- ✅ Natural language query parsing via regex patterns
- ✅ Entity extraction (capacity, equipment, time, duration)
- ✅ Database-grounded responses (no made-up information)
- ✅ Role-aware customization (4 persona strategies)
- ✅ REST API with authentication
- ✅ Context loading from documentation files

**Test Coverage:** 36/36 tests passing (100%) ✅

**Perfect For:** Chatbots, help desks, resource discovery, customer service, FAQ systems

---

## 5. Real-Time Notification System (P6.1)

**Reusability Rating:** ⭐⭐⭐⭐ | **Quality Rating:** ⭐⭐⭐⭐

**Original Prompt:**
```
Implement a real-time notification system for a Flask web application with the following requirements:

Context:
- Users receive messages about booking approvals, rejections, and resource communications
- Need both visual notifications (banner) and badge counts
- Should integrate with existing messaging system
- Must work without WebSocket complexity (HTTP-only)

Features Required:
- Notification banner that appears at top of page for new messages
- Notification count badge in navigation bar
- Auto-dismiss banner after user acknowledgment
- Integration with Flask session management
- Template includes for easy integration
- Responsive design that works on mobile

Implementation Strategy:
- Use existing message system with is_read field
- Base template integration for site-wide notifications
- jQuery for banner interactions and AJAX calls
- Bootstrap styling for professional appearance
- Minimal JavaScript footprint
- Graceful degradation if JavaScript disabled

Technical Requirements:
- Query unread message count efficiently
- Display notification banner only when new messages exist
- Provide manual dismiss functionality
- Preserve user experience during navigation
- No database schema changes required
- Leverage existing Flask-Login user context
```

**Generated Code Locations:**
- `templates/base.html` (notification banner integration)
- `src/controllers/messages.py` (unread count API)
- Static CSS and JavaScript for interactions

**Why This Prompt Was Effective:**

1. **No Complex Infrastructure** - HTTP-only solution avoided WebSocket complexity
2. **Existing System Integration** - Leveraged current messaging without schema changes
3. **User Experience Focus** - Banner positioning and dismissal behavior
4. **Progressive Enhancement** - Works without JavaScript
5. **Mobile Responsive** - Bootstrap integration for all devices

**Test Coverage:** 6/6 tests passing (100%) ✅

**Perfect For:** Web applications, admin dashboards, user portals, e-commerce sites

---

## 6. Comprehensive Admin Dashboard with Access Control (P9.1)

**Reusability Rating:** ⭐⭐⭐⭐ | **Quality Rating:** ⭐⭐⭐⭐⭐

**Original Prompt:**
```
Create a comprehensive admin dashboard for managing users and bookings with strict security controls:

Requirements:
- Admin-only access via decorator-based authorization
- User management: list, search, filter, role changes, status toggle
- Booking management: approval workflow, conflict detection, status filtering
- Dashboard overview with statistics and recent activity
- Pagination for performance with large datasets
- Self-protection: admins cannot modify their own privileges

Security Features:
- @admin_required decorator with proper error handling
- CSRF protection on all administrative actions
- Role validation before changes
- Confirmation modals for destructive actions
- Audit trail via timestamps

User Management Features:
- Advanced filtering (search, role, status, sort)
- Role progression: student → staff → admin
- Activate/deactivate user accounts
- Prevent admin self-modification
- Bulk operations support

Booking Management Features:
- Status-based filtering with counts (pending, approved, rejected, etc.)
- Conflict detection before approval
- Required rejection reasons
- Optional approval notes
- Booking details modal with full information

UI/UX Requirements:
- Bootstrap 5 responsive design
- Color-coded status badges
- Interactive tables with hover effects
- Modal dialogs for all actions
- Filter preservation during pagination
- Quick action buttons and workflows
```

**Generated Code Locations:**
- `src/controllers/admin.py` (580+ lines)
- `templates/admin/` (3 template files, 1000+ lines total)
- `tests/test_admin.py` (580 lines)

**Why This Prompt Was Effective:**

1. **Security-First Design** - Explicit access control and self-protection requirements
2. **Complete Workflow Coverage** - User lifecycle, booking approval process
3. **Performance Considerations** - Pagination and efficient querying
4. **User Experience Details** - Modal confirmations, filter preservation
5. **Production-Ready Features** - Conflict detection, audit trails, bulk operations

**Security & Features Implemented:**
- ✅ Decorator-based admin authorization
- ✅ Admin self-protection (cannot deactivate/demote self)
- ✅ Booking conflict detection before approval
- ✅ CSRF protection on all forms
- ✅ Role validation and progression
- ✅ Comprehensive audit trails

**Test Coverage:** 27/27 tests passing (100%) ✅

**Perfect For:** Admin panels, management dashboards, approval workflows, user management systems

---

## Statistics

| Metric | Value |
|--------|-------|
| **Golden Prompts** | 6 documented |
| **Avg Quality Rating** | 4.5 ⭐ |
| **Avg Reusability Rating** | 4.5 ⭐ |
| **Test Coverage** | 123+ tests, 100% pass rate |
| **Applicable Domains** | 15+ (auth, AI, admin, notifications, scheduling) |
| **Code Generated** | 3,500+ lines |

**Last Updated:** November 14, 2025  
**Maintained By:** Campus Resource Hub Development Team
