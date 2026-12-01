# LiRa — Learner Information and Registration Assistant

**LiRa** is a full-stack **College Course Guidance & Registration Platform** built with **Java 21**, **Spring Boot 3.4.2**, and **Thymeleaf**. It helps students discover eligible college courses, take aptitude/interest assessments, compare historical admission cutoffs, manage required documents, submit course registrations, and interact with a server-side AI guidance assistant—while giving counsellors and administrators complete oversight.

---

## Table of Contents

1. [Key Features](#key-features)
2. [Tech Stack](#tech-stack)
3. [Architecture & Project Structure](#architecture--project-structure)
4. [Prerequisites](#prerequisites)
5. [Step-by-Step Installation & Setup](#step-by-step-installation--setup)
   - [Option A: Quick Local Run (H2 In-Memory Database)](#option-a-quick-local-run-h2-in-memory-database)
   - [Option B: Full Setup with Supabase PostgreSQL, Storage & Gemini AI](#option-b-full-setup-with-supabase-postgresql-storage--gemini-ai)
   - [Option C: Running with Docker](#option-c-running-with-docker)
6. [Step-by-Step Usage Guide](#step-by-step-usage-guide)
   - [Demo Accounts](#demo-accounts)
   - [1. Student Workflow](#1-student-workflow)
   - [2. Counsellor Workflow](#2-counsellor-workflow)
   - [3. Admin Workflow](#3-admin-workflow)
7. [API Documentation & Monitoring](#api-documentation--monitoring)
8. [Running Tests](#running-tests)
9. [Deployment](#deployment)

---

## Key Features

- **Role-Based Portals**: Dedicated dashboards and workflows for **Students**, **Counsellors**, and **Administrators** secured via Spring Security 6.
- **Deterministic Eligibility & Recommendation Engine**: Eligibility checks, assessment scoring, strength alignment, suitability ranking, and historical cutoff comparisons are computed deterministically in Java (`com.lira.strategy.*`).
- **Course Registration & Task Tracking**: Students can apply to courses, track application statuses, and complete registration checklists.
- **Cutoff Explorer & Comparison**: Compare student academic records against historical college cutoff datasets, with CSV import/export support for administrators.
- **Document Upload & Verification**: Secure upload and validation of academic documents (10MB max) stored either locally (`./uploads`) or in **Supabase Private Storage** with signed URLs.
- **Server-Side AI Assistant**: Integrated with the **Google Gemini API** (`gemini-2.5-flash`) exclusively from the Java backend (`GeminiAiAssistantClient`), featuring rate limiting, minimized context, and graceful deterministic fallback when no API key is configured.
- **Audit Logging**: Tracks key system, registration, and administrative events (`AuditService` & `AuditEvent`).

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Language** | Java 21 |
| **Framework** | Spring Boot 3.4.2 (Spring Web/MVC, Spring Security 6, Spring Data JPA, Spring Validation, Spring Actuator) |
| **Frontend / Templating** | Thymeleaf (`thymeleaf-extras-springsecurity6`), HTML5, CSS3 (`src/main/resources/static/css/lira.css`) — 100% server-side rendered |
| **Database (Local Dev)** | H2 In-Memory Database (PostgreSQL compatibility mode) |
| **Database (Production)** | PostgreSQL via Supabase (`org.postgresql:postgresql`) |
| **File Storage** | Local filesystem (`./uploads`) or Supabase Storage (`lira-private-documents`) |
| **AI Integration** | Google Gemini API (`gemini-2.5-flash`, `generativelanguage.googleapis.com/v1beta`) |
| **API Docs** | Springdoc OpenAPI / Swagger UI (`2.7.0`) |
| **CSV Processing** | Apache Commons CSV (`1.12.0`) |
| **Build & Packaging** | Apache Maven, Multi-stage Docker (`maven:3.9.9-eclipse-temurin-21` + `eclipse-temurin:21-jre-alpine`) |
| **Testing** | Spring Boot Starter Test (JUnit 5, MockMvc), Spring Security Test |

---

## Architecture & Project Structure

```text
LIRA/
├── .env.example                        # Environment variable template
├── DEPLOY.md                           # Cloud deployment & Netlify proxy guide
├── Dockerfile                          # Multi-stage Docker build for Java 21
├── pom.xml                             # Maven dependencies & Spring Boot 3.4.2 config
├── supabase/
│   └── schema.sql                      # PostgreSQL schema & Row Level Security (RLS) policies
├── netlify-deploy/                     # Static Netlify proxy configuration
└── src/
    ├── main/
    │   ├── java/com/lira/
    │   │   ├── LiraApplication.java    # Spring Boot entry point
    │   │   ├── audit/                  # Audit logging service
    │   │   ├── config/                 # DataSeeder (seeds demo accounts & sample data)
    │   │   ├── controller/             # Public, Student, Counsellor, Admin & API v1 controllers
    │   │   ├── dto/                    # Request/Response DTOs
    │   │   ├── entity/                 # JPA entities (User, Student, Course, College, CutoffRecord, etc.)
    │   │   ├── enums/                  # Domain enums (UserRole, RegistrationStatus, EligibilityStatus, etc.)
    │   │   ├── exception/              # Custom domain exceptions & GlobalExceptionHandler
    │   │   ├── repository/             # Spring Data JPA repositories
    │   │   ├── security/               # SecurityConfig & LiraUserDetailsService
    │   │   ├── service/                # Business logic (auth, student, assessment, cutoff, document, recommendation, registration, ai)
    │   │   └── strategy/               # Strategy implementations (scoring, eligibility, recommendations, file validation, Gemini & storage clients)
    │   └── resources/
    │       ├── application.yml         # Default configuration (H2 + local storage)
    │       ├── application-supabase.yml# Supabase PostgreSQL + Supabase Storage profile
    │       ├── static/css/lira.css     # Application stylesheet
    │       └── templates/              # Thymeleaf HTML views
    │           ├── public/             # index, about, how-it-works, help, login, register
    │           ├── student/            # dashboard, profile, academics, assessment, results, strengths, recommendations, colleges, cutoffs, compare, shortlist, documents, registrations, assistant, settings
    │           ├── counsellor/         # dashboard
    │           ├── admin/              # overview, domains, colleges, courses, cutoffs, assessments, students, registrations, audit, settings
    │           └── fragments/          # Shared layout fragments
    └── test/java/com/lira/
        ├── LiraUnitTests.java          # Unit tests
        └── LiraIntegrationTests.java   # Integration tests
```

---

## Prerequisites

- **Java Development Kit (JDK) 21** or higher
- **Apache Maven 3.9+**
- *(Optional)* **Supabase** account/project (for PostgreSQL + private document storage)
- *(Optional)* **Google Gemini API Key** (for live AI assistant responses; falls back to deterministic guidance if omitted)
- *(Optional)* **Docker** (for containerized execution)

---

## Step-by-Step Installation & Setup

### Option A: Quick Local Run (H2 In-Memory Database)

This is the fastest way to run LiRa locally with zero external dependencies. Uploaded documents are stored in `./uploads` and sample users/data are seeded automatically on startup.

1. **Clone or open the project directory**:
   ```bash
   cd LIRA
   ```
2. **Run the application with Maven**:
   ```bash
   mvn spring-boot:run
   ```
3. **Open the application in your browser**:
   Navigate to `http://localhost:8080`.

---

### Option B: Full Setup with Supabase PostgreSQL, Storage & Gemini AI

1. **Set up the Supabase Database**:
   - Create a new project in [Supabase](https://supabase.com/).
   - Open the **SQL Editor** in your Supabase dashboard and execute the contents of [`supabase/schema.sql`](supabase/schema.sql) to create all tables and Row Level Security (RLS) policies.
   - Create a private storage bucket named `lira-private-documents` in **Supabase Storage**.

2. **Configure Environment Variables**:
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Fill in your credentials in `.env`:
     ```properties
     SPRING_PROFILES_ACTIVE=supabase

     SUPABASE_DB_URL=jdbc:postgresql://db.YOUR_PROJECT_REF.supabase.co:5432/postgres?sslmode=require
     SUPABASE_DB_USER=postgres
     SUPABASE_DB_PASSWORD=YOUR_SUPABASE_DB_PASSWORD

     SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
     SUPABASE_SERVICE_ROLE_KEY=YOUR_SUPABASE_SERVICE_ROLE_KEY
     SUPABASE_STORAGE_BUCKET=lira-private-documents

     GEMINI_API_KEY=YOUR_GEMINI_API_KEY
     GEMINI_MODEL=gemini-2.5-flash

     LIRA_LOCAL_STORAGE_DIR=./uploads
     ```
   > **Security Note**: Never commit `.env` or expose `SUPABASE_SERVICE_ROLE_KEY` / `GEMINI_API_KEY` to client-side code.

3. **Run with the `supabase` profile**:
   ```bash
   mvn spring-boot:run -Dspring-boot.run.profiles=supabase
   ```
4. **Access the app** at `http://localhost:8080`.

---

### Option C: Running with Docker

1. **Build the Docker image**:
   ```bash
   docker build -t lira-app .
   ```
2. **Run the container**:
   - Local H2 mode:
     ```bash
     docker run -p 8080:8080 lira-app
     ```
   - Supabase + Gemini mode (using your `.env` file):
     ```bash
     docker run -p 8080:8080 --env-file .env lira-app
     ```

---

## Step-by-Step Usage Guide

### Demo Accounts

When the database is empty, `DataSeeder` automatically creates the following demo accounts:

| Role | Email | Password | Landing Route |
| :--- | :--- | :--- | :--- |
| **Student** | `student@lira.edu` | `Student@123` | `/student/dashboard` |
| **Counsellor** | `counsellor@lira.edu` | `Counsellor@123` | `/counsellor/dashboard` |
| **Admin** | `admin@lira.edu` | `Admin@123` | `/admin/overview` |

---

### 1. Student Workflow

1. **Register or Log In**:
   - Go to `http://localhost:8080/register` to create a new student account, or log in at `http://localhost:8080/login` using the demo student credentials.
2. **Complete Profile & Academic Records**:
   - Open **Profile** (`/student/profile`) to fill in personal and preference details.
   - Open **Academics** (`/student/academics`) to enter your grading scale, overall scores, and individual subject marks.
3. **Upload Supporting Documents**:
   - Go to **Documents** (`/student/documents`) to upload transcripts, mark sheets, or ID documents (up to 10MB per file).
4. **Take an Assessment**:
   - Visit **Assessment** (`/student/assessment`), start an available assessment, answer the questions, and submit.
   - View your scored breakdown under **Results** (`/student/results`) and **Strengths** (`/student/strengths`).
5. **Explore Recommendations, Colleges & Cutoffs**:
   - Check **Recommendations** (`/student/recommendations`) to see courses ranked deterministically by eligibility and strength alignment.
   - Browse **Colleges** (`/student/colleges`) and **Cutoffs** (`/student/cutoffs`) to inspect historical admission cutoffs.
   - Use **Compare** (`/student/compare`) to evaluate options side by side and save favorites to your **Shortlist** (`/student/shortlist`).
6. **Register for Courses**:
   - Go to **Registrations** (`/student/registrations`) to submit course registration applications and track their approval status and required registration tasks.
7. **Consult the AI Assistant**:
   - Open **Assistant** (`/student/assistant`) to ask questions about courses, eligibility, or your assessment results.

---

### 2. Counsellor Workflow

1. **Log In**:
   - Sign in at `http://localhost:8080/login` with `counsellor@lira.edu` / `Counsellor@123`.
2. **Review Students & Applications**:
   - From the **Counsellor Dashboard** (`/counsellor/dashboard`), review student profiles, academic eligibility, assessment outcomes, and active course registrations to provide guidance.

---

### 3. Admin Workflow

1. **Log In**:
   - Sign in at `http://localhost:8080/login` with `admin@lira.edu` / `Admin@123`.
2. **System Overview**:
   - Start at **Admin Overview** (`/admin/overview`) for platform-wide metrics.
3. **Manage Academic Catalog**:
   - **Domains** (`/admin/domains`): Create and organize academic domains/streams.
   - **Colleges** (`/admin/colleges`): Add and update participating institutions.
   - **Courses** (`/admin/courses`): Define courses, seat capacities, and eligibility criteria.
4. **Manage Cutoffs & Assessments**:
   - **Cutoffs** (`/admin/cutoffs`): Import historical cutoff datasets via CSV (`commons-csv`) or manage existing cutoff records.
   - **Assessments** (`/admin/assessments`): Configure assessments and questions.
5. **Manage Students, Registrations & Compliance**:
   - **Students** (`/admin/students`): View and manage student accounts and document verifications.
   - **Registrations** (`/admin/registrations`): Review, approve, or update course registration applications.
   - **Audit Logs** (`/admin/audit`): Inspect recorded security and domain audit events.
   - **Settings** (`/admin/settings`): Manage platform settings.

---

## API Documentation & Monitoring

- **Swagger UI**: `http://localhost:8080/swagger-ui.html`
- **OpenAPI JSON**: `http://localhost:8080/api-docs`
- **Health Check**: `http://localhost:8080/actuator/health`
- **REST API Base Path**: `/api/v1/**` (requires authentication; `/api/v1/admin/**` requires `ROLE_ADMIN`)

---

## Running Tests

Execute the unit and integration test suites with Maven:

```bash
mvn test
```

Test suites located in `src/test/java/com/lira/`:
- `LiraUnitTests.java`
- `LiraIntegrationTests.java`

---

## Deployment

For production deployment instructions—including deploying the Java container to Render, Railway, or Google Cloud Run and optionally placing Netlify in front as a CDN/proxy—see [`DEPLOY.md`](DEPLOY.md).
