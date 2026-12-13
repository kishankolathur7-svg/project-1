# Foodie's — Restaurant Ordering & Management System

Foodie's is a full-stack restaurant management application
that provides customers with an online food-ordering
experience while enabling restaurant administrators to
manage menus, orders, customers and reservations.

## Features

### Customer Portal

- Responsive restaurant homepage
- Dynamic food menu
- Food search and category filtering
- Price sorting
- Dish details
- Shopping cart
- Cash-on-delivery checkout
- User registration and login
- Customer dashboard
- Profile management
- Order history and tracking
- Table reservations

### Administrator Portal

- Administrator authentication
- Dashboard statistics
- Menu management
- Food availability management
- Customer management
- Order status management
- Reservation management
- Cash-on-delivery payment status management

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, Flask |
| ORM | SQLAlchemy |
| Database | PostgreSQL, Supabase |
| Authentication | Supabase Auth |
| Testing | Pytest, SQLite test databases |
| Version Control | Git and GitHub |

## Architecture

```text
Customer / Administrator
          |
          v
HTML, CSS, JavaScript
          |
          v
Flask REST API
          |
          v
Routes and Business Services
          |
          v
SQLAlchemy Models
          |
          v
Supabase PostgreSQL Database
```

Supabase Authentication manages user identity.
Flask validates authenticated requests and enforces
application permissions.

## Project Structure

```text
project-1/
├── admin/
├── backend/
│   ├── models/
│   ├── routes/
│   ├── services/
│   ├── __init__.py
│   └── config.py
├── css/
├── database/
│   ├── database.py
│   ├── schema.sql
│   └── security.sql
├── docs/
├── frontend/
├── js/
├── templates/
├── tests/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
└── run.py
```

The `templates/` directory contains the main customer
interfaces. The `frontend/` directory contains legacy
compatibility pages.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/kishankolathur7-svg/project-1.git
cd project-1
```

### 2. Create a Python virtual environment

```powershell
python -m venv .venv-local
```

### 3. Install dependencies

```powershell
.\.venv-local\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a private `.env` file in the project root using
`.env.example` as a reference.

Required configuration includes:

- DATABASE_URL
- SUPABASE_URL
- SUPABASE_KEY
- SECRET_KEY

The browser configuration in `js/supabase.js` must use
the same Supabase project and a browser-safe public key.

Never store database passwords or privileged Supabase
keys in frontend JavaScript.

### 5. Configure the database

Provision the PostgreSQL database according to the
application schema.

Review `database/schema.sql` and `database/security.sql`
before applying them to a new environment.

Back up an existing database before making schema changes.

### 6. Start the application

```powershell
.\.venv-local\Scripts\python.exe run.py
```

Open:

http://127.0.0.1:5000

## Application Pages

| Page | Path |
|------|------|
| Homepage | /templates/index.html |
| Menu | /templates/menu.html |
| Login | /templates/login.html |
| Register | /templates/register.html |
| Cart | /templates/cart.html |
| Checkout | /templates/checkout.html |
| Reservations | /templates/reservation.html |
| Customer Dashboard | /templates/customer-dashboard.html |
| Admin Login | /admin/login.html |
| Admin Dashboard | /admin/dashboard.html |

## API Overview

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | /api/health | Database health check |
| GET | /api/menu/ | Retrieve available dishes |
| POST | /api/auth/login | User authentication |
| GET | /api/auth/profile | Retrieve customer profile |
| POST | /api/orders/ | Create an order |
| GET | /api/orders/ | Retrieve order history |
| POST | /api/reservations/ | Create a reservation |
| GET | /api/reservations/ | Retrieve reservations |

Protected endpoints require appropriate authentication
and administrator permissions where applicable.

## Automated Testing

Run the test suite:

```powershell
.\.venv-local\Scripts\python.exe -m pytest -v
```

The suite includes tests for:

- Application health
- Frontend asset availability
- Authentication and profile synchronization
- Menu management
- Order creation and totals
- Order authorization
- Payment status consistency
- Reservation management

Automated tests use isolated database configurations
and mocked authentication where applicable.

## Security Design

- Supabase authentication
- Backend administrator authorization
- Server-side order total calculation
- Input and quantity validation
- Database access restrictions
- Environment-based credential management
- Customer-specific order access

Security controls should be verified before production
deployment.

## Payment Support

The current application supports Cash on Delivery.

Online payment integration is intentionally outside
the scope of the current release.

## Current Scope

Foodie's is designed as a full-stack academic project
demonstrating restaurant management, REST API development,
database integration and responsive web development.

Production deployment requires additional security,
operational and performance testing.

## Contributors

Developed collaboratively by a team of B.Tech
Computer Science and Engineering students.

## Future Improvements

- Verified online payment gateway integration
- Email order notifications
- Advanced sales analytics
- Automated deployment workflow
- Backend order idempotency
- Monitoring and performance optimization