# Human Resource Management System

**Every workday, perfectly aligned.**

A full-stack HRMS built for Odoo India to digitize and streamline core HR operations — employee onboarding, profile management, attendance tracking, leave management, payroll visibility, and approval workflows.

## Tech Stack

- **Backend:** Python Flask
- **Database:** MySQL 8.0
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Auth:** JWT (HttpOnly cookies) + bcrypt

## Features

- Secure authentication with role-based access (Admin/HR vs Employee)
- Employee profile management with document uploads
- Real-time attendance tracking (check-in/check-out)
- Leave & time-off management with calendar view
- Salary structure with automatic component calculation
- Admin approval workflows for leave requests

## Setup

### Prerequisites
- Python 3.10+
- MySQL 8.0+

### Installation

```bash
# Clone the repo
git clone https://github.com/unironic-sujal/Human-Resource-Management-System-Odoo-Virtual-Round.git
cd Human-Resource-Management-System-Odoo-Virtual-Round

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your MySQL credentials and SMTP config

# Initialize the database
python database/seed.py

# Run the application
python app.py
```

The app will be available at `http://127.0.0.1:5000`

## Project Structure

```
├── app.py              # Application entry point
├── config.py           # Configuration (env-based)
├── database/           # Schema, connection pool, seeds
├── models/             # Data access layer
├── routes/             # API endpoints (Flask blueprints)
├── middleware/          # Auth middleware, decorators
├── utils/              # Validators, ID generator, password utils
├── templates/          # Jinja2 HTML templates
├── static/             # CSS, JS, images
└── uploads/            # User-uploaded files
```

## Team

- Sujal Patel
- Bilal Shaikh
- Sahil Shaikh
- Zaid Shaikh
