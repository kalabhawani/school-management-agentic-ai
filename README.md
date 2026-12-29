# School Management & Learning Platform — Agentic AI

A learning-focused, full-stack school / coaching-institute management platform built around a practical idea: **combine a real education-management application with an Agentic AI-assisted software engineering workflow**.

The project is being developed as a reusable foundation for coaching academies such as Anushka Academy. It covers the day-to-day workflows of administrators, faculty, reviewers and students, while also exploring how multiple AI agents can plan, validate and safely assist with software changes.

> **Project status:** Active development. Features and APIs evolve as the application is built. This repository is intended for learning and experimentation; review the current code and configuration before using it in production.

---

## 1. What are we building?

There are two connected parts to this project.

### A. The School / Coaching Management Application

A platform to manage an academy's learning catalogue, faculty, course content and student access.

The current domain terminology is:

- **Exam** — the parent catalogue/category, for example RAS Exam, UPSC Exam or Bank Exam.
- **Course** — a student-facing offering under an exam, for example RAS Prelims or RAS Mains.
- **Faculty** — instructors who manage their profiles and learning material.
- **Reviewer** — a role that reviews submitted learning material before it is made available.
- **Student** — a learner who can browse and access available courses and learning content.

The application is being shaped around role-specific experiences:

| Role | Main responsibility |
|---|---|
| Super Admin / Admin | Manage the academy catalogue, faculty and platform content |
| Faculty | Maintain faculty information and submit course learning material |
| Reviewer | Review pending material and approve or reject submissions |
| Student | Browse courses and access permitted learning content |

The backend contains API modules for authentication, admin operations, faculty workflows, reviewer workflows and student course access. The frontend is a Next.js application.

### B. The Agentic AI Software Engineering Workflow

This repository also explores an agent-based approach to software development. Instead of asking one AI model to make every decision and directly modify a project, responsibilities are separated:

1. **Product Agent** — translates a request into product requirements.
2. **Frontend Agent** — prepares the frontend implementation plan.
3. **Backend Agent** — prepares the backend implementation plan.
4. **Validation Agent** — checks the plans for completeness, consistency and risks.
5. **Master Orchestrator** — coordinates agents, routes revisions and combines the result.
6. **Coding Agent** — prepares implementation changes within its defined scope.
7. **Execution Engine** — applies authorized file changes with safeguards.
8. **Approval Gate** — records and verifies human authorization before sensitive implementation actions.

The guiding principle is:

> **The Master Agent makes decisions and delegates work. Specialist agents perform assigned work. The Execution Engine controls file changes. QA verifies the result. Humans authorize sensitive actions.**

The workflow is designed with explicit boundaries between planning, validation, approval and execution. A successful AI-generated plan is not, by itself, permission to change files or deploy software.

---

## 2. Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| Next.js 16 | React framework for the web application |
| React 19 | Component-based user interface |
| TypeScript | Type safety for frontend code |
| Tailwind CSS 4 | Utility-first styling |
| ESLint | Frontend linting and code-quality checks |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend application and agent orchestration |
| FastAPI | REST API framework |
| Uvicorn | ASGI development / application server |
| Pydantic | Request, response and structured-data validation |
| SQLAlchemy 2 | ORM and database access |
| Alembic | Database schema migrations |
| psycopg | PostgreSQL database driver |
| PyJWT | JWT token handling |
| pwdlib with Argon2 | Password hashing |
| HTTPX | HTTP client functionality |

### Database and local infrastructure

| Technology | Purpose |
|---|---|
| PostgreSQL 17 | Main application database |
| Docker Compose | Local PostgreSQL development environment |
| SQLite | Local persistence for the AI approval workflow |
| Alembic | Version-controlled database migrations |

### Agentic AI

| Technology | Purpose |
|---|---|
| LangGraph | Multi-agent workflow orchestration and conditional routing |
| Ollama | Local LLM runtime |
| Qwen3 (local model) | Local language model used during development |
| Pydantic schemas | Structured agent outputs and validation |
| Pytest | Automated tests for agent and backend behavior |

The local-model approach is intended to make experimentation possible without depending on paid hosted AI APIs. Model choice and hardware requirements can be adjusted in the local environment.

---

## 3. High-Level Architecture

```text
                         USERS
          Admin | Faculty | Reviewer | Student
                           |
                           v
                Next.js Web Application
                 Next.js 16 + React 19
                           |
                       REST API
                           |
                           v
                  FastAPI Backend
                           |
          +----------------+----------------+
          |                |                |
          v                v                v
      Authentication   Academy APIs    Agent API
          |                |                |
          |                v                v
          |           SQLAlchemy       LangGraph
          |                |                |
          v                v         +------+------+
      PostgreSQL       PostgreSQL    |             |
                                    Specialist   Validation
                                      Agents       Agent
                                                    |
                                                    v
                                               Approval Gate
                                                    |
                                                    v
                                              Execution Engine
                                                    |
                                                    v
                                             Controlled Changes
```

The education application and the agentic development workflow are related but distinct concerns. The academy's business data is stored in PostgreSQL. The approval workflow currently has its own local SQLite persistence.

---

## 4. Application Areas

### Authentication and access

The backend includes separate authentication/security modules for application roles, including admin, faculty, reviewer and student flows. Authentication uses password hashing and token-based mechanisms.

Security-related implementation choices include:

- Password hashing rather than storing plain-text passwords.
- Short-lived access tokens and refresh-token handling.
- HttpOnly refresh-cookie approach for browser authentication.
- Role-specific API/security modules.
- Environment-based configuration for secrets and connection details.

Never commit real credentials, production secrets or populated `.env` files.

### Academy catalogue and course management

The catalogue distinguishes the parent exam from the courses offered under it. This supports categories such as:

- RAS Exam
- UPSC Exam
- Bank Exam

And courses such as:

- RAS Prelims
- RAS Mains

The terminology is being aligned across the database, backend and frontend while preserving existing records and relationships through migrations.

### Faculty and learning material

Faculty-related API modules support faculty profiles, assignments, course access and learning-material workflows. The intended workflow allows faculty to submit learning resources such as documents and videos for review.

### Review workflow

Reviewer APIs and frontend reviewer components support a review process for submitted material. The purpose is to keep content moderation separate from faculty submission and student consumption.

### Student course access

Student authentication and course APIs provide the foundation for students to discover and access courses. Purchase/access functionality is represented in the backend data model and API layer and is continuing to evolve.

---

## 5. Agent Workflow in More Detail

The agentic engineering workflow is designed as a controlled pipeline:

```text
User Request
    |
    v
Product Agent
    |
    v
Frontend Agent
    |
    v
Backend Agent
    |
    v
Validation Agent
    |
    +---- Needs revision? ---- Yes ----> Revise plans (bounded rounds)
    |                                      |
    |                                      +----> Validate again
    |
    No / final verdict
    |
    v
Human review and approval
    |
    v
Coding Agent
    |
    v
Execution Engine
    |
    v
QA / tests / human verification
```

### Validation and revision

The orchestrator uses structured validation results and deterministic plan checks. The workflow supports bounded revision rounds so that agents cannot loop indefinitely. High-priority findings can require revision, while blocked results stop the workflow.

### Human approval

The Approval Gate is designed to:

- Create an approval record for a proposed implementation.
- Associate approval with hashes of the plan and implementation payload.
- Track approval status and audit events.
- Enforce an approval expiry window.
- Reject modified plans or payloads that do not match what was approved.
- Prevent an approval from being reused after it has been consumed.

### Controlled execution

The Execution Engine is responsible for applying approved file changes. Its safeguards include protected paths, file-size limits, backups, integrity checks and rollback support. The intention is to keep filesystem changes out of the hands of an unconstrained planning agent.

These components are an evolving engineering project. Read the implementation and tests to understand the exact behavior available on the current branch.

---

## 6. Repository Structure

The main folders are organized approximately as follows:

```text
school-management-agentic-ai/
|
+-- backend/
|   +-- app/
|   |   +-- agents/          # Agent roles, orchestration, approval and execution
|   |   +-- api/             # FastAPI route modules
|   |   +-- core/            # Security and shared backend logic
|   |   +-- database/        # Database connection and SQLAlchemy models
|   |   +-- llm/             # Local LLM integration
|   |   +-- schemas/         # Pydantic schemas
|   |   +-- main.py           # FastAPI application entry point
|   +-- alembic/              # Database migrations
|   +-- tests/                # Backend and agent tests
|   +-- requirements.txt
|
+-- frontend/
|   +-- src/
|   |   +-- app/              # Next.js routes and pages
|   |   +-- components/       # Reusable UI and role-specific components
|   |   +-- services/         # Frontend API/service layer
|   |   +-- lib/              # Shared utilities and API integration
|   +-- package.json
|
+-- docker-compose.yml        # Local PostgreSQL service
+-- README.md                 # Project overview and learning guide
+-- README-LOCAL-SETUP.md     # Additional local setup / migration notes
```

Exact files may change as the project grows. Explore `backend/app/api`, `backend/app/agents` and `frontend/src` for the current implementation.

---

## 7. Running the Project Locally

The following is a development-oriented starting point. Check `README-LOCAL-SETUP.md` and the current environment configuration for repository-specific details before running migrations.

### Prerequisites

- Git
- Python (use the version supported by the current backend dependencies)
- Node.js and npm
- Docker Desktop
- PostgreSQL is provided through Docker Compose
- Ollama and a locally available model if you want to experiment with the AI-agent features

### 1. Clone the repository

```bash
git clone https://github.com/kalabhawani/school-management-agentic-ai.git
cd school-management-agentic-ai
```

### 2. Start PostgreSQL

```bash
docker compose up -d postgres
docker compose ps
```

The Compose configuration creates a local PostgreSQL 17 service. Its development credentials are for local use only; replace them for any shared or production environment.

### 3. Configure and start the backend

```bash
cd backend

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

Create the backend environment file using the variable names expected by `backend/app/config.py`. Do not copy production secrets into source control.

Inspect the migration state before applying migrations:

```bash
alembic current
alembic heads
alembic history
```

Only apply migrations after confirming the target database and taking a backup:

```bash
alembic upgrade head
```

Start the API:

```bash
uvicorn app.main:app --reload
```

The API is commonly available at `http://localhost:8000`. FastAPI's interactive documentation is normally available at `http://localhost:8000/docs`.

### 4. Configure and start the frontend

Open another terminal:

```bash
cd frontend
npm install
```

Create `.env.local` with the API base URL expected by the frontend:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Start Next.js:

```bash
npm run dev
```

The frontend is commonly available at `http://localhost:3000`.

### 5. Run backend tests

From the `backend` directory, with the virtual environment activated:

```bash
pytest -v
```

### 6. Run frontend checks

From the `frontend` directory:

```bash
npm run lint
npm run build
```

---

## 8. Learning Path for Developers

If you are exploring this repository to learn, the following order is recommended.

1. **Understand the product domain** — inspect the database models and API modules for exams, courses, faculty, materials and students.
2. **Follow one API request** — trace a frontend service call to its FastAPI route, schema, database model and response.
3. **Understand authentication** — study the role-specific security modules and token handling.
4. **Explore database migrations** — learn how Alembic changes an existing schema without discarding application data.
5. **Explore the agent roles** — start with `product_agent.py`, `frontend_agent.py`, `backend_agent.py` and `validation_agent.py`.
6. **Trace orchestration** — read `orchestrator.py` to understand LangGraph state, nodes, edges and revision routing.
7. **Study approval controls** — read `approval_gate.py` and its tests to understand authorization, expiry, hashes and audit history.
8. **Study safe file execution** — inspect `coding_agent.py` and `execution_engine.py` to understand scope restrictions, backups and rollback.
9. **Run the tests** — use the test suite as executable documentation for expected behavior.

### Suggested topics to learn

- Full-stack development with Next.js, React and TypeScript
- REST API development with FastAPI and Pydantic
- Relational database design with PostgreSQL and SQLAlchemy
- Schema evolution with Alembic
- Authentication, authorization and secure token handling
- Multi-agent systems and stateful orchestration with LangGraph
- Local LLM development with Ollama
- Structured outputs and deterministic validation
- Human-in-the-loop approval patterns
- Safe code execution, test automation and rollback strategies

---

## 9. Design Principles

The project is guided by the following principles:

1. **Separation of responsibilities** — product planning, specialist planning, validation, approval and execution are distinct stages.
2. **Human authorization for sensitive actions** — AI output must not silently authorize important changes.
3. **Least privilege and bounded scope** — agents should only operate within their assigned responsibilities.
4. **Deterministic checks alongside AI** — important constraints should be enforced in code, not left only to model judgment.
5. **Traceability** — approvals and significant workflow events should be auditable.
6. **Data preservation** — database terminology and schema changes should preserve existing records and relationships.
7. **Test-driven confidence** — tests should verify both successful workflows and rejected/unsafe operations.
8. **Local-first AI experimentation** — use local models where practical to make learning accessible without requiring paid AI API usage.

---

## 10. Current Scope and Future Direction

The repository is under active development. The broader direction includes:

- Improving the academy admin, faculty, reviewer and student experiences.
- Completing and refining course catalogue and learning-material workflows.
- Expanding student learning and course-access experiences.
- Adding live learning capabilities in a later phase.
- Strengthening the multi-agent planning and validation workflow.
- Enabling carefully approved implementation through the Coding Agent and Execution Engine.
- Improving automated QA, observability and deployment practices.

Not every item above is necessarily implemented today. Use the code, tests and recent commits to distinguish implemented functionality from planned work.

---

## 11. Contributing and Experimenting

This is a learning-oriented project. When experimenting:

- Create a feature branch rather than working directly on `main`.
- Read the relevant tests before changing an agent or API.
- Keep secrets and local environment files out of Git.
- Add or update tests when changing behavior.
- Review database migrations and back up local data before applying them.
- Do not bypass approval controls for sensitive execution.
- Run backend tests, frontend linting and a production build before proposing changes.
- Document assumptions and known limitations in pull requests.

---

## 12. License and Usage

No open-source license is currently declared in this repository. Unless a license is added, do not assume that the code is available for unrestricted reuse, redistribution or commercial use. Contact the repository owner for permission.

---

## A Note to Learners

This project is not only about building a school-management application. It is also an exploration of **how AI agents can participate in real software engineering without removing human control**.

You can learn conventional full-stack development from the academy application, and study agent orchestration, validation, approval, safe execution and testing from the Agentic AI components. The most important lesson is that useful AI automation needs clear responsibilities, verifiable constraints and human authorization—not just a powerful language model.
