# Campus Resource Hub - AiDD 2025 Capstone Project

A full-stack web application for listing, searching, booking, and managing campus resources (study rooms, equipment, lab instruments, event spaces, tutoring time, etc.). Built with Flask, SQLite, and Bootstrap 5.

**Project Status:** In Development (Days 1-3: Complete ✅ | Current Phase: Database & Auth)  
**Due Date:** November 15, 2025 (11:59 PM)

---

## 📋 Project Overview

The Campus Resource Hub enables university departments, student organizations, and individuals to:
- **List & Share** campus resources with detailed metadata
- **Search & Filter** by category, location, availability, and capacity
- **Book & Reserve** resources with calendar integration and conflict detection
- **Communicate** via messaging threads between requesters and resource owners
- **Rate & Review** completed bookings
- **Manage** resources and bookings through role-based dashboards
- **Administer** users, approvals, and conflicts through an admin panel

## 🎯 Key Features

### Core Functionality
- ✅ User authentication (Sign up, Sign in, Sign out)
- ✅ Role-based access (Student, Staff, Admin)
- ✅ Resource CRUD operations with availability rules
- ✅ Advanced search and filtering
- ✅ Booking system with conflict detection
- ✅ Approval workflows (automatic & manual)
- ✅ Messaging between users
- ✅ Ratings and reviews
- ✅ Admin dashboard and management tools
- ✅ Responsive UI with Bootstrap 5

### Non-Functional Requirements
- ✅ Server-side validation and sanitization
- ✅ XSS and injection protection
- ✅ Bcrypt password hashing
- ✅ CSRF token protection
- ✅ Secure file uploads

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.10+ with Flask 2.3+ |
| **Database** | SQLite (development), PostgreSQL (production) |
| **Frontend** | Jinja2 templates + Bootstrap 5 |
| **Authentication** | Flask-Login + Bcrypt |
| **ORM** | SQLAlchemy |
| **Testing** | pytest |
| **Version Control** | Git & GitHub |

## 📁 Project Structure

```
AIDDFinalProject/
├── src/                           # Application source code
│   ├── controllers/               # Flask blueprints and routes
│   │   ├── __init__.py
│   │   ├── auth.py               # Authentication routes
│   │   ├── main.py               # Home and public routes
│   │   ├── resources.py          # Resource CRUD operations
│   │   ├── bookings.py           # Booking management
│   │   ├── messages.py           # Messaging system
│   │   ├── reviews.py            # Review submission
│   │   └── admin.py              # Admin panel routes
│   ├── models/                    # SQLAlchemy ORM classes
│   │   ├── __init__.py
│   │   ├── user.py               # User model with authentication
│   │   ├── resource.py           # Resource model
│   │   ├── booking.py            # Booking model
│   │   ├── message.py            # Message model
│   │   └── review.py             # Review model
│   ├── views/                     # Jinja2 HTML templates
│   │   ├── base.html             # Base template
│   │   ├── auth/                 # Authentication templates
│   │   ├── resources/            # Resource templates
│   │   ├── bookings/             # Booking templates
│   │   ├── admin/                # Admin dashboard templates
│   │   └── dashboard/            # User dashboard templates
│   ├── data_access/               # Data Access Layer (DAO pattern)
│   │   ├── __init__.py
│   │   ├── user_dao.py           # User CRUD operations
│   │   ├── resource_dao.py       # Resource CRUD operations
│   │   ├── booking_dao.py        # Booking CRUD operations
│   │   ├── message_dao.py        # Message CRUD operations
│   │   └── review_dao.py         # Review CRUD operations
│   ├── static/                    # Static assets
│   │   ├── css/                  # Stylesheets
│   │   │   └── style.css
│   │   ├── js/                   # JavaScript files
│   │   │   └── main.js
│   │   ├── images/               # Image assets
│   │   └── uploads/              # User-uploaded files (temp)
│   └── __init__.py
│
├── tests/                         # Test suite
│   ├── __init__.py
│   ├── test_auth.py              # Authentication tests
│   ├── test_resources.py         # Resource CRUD tests
│   ├── test_bookings.py          # Booking logic tests
│   ├── conftest.py               # Pytest fixtures and configuration
│   └── ai_eval/                  # AI feature validation tests
│       ├── __init__.py
│       └── test_resource_concierge.py  # AI assistant tests
│
├── docs/                          # Documentation (AI-First Context Pack)
│   ├── README.md                 # Documentation index
│   ├── DATABASE_SCHEMA.md        # ER diagram and schema details
│   ├── API_DOCUMENTATION.md      # Complete API reference
│   ├── DEPLOYMENT.md             # Production deployment guide
│   ├── TESTING.md                # Testing strategy and results
│   │
│   ├── context/                  # AI Context Pack - Grounds AI understanding
│   │   │
│   │   ├── APA/                  # Agility, Processes & Automation artifacts
│   │   │   ├── README.md         # Overview of APA materials
│   │   │   ├── process_flows.md  # Business process models (BPMN)
│   │   │   ├── acceptance_tests.csv   # Acceptance criteria
│   │   │   ├── backlog.csv       # Product backlog
│   │   │   └── sprint_plan.md    # Sprint planning and schedules
│   │   │
│   │   ├── DT/                   # Design Thinking artifacts (Personas, Journey Maps)
│   │   │   ├── README.md         # Overview of Design Thinking materials
│   │   │   ├── personas.md       # User personas (Student, Staff, Admin)
│   │   │   ├── user_journey_maps.md  # User journey and pain points
│   │   │   ├── wireframes.png    # UI/UX wireframes
│   │   │   └── usability_findings.md  # User testing results
│   │   │
│   │   ├── PM/                   # Product Management artifacts (PRD, OKRs)
│   │   │   ├── README.md         # Overview of PM materials
│   │   │   ├── PRD.md            # Product Requirements Document
│   │   │   ├── okrs.md           # Objectives & Key Results
│   │   │   ├── stakeholder_map.md    # Stakeholder analysis
│   │   │   └── success_metrics.md    # KPIs and success criteria
│   │   │
│   │   └── AI_INTEGRATION.md     # How AI understands and uses this context
│   │
│   └── shared/                    # Common materials (Personas, Glossary, OKRs)
│       ├── glossary.md           # Project terminology
│       ├── personas.md           # Master personas document
│       └── okrs.md               # High-level OKRs
│
├── .prompt/                       # AI Development Logs (Required)
│   ├── dev_notes.md              # Complete log of AI interactions and decisions
│   ├── golden_prompts.md         # High-impact prompts library for reuse
│   └── ai_collaboration.md       # Summary of AI involvement in project
│
├── config.py                      # Application configuration (dev, test, prod)
├── app.py                         # Flask application factory
├── requirements.txt               # Python dependencies
├── README.md                      # This file (Project documentation)
└── .gitignore                     # Git ignore rules
```

### � AI-First Folder Structure Explanation

The **AI-First Folder Structure** helps AI tools (GitHub Copilot, Cursor, Claude, etc.) understand your project's context and generate more accurate, relevant code:

#### `.prompt/` - AI Collaboration Logs
- **`dev_notes.md`** - Chronological log of all AI interactions, prompts used, and outcomes. Essential for:
  - Tracking decision rationale
  - Reproducibility and attribution
  - Academic integrity documentation
  - Understanding how AI shaped the design

- **`golden_prompts.md`** - Library of high-impact prompts that generated exceptional results. Enables:
  - Prompt reusability across similar tasks
  - Team knowledge sharing
  - Faster iteration on complex problems

#### `/docs/context/` - AI Context Pack
The context pack provides cross-course artifacts that ground AI understanding:

- **`APA/` (Agility, Processes & Automation)**
  - BPMN process flows for resource booking workflow
  - Acceptance test cases in CSV format
  - Product backlog prioritization
  - Sprint planning artifacts
  - *Used by AI for:* Understanding business processes, generating relevant test cases

- **`DT/` (Design Thinking)**
  - Personas (Student, Staff, Admin perspectives)
  - User journey maps showing pain points
  - Wireframes for UI/UX reference
  - Usability testing findings
  - *Used by AI for:* Generating context-aware UX improvements, understanding user needs

- **`PM/` (Product Management)**
  - Product Requirements Document (PRD)
  - Objectives & Key Results (OKRs)
  - Stakeholder analysis
  - Success metrics and KPIs
  - *Used by AI for:* Prioritizing features correctly, suggesting analytics implementations

#### `/docs/shared/` - Cross-Context Materials
- **`glossary.md`** - Project-specific terminology (e.g., "Resource", "Booking Status")
- **`personas.md`** - Master personas document referenced across all layers
- **`okrs.md`** - Organization OKRs to align feature development

#### Example: How AI Uses This Structure
When AI is asked "Should we add a waitlist feature?", it can:
1. Reference `/docs/context/PM/PRD.md` to see priority level
2. Check `/docs/context/DT/personas.md` to understand user needs
3. Review `/docs/context/APA/acceptance_tests.csv` for test scenarios
4. Generate more targeted, accurate code and documentation

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+ - [Download here](https://www.python.org/downloads/)

### Installation & Setup

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Initialize database with sample data
python -c "from app import create_app; from src.models import db; app = create_app(); app.app_context().push(); db.create_all(); print('Database initialized')"

# 4. Run the application
python app.py
```

### Access Application
- **URL:** http://localhost:5000
- **Sample Users:**
  - Admin: admin@example.com / admin123
  - Staff: staff@example.com / staff123  
  - Student: student@example.com / student123

### Quick Commands

| Command | Purpose |
|---------|---------|
| `python app.py` | Start development server |
| `pytest` | Run all tests |
| `pytest --cov=src` | Run tests with coverage |
| `deactivate` | Exit virtual environment |

### Troubleshooting

**ModuleNotFoundError:** Ensure virtual environment is activated  
**Address in use:** Change port in `app.py` from 5000 to 5001  
**Database errors:** Delete `campus_hub.db` and re-run database init  
**Windows execution policy:** Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

---

## 🗄️ Database Schema

The application uses the following core entities:

### Users
- User authentication with hashed passwords
- Roles: Student, Staff, Admin
- Profile information and department affiliation

### Resources
- Resource metadata (title, description, category, location)
- Availability rules and capacity
- Image storage and status lifecycle
- Owner tracking

### Bookings
- Calendar-based reservations with time validation
- Status workflow (pending → approved/rejected → completed/cancelled)
- Conflict detection for overlapping bookings
- Approval routing based on resource type

### Messages
- Threaded communication between users
- Associated with booking contexts

### Reviews
- Post-booking ratings (1-5 stars)
- Comments and feedback
- Aggregate rating calculations

## 📝 API Endpoints (Summary)

### Authentication
- `POST /auth/register` - Create new user account
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout

### Resources
- `GET /resources` - List/search resources
- `GET /resources/<id>` - Resource detail
- `POST /resources` - Create resource (auth required)
- `PUT /resources/<id>` - Update resource
- `DELETE /resources/<id>` - Delete resource

### Bookings
- `POST /bookings` - Request booking
- `GET /bookings/<id>` - Booking detail
- `PUT /bookings/<id>/approve` - Approve booking (staff/admin)
- `PUT /bookings/<id>/reject` - Reject booking

### Messages
- `POST /messages` - Send message
- `GET /messages` - List message threads

### Reviews
- `POST /reviews` - Submit review (post-booking)
- `GET /resources/<id>/reviews` - List resource reviews

### Admin
- `GET /admin/dashboard` - Admin dashboard
- `GET /admin/users` - User management
- `GET /admin/bookings` - Booking approvals
- `GET /admin/reports` - Usage statistics

## 🧪 Testing

Run the test suite:
```bash
pytest
```

Run tests with coverage:
```bash
pytest --cov=src
```

Run specific test file:
```bash
pytest tests/test_auth.py -v
```

## 🤖 AI-First Development

This project is built using **AI-First Development practices**, leveraging AI tools (GitHub Copilot, Cursor, Claude) for efficient, context-aware development while maintaining transparency, human oversight, and ethical standards.

### AI Integration Strategy

#### 1. AI-Assisted Development Workflow
- **Tools Used:** GitHub Copilot, Cursor AI, Claude AI
- **Approach:** AI assists with code generation, architecture design, testing, and documentation
- **Human Role:** All AI outputs reviewed, validated, and integrated with human judgment
- **Attribution:** All AI-contributed code clearly marked with comments

#### 2. Planned AI-Powered Features
The application will include context-aware AI functionality:

**Resource Concierge (Planned for Day 12-14)**
- **Purpose:** AI-powered assistant that helps users find campus resources
- **Functionality:**
  - Answer natural language questions about available resources
  - Suggest optimal resources based on user needs
  - Provide booking recommendations and conflict resolution
  - Search resources across categories, locations, and availability
- **Context Sources:**
  - Project personas from `/docs/context/DT/personas.md`
  - PRD requirements from `/docs/context/PM/PRD.md`
  - Live database queries for real-time resource availability
  - User journey insights from `/docs/context/DT/user_journey_maps.md`
- **Implementation:** Local LLM integration (Ollama) or API-based (if available)
- **Testing:** Dedicated test suite in `/tests/ai_eval/`

#### 3. Context Grounding for AI Tools
The `/docs/context/` folder provides a **Context Pack** that grounds AI understanding:

**AI Uses This To:**
- Understand user personas (Student, Staff, Admin perspectives)
- Prioritize features correctly (from PRD and OKRs)
- Generate appropriate test cases (from acceptance tests)
- Make design decisions aligned with project goals
- Create relevant documentation

**Example Prompt Flow:**
```
User: "Generate booking conflict detection logic"
         ↓
AI References:
  - /docs/context/APA/acceptance_tests.csv (test scenarios)
  - /docs/context/PM/PRD.md (business requirements)
  - /docs/context/DT/personas.md (user contexts)
         ↓
AI Generates: Context-aware, well-tested conflict detection code
```

### AI Development Documentation

#### `.prompt/dev_notes.md`
**Purpose:** Complete audit trail of AI interactions and decisions
**Contents:**
- Date and time of each AI interaction
- Prompt used and AI tool employed
- Outcome and code generated
- Human review notes
- Decision rationale
- Links to resulting code/commits

**Example Entry:**
```markdown
### AI Contribution: User Authentication System
- **Date:** November 10, 2025
- **Tool:** GitHub Copilot
- **Prompt:** "Create Flask-Login integration with bcrypt password hashing..."
- **Outcome:** Generated user.py model with auth methods
- **Review:** Verified bcrypt implementation, added custom validation
- **Commit:** abc1234...
```

#### `.prompt/golden_prompts.md`
**Purpose:** Library of high-impact prompts for reuse and team knowledge sharing
**Contents:**
- Prompt text
- Context (what problem it solved)
- Result quality rating (⭐⭐⭐⭐⭐)
- When to use it
- Lessons learned

**Example:**
```markdown
## Flask Application Factory with Configuration
**Reusability:** ⭐⭐⭐⭐⭐ - Applicable to any Flask project
**Use When:** Setting up new Flask applications
**Lesson Learned:** Clear separation of concerns enables better testing
```

### AI Collaboration Ethics & Transparency

#### Academic Integrity Standards
✅ **We Will:**
- Document all AI usage transparently in `.prompt/dev_notes.md`
- Review and validate all AI-generated code before integration
- Give credit/attribution to AI contributions
- Ensure code quality and test coverage
- Never submit unreviewed AI outputs

❌ **We Will NOT:**
- Submit unreviewed AI-generated code as final work
- Hide AI usage or fail to document interactions
- Accept fabricated or unverifiable outputs
- Include untested AI features in production

#### Ethical Considerations
1. **Accuracy:** AI-generated code verified for correctness before use
2. **Bias:** AI recommendations reviewed for fairness in user experiences
3. **Privacy:** No sensitive data used in prompts
4. **Attribution:** Clear marking of AI contributions
5. **Limitations:** AI acknowledged as tool, not replacement for human judgment

### Recommended AI Workflow

#### For Code Generation
```
1. Analyze requirement from context pack (/docs/context/)
2. Write detailed prompt with examples
3. Generate code with AI tool (Copilot/Cursor)
4. Review and test generated code
5. Document prompt and outcome in dev_notes.md
6. Commit with attribution comment
```

#### For Documentation
```
1. Draft outline manually
2. Use AI to expand sections
3. Verify factual accuracy
4. Review tone and clarity
5. Log in dev_notes.md
6. Submit with AI attribution
```

#### For Testing
```
1. Identify business requirements from /docs/context/
2. Use AI to generate test cases
3. Enhance with edge cases
4. Execute and validate
5. Document coverage in dev_notes.md
```

## 🔐 Security Features

- **Password Security:** Bcrypt hashing with salt
- **Session Security:** HTTP-only secure cookies
- **CSRF Protection:** Flask-WTF CSRF tokens
- **Input Validation:** Server-side validation on all endpoints
- **XSS Protection:** Template auto-escaping
- **SQL Injection Prevention:** SQLAlchemy parameterized queries
- **File Upload Security:** Type/size restrictions, safe storage
- **Role-Based Access Control:** User role enforcement

## 📚 Documentation Files

- **[DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md)** - Detailed ER diagram and schema
- **[API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)** - Complete API reference
- **[DEPLOYMENT.md](docs/DEPLOYMENT.md)** - Production deployment guide
- **[TESTING.md](tests/README.md)** - Testing strategy and setup

## 🎓 Learning Objectives

By completing this project, we demonstrate:
1. ✅ Relational database design with proper normalization
2. ✅ RESTful API development with Flask
3. ✅ User authentication and authorization
4. ✅ Responsive web UI development
5. ✅ Server-side validation and security hardening
6. ✅ Test-driven development practices
7. ✅ AI-first development workflows
8. ✅ Professional documentation and presentation

## 📋 Development Timeline

- **Days 1-3:** Planning, PRD, wireframes, repo setup ✅ COMPLETE
- **Days 4-6:** Database design, auth, user models 🔄 IN PROGRESS
- **Days 7-9:** Resource CRUD, search, filters
- **Days 10-12:** Booking, messaging, conflict detection
- **Days 13-14:** Frontend polish, accessibility
- **Day 15:** Testing & security
- **Day 16:** Documentation finalization
- **Day 17:** Deployment preparation
- **Day 18:** Final presentation

---

## ✅ Submission Checklist (Required Deliverables)

Before final submission on **November 15, 2025 (11:59 PM)**, ensure all items are complete:

### 📄 Documentation
- [ ] **README.md** - Setup/run instructions, folder structure, AI integration overview
- [ ] **Product Requirements Document (PRD)** - 1-2 pages with objectives, features, success metrics
- [ ] **Database Schema & ER Diagram** - Visual representation of all tables and relationships
- [ ] **API Documentation** - Request/response examples for all endpoints
- [ ] **Testing Documentation** - Test strategy, execution instructions, coverage results

### 🎨 Design Artifacts
- [ ] **Wireframes** - PNG/PDF of main screens (homepage, detail, dashboard, admin panel)
- [ ] **Design Thinking Materials** - Personas, user journey maps (in `/docs/context/DT/`)
- [ ] **Mockups** - (Optional) Interactive prototypes or high-fidelity designs

### 💻 Working Codebase
- [ ] **Fully Functional Flask Application** - All core features implemented and tested
- [ ] **requirements.txt** - All dependencies listed with versions
- [ ] **Database Initialization** - `flask init-db` and `flask seed-db` working
- [ ] **README Run Instructions** - Clear, step-by-step startup guide
- [ ] **.gitignore** - Proper ignore rules for Python/Flask projects
- [ ] **Git Repository** - Shared with instructor, clean commit history

### 🗄️ AI-First Folder Structure (Required)
- [ ] **`.prompt/dev_notes.md`** - Complete AI interaction log with:
  - [ ] Date/time of each interaction
  - [ ] Prompt used and AI tool employed
  - [ ] Outcome and code generated
  - [ ] Human review/validation notes
  - [ ] Decision rationale and lessons learned
  
- [ ] **`.prompt/golden_prompts.md`** - High-impact prompts with:
  - [ ] 3+ reusable prompts that generated excellent results
  - [ ] Quality ratings and when to use each
  - [ ] Example outcomes
  
- [ ] **`/docs/context/APA/`** - Agility & Processes artifacts:
  - [ ] BPMN or text process flows
  - [ ] Acceptance tests (CSV or document)
  - [ ] Product backlog
  - [ ] Sprint planning documentation
  
- [ ] **`/docs/context/DT/`** - Design Thinking artifacts:
  - [ ] User personas (Student, Staff, Admin)
  - [ ] User journey maps
  - [ ] Wireframes (PNG/PDF)
  - [ ] Usability findings or research notes
  
- [ ] **`/docs/context/PM/`** - Product Management artifacts:
  - [ ] Product Requirements Document
  - [ ] OKRs (Objectives & Key Results)
  - [ ] Stakeholder analysis
  - [ ] Success metrics/KPIs
  
- [ ] **`/docs/shared/`** - Shared materials:
  - [ ] Glossary of project terms
  - [ ] Master personas document
  - [ ] OKRs reference

### 🧪 Testing & Quality
- [ ] **Unit Tests** - At least 10+ tests covering:
  - [ ] User authentication and authorization
  - [ ] Booking conflict detection
  - [ ] Resource CRUD operations
  - [ ] Data validation
  
- [ ] **Data Access Layer Tests** - Verify CRUD operations independently
  
- [ ] **Integration Tests** - Register → Login → Protected route flow
  
- [ ] **Test Execution** - `pytest` runs successfully with output
  
- [ ] **Security Checks**:
  - [ ] SQL injection prevention (parameterized queries)
  - [ ] XSS protection (template escaping)
  - [ ] Password hashing (bcrypt verified)
  - [ ] CSRF tokens enabled

### 🤖 AI-First Development (Required)
- [ ] **AI Feature Implemented** - One of:
  - [ ] Resource Concierge (AI assistant)
  - [ ] AI Scheduler (booking optimization)
  - [ ] Auto-Summary Reporter (analytics)
  
- [ ] **AI Feature Testing** - Tests in `/tests/ai_eval/`
  
- [ ] **Context Grounding Example** - Demonstrate AI using `/docs/context/` materials
  
- [ ] **README AI Section** - Describe:
  - [ ] AI tools used
  - [ ] AI workflow
  - [ ] Ethical considerations
  - [ ] Attribution approach

### 🎤 Presentation Materials
- [ ] **Demo Script** - 10-minute walkthrough of key features
  
- [ ] **Slide Deck** - Max 7 slides including:
  - [ ] Project overview and objectives
  - [ ] Key features and architecture
  - [ ] Demo highlights
  - [ ] Lessons learned
  - [ ] Team reflection on AI-first development
  
- [ ] **Deployment Info** (Optional) - If deployed:
  - [ ] Heroku/AWS link
  - [ ] Production database setup notes

### 🔗 Final Submission
- [ ] **GitHub Repository** - Shared with instructor as collaborator
  
- [ ] **Canvas Submission** - Link to GitHub repo posted
  
- [ ] **Team Roles Documented** - Who did what (in README or separate file)
  
- [ ] **Reflection Notes** - 150-200 word summary of AI collaboration experience

---

## 🚀 How to Use This Checklist

1. **Print or Copy** this section into a project management tool
2. **Assign Ownership** - Each team member owns specific items
3. **Update Regularly** - Check off items as they're completed
4. **Reference Frequently** - Review daily during development
5. **Final Review** - 24 hours before deadline, verify all items complete

---

## 📧 Team Roles

| Role | Responsibilities |
|------|------------------|
| **Product Lead / PM** | PRD, prioritization, demo script, stakeholder communication |
| **Backend Engineer** | Database, API routes, auth, business logic, deployment |
| **Frontend Engineer / UX** | Wireframes, templates, responsive layout, validation |
| **Quality & DevOps** | Testing, CI configuration, security, documentation |

## 🤝 Contributing

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Commit your changes: `git commit -am 'Add your feature'`
3. Push to the branch: `git push origin feature/your-feature`
4. Submit a pull request with clear description

## 📄 License

This project is part of the AiDD 2025 Capstone and is for educational purposes.

## 👥 Team

Campus Resource Hub - AiDD 2025 Capstone Team

## 📞 Support

For issues, questions, or suggestions, please open an issue on GitHub or contact the team.

---

**Project Due:** November 15, 2025 (11:59 PM)

**Last Updated:** November 10, 2025
