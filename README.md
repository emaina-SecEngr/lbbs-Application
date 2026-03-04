# Life Beyond the Books Scheduler — MVP1

![Life Beyond the Books](https://via.placeholder.com/800x200?text=Life+Beyond+the+Books+Scheduler)

Welcome to the **Life Beyond the Books (LBB) Scheduler** repository. This project is a scheduling application designed for a Tucson-based non-profit that pairs community professionals with 8th-grade students for experiential life skills classes.

This repository contains the codebase for the **Minimum Viable Product (MVP1)** submission for SFWE 402/502.

## MVP1 Scope and Features
MVP1 focuses on establishing the core application architecture and demonstrating the primary entry point to the system: **User Authentication.** 

### Included Functionality:
- **User Registration**: Users can request an account. Note that by design (ConOps 6.5.1), all new accounts default to an inactive state pending administrator approval.
- **User Login**: Secure JWT-based login using username and password.
- **Password Hashing**: Passwords and security question answers are securely hashed using `bcrypt`.
- **RBAC Foundation**: The system includes role-based access control (RBAC) middleware for future functionality.

## Technology Stack
- **Frontend**: React configured with Vite and styled with Tailwind CSS.
- **Backend**: Python with FastAPI framework.
- **Database**: PostgreSQL with SQLAlchemy ORM and Alembic for migrations.
- **Deployment**: Docker and Docker Compose for easy local setup.

## Running the Project Locally

The provided `docker-compose.yml` and `Dockerfile`s are strictly complete and all you need to build and run the project locally. 

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) must be installed and running.

### Setup Instructions
1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd sfwe-group4-lbbs-project
   ```

2. Start the application using Docker Compose:
   ```bash
   # This will build the frontend and backend images and start the Postgres database
   docker-compose up -d --build
   ```

3. Access the application:
   - **Frontend UI**: http://localhost:5173
   - **Backend API Docs (Swagger UI)**: http://localhost:8000/docs
   - **Backend Health Check**: http://localhost:8000/health

### Testing MVP1 Login
Because new accounts are inactive by default, if you register a new account through the UI, you will not be able to log in immediately. To test the system:

1. Register an account (e.g., username `admin`) via the Frontend UI (`http://localhost:5173/register`).
2. Run the included configuration script to override the inactive status:
   ```bash
   docker compose exec backend python /app/fix_admin.py
   ```
3. Return to the Login page (`http://localhost:5173/`) and sign in.

## Instructors / Evaluators
1. Ensure Docker Desktop is running before `docker-compose up`. 
2. The codebase correctly follows the ConOps requirements. Initial bugs with `bcrypt` versions and the missing `psycopg2-binary` dependency in `requirements.txt` have been corrected in this commit, ensuring the project builds successfully on Windows/Linux environments.
