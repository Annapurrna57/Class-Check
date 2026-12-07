# ClassCheck – Student Assignment Submission & Professor Verification System

An academic full-stack web application designed for colleges and universities to manage coursework assignments, enforce strict submission deadlines, protect student privacy, and streamline individual professor verification with real-time statistics.

---

## 1. Project Overview

**ClassCheck** provides an academic workflow platform with role-isolated portals for **Students** and **Professors**.

- **Professors** can publish subject-wise assignments targeting specific classes and sections, enforce strict deadlines in Indian Standard Time (IST), inspect submissions individually, verify assignments, and provide structured correction feedback.
- **Students** access only the assignments assigned to their class and section, submit work in supported formats (PDF, DOC, DOCX, PNG, JPG, JPEG), download their submitted files, and view live verification statuses and remarks.
- **Strict Data Isolation:** Students can never view other students' submissions, files, names, or verification statuses.
- **Server-Side Deadline Enforcement:** Submissions and resubmissions are validated against the server clock (IST) to prevent client-side bypass.
- **Real-Time Dynamic Statistics:** All dashboard metrics (Total Students, Submitted, Verified, Pending, Needs Correction, Not Submitted, Submission Percentage) are calculated dynamically from database records.

---

## 2. Technology Stack

- **Frontend:**
  - React 19 + Vite
  - JavaScript (ES Modules)
  - Tailwind CSS v3 (Custom academic palette: slate, indigo, blue, emerald, amber, rose)
  - Lucide React icons
- **Backend:**
  - Python 3.13 + Flask REST API
  - SQLAlchemy 2.0 ORM + SQLite
  - PyJWT for role-based authentication and secure session tokens
  - Werkzeug security for salted password hashing and filename sanitization
  - Timezone-aware datetime management (Asia/Kolkata / IST)
- **Storage:**
  - Secure server-side file repository (`backend/uploads/`) with protected non-public download routes.

---

## 3. System Architecture & Directory Structure

```
classcheck/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # Flask app factory, CORS, SPA static serving
│   │   ├── config.py            # App configuration & security settings
│   │   ├── database.py          # SQLAlchemy session and initialization
│   │   ├── models.py            # Relational database models (User, Student, Professor, Assignment, Submission)
│   │   ├── utils/
│   │   │   ├── auth.py          # JWT generation, verification, and role decorators
│   │   │   ├── files.py         # Secure upload handling, validation, and safe storage
│   │   │   └── timezone.py      # IST timezone conversion and deadline validation
│   │   └── routes/
│   │       ├── auth_routes.py   # Student & Professor authentication endpoints
│   │       ├── student_routes.py   # Student dashboard, submission, download
│   │       ├── professor_routes.py # Assignment creation, management, verification
│   │       └── common_routes.py    # Health check and class discovery
│   ├── uploads/                 # Secure storage for uploaded submissions (non-public)
│   ├── instance/                # SQLite database location (classcheck.db)
│   ├── app.py                   # Backend entry point
│   ├── seed.py                  # Database initialization and demo account seeding
│   ├── test_api.py              # Automated backend integration tests
│   └── requirements.txt         # Python dependencies
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.jsx       # Header with user role chip and logout
│   │   │   ├── Footer.jsx       # IST server clock and system metadata
│   │   │   ├── StatusBadge.jsx  # Color-coded status indicator
│   │   │   ├── StatsCard.jsx    # Metric card with pastel accents
│   │   │   ├── Modal.jsx        # Dialog component with backdrop blur
│   │   │   └── CreateAssignmentModal.jsx # Assignment creation & preview form
│   │   ├── pages/
│   │   │   ├── HomePage.jsx     # Minimal landing page with student/professor portal entry
│   │   │   ├── StudentLoginPage.jsx   # Student login with 1-click demo accounts
│   │   │   ├── ProfessorLoginPage.jsx # Faculty login with 1-click demo accounts
│   │   │   ├── StudentDashboard.jsx   # Subject coursework & submission interface
│   │   │   ├── ProfessorDashboard.jsx # Faculty overview & assignments listing
│   │   │   └── ProfessorAssignmentDetail.jsx # Student submission table & verification
│   │   ├── context/
│   │   │   └── AuthContext.jsx  # Auth state management
│   │   ├── services/
│   │   │   └── api.js           # REST API client
│   │   ├── App.jsx              # Main routing & application state
│   │   ├── main.jsx             # React entry point
│   │   └── index.css            # Tailwind directives
│   ├── package.json
│   ├── vite.config.js           # Vite dev server with /api proxy
│   └── tailwind.config.js       # Tailwind CSS theme
│
├── README.md
└── .gitignore
```

---

## 4. Setup & Installation Instructions

### Prerequisites
- **Python 3.10+** (tested on Python 3.13)
- **Node.js 18+** and **npm**

### Step 1: Install Backend Dependencies
Open a terminal in the project directory:
```bash
cd backend
pip install -r requirements.txt
```

### Step 2: Initialize & Seed Database
Initialize the database schema and populate demo accounts and sample coursework:
```bash
python seed.py
```

### Step 3: Install Frontend Dependencies
In a separate terminal or after moving into `frontend`:
```bash
cd ../frontend
npm install
```

---

## 5. Running the Application

### Option A: Development Mode (Recommended for testing and editing)

1. **Start the Flask Backend** (Port 5000):
   ```bash
   cd backend
   python app.py
   ```
   *The backend will start at `http://127.0.0.1:5000`.*

2. **Start the Vite Frontend** (Port 5173):
   ```bash
   cd frontend
   npm run dev
   ```
   *Open `http://localhost:5173` in your web browser. API requests are automatically proxied to the backend.*

---

### Option B: Standalone Production Mode (Single Command)

1. Build the frontend distribution:
   ```bash
   cd frontend
   npm run build
   ```
2. Start the Flask server:
   ```bash
   cd ../backend
   python app.py
   ```
3. Open `http://localhost:5000` directly in your browser. Flask serves both the compiled React frontend and the REST API from a single port!

---

## 6. Pre-Configured Demo Accounts

For quick presentation and evaluation, **1-click quick-fill buttons** are provided directly on both the Student and Professor login pages. Only one demo account per role is maintained and reused idempotently:

### Professor Account
| Role | Name | Username / Email | Password | Department |
| :--- | :--- | :--- | :--- | :--- |
| **Faculty** | Prof. Arvind Sharma | `prof.sharma` or `sharma@college.edu` | `Password@123` | Computer Science & Engineering |

### Student Account (Class: CSE-3A, Section: A)
| Roll Number | Student Name | Username | Password | Enrolled Subjects |
| :--- | :--- | :--- | :--- | :--- |
| **23CS01** | Rahul Verma | `23cs01` | `Password@123` | Data Structures & Algorithms, DBMS, Web Tech |

---

## 7. Key Features & Workflows

### 1. Landing Page
- Minimalist academic interface with ClassCheck logo, title, description, and direct access buttons for Student Login and Professor Login.

### 2. Student Portal
- **Dashboard Overview:** Displays student name, roll number, class, section, and enrolled subjects.
- **Coursework List:** Displays assignments strictly scoped to the student's class and section.
- **Upload & Resubmission:** Clean file selector displaying file name, format, and size. Allows resubmissions before deadline if not yet verified.
- **Strict Privacy:** Students never see other students' names, submissions, remarks, or files.
- **Deadline Lockout:** When the submission deadline passes, the upload button is disabled and the status automatically reflects "Submission Deadline Passed".

### 3. Professor Portal
- **Dashboard:** Faculty metrics overview, quick "Create Assignment" button, and class-wise cards.
- **Assignment Creation:** Validates title, subject, instructions, class, section, deadline date, and deadline time. Includes a **live preview modal** before publishing.
- **Submission Table:** Complete roster of students in the class/section showing submission status, file download link, and verification controls.
- **Verification Workflow:**
  - **Verify:** Instantly marks assignment as Verified, logs verification timestamp and professor identity, and updates student dashboard.
  - **Needs Correction:** Opens a feedback dialog for entering remarks. The remarks are saved and immediately visible to the student.
- **Real-Time Calculated Statistics:**
  - Total Students in class & section
  - Submitted count
  - Verified count
  - Pending Verification count
  - Not Submitted count
  - Needs Correction count
  - Submission percentage progress bar

---

## 8. Automated Integration Testing

Run the automated integration test suite to verify all backend security policies, deadline validations, and statistics calculations:
```bash
cd backend
python test_api.py
```
Test suite verifies:
1. Student authentication & JWT token issuance
2. Professor authentication & role verification
3. Student dashboard data isolation
4. Professor dashboard real-time statistics calculation
5. Strict server-side deadline enforcement
6. Professor verification workflow and dynamic recalculation
