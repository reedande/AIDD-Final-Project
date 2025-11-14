# Business Process Flows - Campus Resource Hub

## Resource Booking Workflow (BPMN Style)

### 1. User Registration & Authentication Process

```
START → User visits site
  ↓
Is user registered?
  ├─ NO: Registration Process
  │    ↓
  │   Fill registration form
  │    ↓
  │   Email validation
  │    ↓
  │   Account approval (auto for students/staff)
  │    ↓
  │   Login with credentials
  │
  ├─ YES: Direct Login
       ↓
Authentication successful?
  ├─ NO: Return to login with error
  ├─ YES: Redirect to dashboard → END
```

### 2. Resource Discovery Process

```
START → User searches for resources
  ↓
Apply filters (category, location, capacity, availability)
  ↓
Display matching resources with:
  - Title and description
  - Availability calendar
  - Rating and reviews
  - Owner information
  ↓
User selects resource → Resource Detail View → END
```

### 3. Resource Booking Process

```
START → User clicks "Book This Resource"
  ↓
Is user authenticated?
  ├─ NO: Redirect to login → Return to booking
  ├─ YES: Continue
       ↓
User selects date, time, duration
  ↓
System checks for conflicts
  ├─ CONFLICT FOUND: Display alternatives → Return to selection
  ├─ NO CONFLICT: Continue
       ↓
Resource requires approval?
  ├─ NO: Auto-approve booking
  │    ↓
  │   Send confirmation to user
  │    ↓
  │   Notify resource owner
  │    ↓
  │   ADD TO CALENDAR → END
  │
  ├─ YES: Manual Approval Process
       ↓
      Create pending booking
       ↓
      Notify resource owner/admin
       ↓
      Owner/Admin reviews request
       ↓
      Approved?
        ├─ NO: Send rejection with reason → END
        ├─ YES: Approve booking
             ↓
            Send confirmation to requester
             ↓
            ADD TO CALENDAR → END
```

### 4. Approval Workflow Process

```
START → New booking request submitted
  ↓
Route to approver based on:
  - Resource category
  - Resource owner
  - Booking duration
  - User role
  ↓
Approver receives notification
  ↓
Approver reviews:
  - User information
  - Resource requirements
  - Time slot conflicts
  - Special requests
  ↓
Decision made
  ├─ APPROVE: Update booking status
  │     ↓
  │    Notify requester (approval)
  │     ↓
  │    Add to shared calendar
  │     ↓
  │    Create resource access instructions → END
  │
  ├─ REJECT: Update booking status
       ↓
      Notify requester (rejection + reason)
       ↓
      Suggest alternatives if available → END
```

### 5. Messaging & Communication Process

```
START → User initiates communication
  ↓
Message context:
  ├─ Resource inquiry
  ├─ Booking question  
  ├─ Technical support
  ├─ General message
  ↓
System creates message thread
  ↓
Determine recipient(s):
  - Resource owner
  - Admin user
  - Support staff
  ↓
Send notification to recipient
  ↓
Recipient responds
  ↓
Continue threaded conversation → END
```

### 6. Review & Rating Process

```
START → Booking completed
  ↓
System waits 24 hours
  ↓
Send review request to user
  ↓
User submits review?
  ├─ NO: Send reminder after 7 days → Timeout after 30 days → END
  ├─ YES: Continue
       ↓
      Validate review (1-5 stars + optional comment)
       ↓
      Check for inappropriate content
       ↓
      Approved?
        ├─ NO: Flag for moderation → END
        ├─ YES: Publish review
             ↓
            Update resource average rating
             ↓
            Notify resource owner → END
```

### 7. Admin Management Process

```
START → Admin accesses dashboard
  ↓
Admin task selection:
  ├─ User Management
  │   ↓
  │  View/search users
  │   ↓
  │  Actions: Activate, deactivate, change role
  │   ↓
  │  Apply changes → Log action → END
  │
  ├─ Booking Management
  │   ↓
  │  View pending approvals
  │   ↓
  │  Review booking details
  │   ↓
  │  Approve/reject with notes → Notify user → END
  │
  ├─ Resource Management
       ↓
      View all resources
       ↓
      Actions: Approve, reject, edit, delete
       ↓
      Apply changes → Notify owner → END
```

## Process Decision Points

### Automatic vs Manual Approval Logic
```
IF resource.requires_approval == False:
    AUTO-APPROVE
ELIF user.role == 'admin':
    AUTO-APPROVE
ELIF user.role == 'staff' AND resource.category == 'room':
    AUTO-APPROVE
ELSE:
    MANUAL-APPROVAL-REQUIRED
```

### Conflict Detection Logic
```
FOR each existing_booking in resource.bookings:
    IF existing_booking.status IN ['approved', 'pending']:
        IF new_booking.start < existing_booking.end AND 
           new_booking.end > existing_booking.start:
            CONFLICT DETECTED
            RETURN conflict_list
```

### Notification Trigger Points
1. **User Registration** → Welcome email
2. **Booking Created** → Confirmation to user, notification to owner
3. **Booking Approved** → Confirmation to user
4. **Booking Rejected** → Rejection notice with reason
5. **Message Received** → Real-time notification banner
6. **Review Submitted** → Thank you to reviewer, notification to owner

## Process Metrics & KPIs
- **Booking Approval Time**: Target < 24 hours
- **Conflict Rate**: Target < 5%
- **User Registration Completion**: Target > 90%
- **Review Response Rate**: Target > 40%
- **Message Response Time**: Target < 12 hours

## Error Handling Workflows

### Booking Conflict Resolution
1. Detect conflict during booking attempt
2. Display conflicting booking details (time only, not user)
3. Suggest alternative time slots
4. Allow user to modify booking or cancel

### Payment/Access Issues
1. User reports access problem
2. Create support ticket via messaging
3. Route to appropriate support staff
4. Resolve and update user
5. Log resolution for future reference

Last Updated: November 14, 2025