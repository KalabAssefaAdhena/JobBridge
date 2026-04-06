# JobBridge Freelance Marketplace System

A full-stack freelance hiring platform built with Django, HTML, CSS, and JavaScript.
This project connects clients and freelancers through job adverts, proposals, contracts, milestones, messaging, and reviews in one centralized system.

---

## Overview

JobBridge is a web platform designed to simplify how freelance work is posted, matched, managed, and delivered.

It provides:

- Role-based workflows for clients and freelancers
- End-to-end hiring flow from advert to contract completion
- Profile-driven trust with public ratings and reviews
- Real-time-like collaboration through contract messaging

The system replaces fragmented communication and manual tracking with a structured, transparent workflow.

---

## Features

### Authentication and Account Management

- Email/password authentication with a custom user model
- Role-based registration (Client or Freelancer)
- Email verification flow before account activation
- Password reset via secure token links
- Profile editing and public profile pages

---

### Client Functionality

- Create, update, and delete job adverts
- View and manage own posted jobs
- Review incoming job applications and proposals
- Shortlist, accept, or reject freelancer proposals
- Convert accepted proposals into active contracts
- Add contract milestones and monitor progress
- Complete contracts and leave reviews

---

### Freelancer Functionality

- Browse active job adverts
- Search jobs by keyword, location, experience, and employment type
- Submit one proposal per job advert
- Track own proposals and application statuses
- Participate in contract conversations
- Complete contracts and leave reviews
- Build credibility through ratings and completed jobs

---

### Collaboration and Delivery

- Contract-based workflow after proposal acceptance
- Milestone management for staged delivery
- Built-in conversation thread per contract
- Read/unread message tracking
- Contract lifecycle states (active, completed, cancelled)

---

### Platform Modules

- Job advert publishing and discovery
- Application tracking and decision handling
- Proposal evaluation with status transitions
- Contract creation and progress management
- Milestone planning and validation
- Messaging between client and freelancer
- Review and rating aggregation for freelancer profiles

---

## Technology Stack

### Backend

- Django 6
- Django ORM
- Django Templates

### Frontend

- HTML
- CSS
- JavaScript

### Database

- SQLite (default development database)

### Testing

- Pytest
- Django test integration via `pytest.ini`

---

## Screenshots (Sample UIs)

This section shows sample interface screens from the project.

---

### Sample UIs

<p align="center">
	<img src="screenshots/1.png" width="250" />
	<img src="screenshots/2.png" width="250" />
	<img src="screenshots/3.png" width="250" />
	<img src="screenshots/4.png" width="250" />
	<img src="screenshots/5.png" width="250" />
	<img src="screenshots/6.png" width="250" />
	<img src="screenshots/7.png" width="250" />
	<img src="screenshots/8.png" width="250" />
	<img src="screenshots/9.png" width="250" />
	<img src="screenshots/10.png" width="250" />
	<img src="screenshots/11.png" width="250" />
	<img src="screenshots/12.png" width="250" />
	<img src="screenshots/13.png" width="250" />
	<img src="screenshots/14.png" width="250" />
	<img src="screenshots/15.png" width="250" />
	<img src="screenshots/16.png" width="250" />
	<img src="screenshots/17.png" width="250" />
	<img src="screenshots/18.png" width="250" />
	<img src="screenshots/19.png" width="250" />
</p>

---

## Project Structure

```text
JobBridge/
|-- accounts/                 # Authentication, roles, user profiles
|-- application_tracking/     # Jobs, applications, proposals, contracts, messages, reviews
|-- talent_base/              # Project settings, root URLs, static assets
|-- templates/                # Shared base templates and email templates
|-- media/                    # Uploaded files (e.g., CVs)
|-- manage.py
|-- db.sqlite3
|-- pytest.ini
```

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/KalabAssefaAdhena/JobBridge.git
cd JobBridge
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run migrations

```bash
python manage.py migrate
```

### 5. Start the development server

```bash
python manage.py runserver
```

Open the app at `http://127.0.0.1:8000/`.

---

## Running Tests

```bash
pytest
```

---

## Security and Access Control

- Role-based access decorators for client-only and freelancer-only routes
- Django CSRF middleware protection enabled
- Token-based email verification and password reset flow
- Server-side validation for critical status transitions (proposal/contract)
- Validation rules to prevent invalid review, milestone, and state operations

---

## What I Built in This Project

- Designed a complete two-sided freelance workflow (Client <-> Freelancer)
- Implemented a custom user model with role-aware onboarding
- Built searchable job listings with ranked keyword matching
- Added proposal lifecycle and controlled status transitions
- Created contract management with milestones and messaging
- Implemented profile completion and public profile visibility
- Added review and rating logic that updates freelancer reputation
- Wrote app-level tests for authentication and job workflows

---

## Future Improvements

- Real-time messaging with WebSockets
- Payment and escrow integration for milestones
- File attachments inside contract chat
- Advanced analytics dashboard for clients and freelancers
- Notifications (email + in-app) for major workflow events
- Deployment configuration for production (PostgreSQL, cloud storage, CI/CD)

---

## Author

Kalab

---

## Support

If you find this project useful, consider giving it a star on GitHub.
