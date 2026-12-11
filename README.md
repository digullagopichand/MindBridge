<div align="center">

<img src="assets/mindbridge-logo.png" alt="MindBridge logo" width="230"/>

# MindBridge
### AI-Powered University Student Wellbeing Triage & Support Platform

**Connecting Students to the Right Support, at the Right Time.**

![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-Build_Tool-646CFF?logo=vite&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-Language-3178C6?logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-Styling-06B6D4?logo=tailwindcss&logoColor=white)
![Python](https://img.shields.io/badge/Python-Backend-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white)

</div>

---

## Overview

MindBridge is a university student support platform that helps students find the appropriate campus support service, submit a support request, connect with department staff, schedule appointments, track progress, and request follow-ups.

MindBridge uses AI-assisted/rule-assisted triage to help navigate requests to relevant support services. It is a support-navigation tool, not a diagnostic system. Human staff remain responsible for reviewing and handling requests.

> **Demo notice:** This repository/project is configured with demonstration accounts and sample campus services. Demo information must not be presented as real university integrations or real clinical services.

## Key Features

- Student registration/login and role-based access.
- Support request submission and status tracking.
- Support Service Navigator to guide students to suitable services.
- Department-wise routing across 11 configured support departments.
- Shared Staff Portal with department-specific permissions.
- Staff request handling, appointment scheduling, session completion, and follow-ups.
- Campus Support Directory showing verified demo providers.
- Optional wellbeing check-ins, goals, self-care activities, and rewards.
- Admin staff management, including account creation, editing, deactivation/reactivation, and password reset.
- Confidential staff notes and department access restrictions.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, TypeScript |
| UI styling | Tailwind CSS |
| Backend | Python, FastAPI |
| ORM / data access | SQLAlchemy |
| Validation | Pydantic |
| Database | SQLite for the demo |
| Authentication | JWT-based authentication |
| Password security | Bcrypt password hashing |
| Testing | Pytest |

### Technology logos

<p>
  <img alt="React" height="42" src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/react/react-original.svg"/>
  <img alt="Vite" height="42" src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/vitejs/vitejs-original.svg"/>
  <img alt="TypeScript" height="42" src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/typescript/typescript-original.svg"/>
  <img alt="Tailwind CSS" height="42" src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/tailwindcss/tailwindcss-original.svg"/>
  <img alt="Python" height="42" src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg"/>
  <img alt="FastAPI" height="42" src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/fastapi/fastapi-original.svg"/>
  <img alt="SQLite" height="42" src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/sqlite/sqlite-original.svg"/>
</p>

## Application Screenshots

### Student Dashboard

The student dashboard provides an overview of support requests, current request progress, reminders, wellbeing tools, and reward points.

![Student Dashboard](assets/student-dashboard.webp)

### Campus Support Directory

Students can browse active support providers and their department/service information.

![Campus Support Directory](assets/campus-support-directory.webp)

### Support Service Navigator

The navigator helps students identify an appropriate university support service and connect with a human staff member.

![Support Service Navigator](assets/support-service-navigator.webp)

### Student Appointments

Students can review their appointment schedule and appointment status.

![Student Appointments](assets/student-appointments.webp)

## Configured Support Departments

MindBridge includes the following 11 demo support departments:

| # | Department | Staff role |
|---:|---|---|
| 1 | Counselling & Mental Wellbeing Cell | `COUNSELLOR` |
| 2 | Academic Mentoring Cell | `ACADEMIC_COORDINATOR` |
| 3 | Student Welfare Department | `WELFARE_OFFICER` |
| 4 | Career Guidance & Placement Cell | `CAREER_ADVISOR` |
| 5 | Financial Assistance Cell | `FINANCIAL_ASSISTANCE_OFFICER` |
| 6 | Hostel & Accommodation Office | `HOSTEL_WARDEN` |
| 7 | Anti-Ragging Cell | `ANTI_RAGGING_OFFICER` |
| 8 | Internal Complaints Committee | `COMMITTEE_OFFICER` |
| 9 | Equal Opportunity & Accessibility Cell | `ACCESSIBILITY_COORDINATOR` |
| 10 | Campus Health Centre | `HEALTH_CENTRE_STAFF` |
| 11 | Peer Support & Mentoring Network | `PEER_SUPPORT_COORDINATOR` |

The Anti-Ragging Cell and Internal Complaints Committee share the `safety_protection` triage key, but are intended to remain separate departments with restricted access.

## Demo Login Credentials

**All accounts listed here are DEMO accounts.** The nine newly provisioned staff accounts use temporary passwords and require a password change at first login.

| Account / Department | Login email | Initial password |
|---|---|---|
| Admin | `admin.demo@mindbridge.edu` | `DemoAdmin123!` |
| Student 1 | `student1.demo@mindbridge.edu` | `DemoStudent123!` |
| Student 2 | `student2.demo@mindbridge.edu` | `DemoStudent123!` |
| Counsellor | `counsellor.demo@mindbridge.edu` | `DemoStaff123!` |
| Academic Coordinator | `academics.demo@mindbridge.edu` | `Vki6VYGOe&4Sm^` |
| Student Welfare Officer | `welfare.demo@mindbridge.edu` | `DemoStaff123!` |
| Career Advisor | `careers.demo@mindbridge.edu` | `5*a5%NXfk$Z3wj` |
| Financial Assistance Officer | `finaid.demo@mindbridge.edu` | `7k%Zdj!8@QxuWw` |
| Hostel Warden | `hostel.demo@mindbridge.edu` | `ty0WW*#*90wJF&` |
| Anti-Ragging Officer | `antiragging.demo@mindbridge.edu` | `2*YmeugV!nn&V2` |
| ICC Committee Officer | `icc.demo@mindbridge.edu` | `@O#&0gV%aBw4*O` |
| Accessibility Coordinator | `accessibility.demo@mindbridge.edu` | `2AnX%78nR*OP&a` |
| Health Centre Staff | `health.demo@mindbridge.edu` | `!HbQN*sqK0eY2$` |
| Peer Support Coordinator | `peers.demo@mindbridge.edu` | `kPXZTB!*6!fFD9` |

**Login page:** `http://localhost:5173/login`

**Password note:** Change temporary staff passwords immediately after first login. Existing demo account passwords are shown as configured in the supplied seed/implementation report. If a password was changed in the local database, use the current password or reset it through Admin.

**Security note:** These credentials are included because this is a demo README. Remove them before publishing a public repository or deploying outside a controlled demo environment. Never commit real user credentials, production secrets, or `.env` files.

## Prerequisites

Install the following:

- Python 3.10+ (use the version required by the backend project configuration).
- Node.js and npm.
- Git (optional).

## Run Locally on Windows

Open two terminals in the project root.

### 1. Backend

```powershell
cd backend

# Create a virtual environment (first time only)
python -m venv .venv

# Activate it
.\.venv\Scripts\Activate.ps1

# Install backend dependencies
pip install -r requirements.txt

# Start FastAPI
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

If the project already has its virtual environment, activate it rather than creating another one.

Backend API documentation (when the server is running):

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

### 2. Frontend

In a second terminal:

```powershell
cd frontend

# Install frontend dependencies (first time only)
npm install

# Start Vite development server
npm run dev
```

Open the local URL printed by Vite, normally:

```text
http://localhost:5173
```

Login page:

```text
http://localhost:5173/login
```

### 3. Run Backend Tests

From the `backend` directory:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 4. Build the Frontend

From the `frontend` directory:

```powershell
npm run build
```

## Typical Demo Flow

1. Log in as a demo student.
2. Open **Request Support** and submit a sample concern.
3. Review the suggested support category and department.
4. Submit the request and open **Support Requests** to track it.
5. Log out and sign in using the matching department staff demo account.
6. Open the Staff Portal and review the department request.
7. Accept the request, arrange an appointment, and update the request/session status.
8. Return to the student account to review appointment and request progress.
9. Log in as Admin and open **Staff & Providers** to manage demo staff accounts.

Use fictional/demo scenarios only. Do not enter real sensitive complaints or medical information into a demo environment.

## Project Structure

```text
MindBridge/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── services/
│   │   └── ...
│   ├── tests/
│   ├── requirements.txt
│   └── mindbridge.db
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── ...
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

The exact folder layout may differ slightly depending on the current project version.

## Important Notes

- The local SQLite database is intended for the demo/MVP.
- Do not delete or overwrite `backend/mindbridge.db` if you need to preserve existing demo users, requests, appointments, or test data.
- Do not commit `.env`, access tokens, real passwords, or production database files.
- AI-assisted triage is for navigation and categorization; it does not diagnose conditions or replace qualified staff.
- Department access must remain restricted to the appropriate staff role and assigned department.

## Team

**Team Spark – MindBridge**

- Bayreddy Adithya — `247R1A0506`
- Jadi Vivek Satya Siddhartha — `247R1A0522`
- Narramula Shiva — `247R1A0541`
- Gopichand Digulla — `247R1A0519`

---

<div align="center">

**MindBridge — Connecting Students to the Right Support, at the Right Time.**

</div>
