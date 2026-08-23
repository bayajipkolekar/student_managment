# Student Management System

A full-stack **Student Management System** built with **Django, MySQL, and Bootstrap 5**, developed as a college-level major project. It allows an administrator to digitally manage student records, attendance, marks, and fees, with a clean, responsive dashboard.

---

## Features

- **Authentication** — secure login/logout using Django's built-in auth system, with `@login_required` protecting every internal page.
- **Student CRUD** — add, view, edit, and delete student records, with photo upload support.
- **Search & Filtering** — search students by ID, name, email, phone, course, or department; filter by department, course, gender, and admission date.
- **Pagination** — student list is paginated (10 per page) so large batches never load all at once.
- **Department, Course & Subject management** — full CRUD for academic structure, with safe deletion (a Department/Course with enrolled students can't be deleted by accident).
- **Attendance management** — record daily attendance per student/subject, with automatic percentage calculation shown on each student's profile.
- **Marks management** — record exam scores per subject, with automatic percentage and letter-grade (A+ through F) calculation.
- **Fee management** — record payments with automatically calculated remaining balance and payment status (Paid / Partial / Pending).
- **Dashboard** — at-a-glance stat cards (total students, courses, departments, subjects, today's attendance, pending fees) plus Chart.js visualizations (students by department, attendance breakdown, fee status breakdown).
- **Validation everywhere** — duplicate IDs/emails/codes, marks exceeding totals, fees exceeding totals, and invalid date ranges are all caught with friendly inline error messages, both in forms and at the database level.
- **Custom error pages** — friendly 404 / 403 / 500 pages instead of raw Django error screens.
- **Automated tests** — 20 tests covering CRUD, authentication, search, and all three calculation engines (attendance %, marks/grade, fee balance).

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Django |
| Database | MySQL |
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript |
| Charts | Chart.js |
| ORM / Templates | Django ORM, Django Templates |

---

## Project Structure

```
student_management/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── student_management/       # Project-level settings
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── students/                 # Main app — models, views, forms, URLs
│   ├── migrations/
│   ├── templates/
│   │   ├── students/         # student_list, student_form, student_detail, ...
│   │   ├── departments/
│   │   ├── courses/
│   │   ├── subjects/
│   │   ├── attendance/
│   │   ├── marks/
│   │   └── fees/
│   ├── static/
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   ├── views.py
│   └── tests.py
│
├── templates/                # Project-level shared templates
│   ├── base.html
│   ├── dashboard.html
│   ├── 404.html / 403.html / 500.html
│   ├── registration/login.html
│   └── includes/navbar.html, sidebar.html
│
└── static/                   # Project-level shared static files
    └── css/custom.css
```

---

## Database Schema

```
Department ──1:M──> Course ──1:M──> Subject ──1:M──> Attendance
                                              └──1:M──> Marks
Student ──1:M──> Attendance
Student ──1:M──> Marks
Student ──1:M──> Fees
Student ──1:1──> User (login account)
```

---

## Installation

### 1. Prerequisites
- Python 3.10+
- MySQL Server (5.7+ or 8.x)
- pip / venv

### 2. Clone and set up a virtual environment
```bash
git clone <your-repo-url>
cd student_management

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
copy .env.example .env        # Windows
# cp .env.example .env         # macOS/Linux
```
Edit `.env` and fill in your real `SECRET_KEY` and MySQL credentials. **Never commit `.env` — it's already in `.gitignore`.**

### 5. Create the MySQL database
```sql
CREATE DATABASE student_management_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 6. Run migrations and create an admin account
```bash
python manage.py migrate
python manage.py createsuperuser
```

---

## How to Run

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` and log in with the superuser account you created. You'll land on the Dashboard, from which every feature (Students, Departments, Courses, Subjects, Attendance, Marks, Fees) is reachable via the sidebar.

**First-time setup order matters**: add at least one Department, then a Course under it, before adding Students — the Student form's dropdowns depend on that data existing first.

---

## Running Tests

```bash
python manage.py test
```

---

## Screenshots

*(Add screenshots of the Dashboard, Student list, and a form here once you've run the app locally.)*

---

## Future Enhancements

- Email/SMS notifications for attendance and fee reminders
- PDF report generation (report cards, fee receipts)
- Excel import/export for bulk student records
- Student ID card generation
- Online fee payment gateway integration
- REST API for a companion mobile app
- Face-recognition-based attendance
- AI-based student performance prediction

---

## Author

Built as a college major project using Django, MySQL, and Bootstrap 5.
