# Library Management System

## Overview
A professional, fully responsive Django-based library management system designed for educational institutions. The system manages student verification, book cataloging, borrowing/returning transactions, and automated email notifications.

## Current State
The application is fully functional with the following features implemented:
- Student registration with ID verification and email confirmation
- Admin dashboard for managing books, students, and transactions
- POS kiosk interface for borrowing and returning books
- Automated transaction code generation and eInvoice system
- Email notifications for borrowing, returning, and reminders
- Fully responsive design with Tailwind CSS

## Recent Changes
- October 19, 2025: Initial development completed
  - Set up Django project with custom user authentication
  - Created database models for User, Student, Book, Transaction, VerificationCode
  - Implemented CSV import functionality for students
  - Built student registration workflow with email verification
  - Created admin, student, and POS dashboards
  - Implemented borrowing and returning workflows
  - Added email notification system
  - Created management command for automated email reminders

## Project Architecture

### Technology Stack
- **Backend**: Django 5.2.7, Python 3.11
- **Database**: SQLite (development)
- **Frontend**: Tailwind CSS (CDN), Alpine.js, Font Awesome
- **Forms**: Django Crispy Forms with Tailwind styling
- **Image Processing**: Pillow

### Directory Structure
```
library_system/          # Main Django project
library/                 # Main application
  ├── models.py         # Database models
  ├── views.py          # View logic
  ├── forms.py          # Form definitions
  ├── urls.py           # URL routing
  ├── admin.py          # Django admin configuration
  ├── templates/        # HTML templates
  ├── static/           # Static files (CSS, JS, images)
  └── management/       # Custom management commands
      └── commands/
          └── send_reminders.py  # Email reminder command
media/                   # User-uploaded files
  ├── profile_photos/   # Student profile photos
  └── logos/            # System logos
```

### Key Models
1. **User**: Custom user model with types (student, admin, pos)
2. **Student**: Student information with CSV import support
3. **Book**: Book catalog with availability tracking
4. **Transaction**: Borrowing/returning records with transaction codes
5. **VerificationCode**: Email verification for student registration

### User Types and Access
1. **Admin** (Username: admin_deejay, Password: Dj*0100010001001010)
   - Import students from CSV
   - Manage books (add, edit, view)
   - Manage students
   - Create POS accounts
   - View all transactions
   - Update admin settings

2. **Student** (Login with Student ID and password)
   - Browse book catalog
   - View borrowed books and due dates
   - View borrowing history
   - Update profile (photo, phone, email, password)

3. **POS Kiosk** (Created by admin)
   - Process book borrowing
   - Process book returns
   - Generate transaction codes and eInvoices
   - Send confirmation emails

## Features

### Student Registration Workflow
1. Student enters Student ID for verification
2. System checks if ID exists in imported student database
3. Student completes registration with:
   - Phone number
   - Email address
   - Profile photo
   - Password
4. Verification code sent to email
5. Student enters code to activate account

### CSV Import Format
Admin can import students using CSV with the following format:
```
student_id,last_name,first_name,middle_name,course,year,section
```

**Important**: CSV import creates student records in the database but does NOT create user accounts. Students imported via CSV must:
1. Visit the student registration page
2. Enter their Student ID for verification
3. Complete the registration form with:
   - Profile photo
   - Phone number
   - Email address
   - Password
4. Verify their email with the confirmation code

This two-step process ensures:
- All students have verified email addresses
- Students set their own passwords securely
- Profile photos are collected for identification
- Contact information is up-to-date

### Transaction Code Format
Auto-generated format: `{SCHOOL_CODE}{LAST_5_ISBN_DIGITS}{TIMESTAMP}`
Example: `ISU1234520251019174500`

### Email Notifications
- Registration verification code
- Book borrowing eInvoice
- Book return confirmation
- Automated reminders (2 days after borrowing)

### Management Commands
```bash
# Send automated email reminders
python manage.py send_reminders
```

**Scheduling Email Reminders:**

To automate the email reminder system, you can use one of the following methods:

1. **Linux Cron (Recommended for production)**:
   ```bash
   # Edit crontab
   crontab -e
   
   # Add this line to run daily at 9 AM
   0 9 * * * cd /path/to/project && python manage.py send_reminders
   ```

2. **Manual Execution**:
   Run the command manually or as needed:
   ```bash
   python manage.py send_reminders
   ```

3. **For Production**: Consider using:
   - Django-Q or Celery for task scheduling
   - Heroku Scheduler (if deployed on Heroku)
   - System cron jobs (Linux/Unix systems)

## User Preferences
None specified yet.

## Configuration

### Email Settings
Currently using console email backend for development. For production:
1. Update EMAIL_BACKEND in settings.py
2. Configure SMTP settings (Gmail, SendGrid, etc.)
3. Set DEFAULT_FROM_EMAIL

### Running the Application
```bash
python manage.py runserver 0.0.0.0:5000
```

### Database Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### Creating Admin User
```bash
python manage.py createsuperuser
```

## Default Credentials
- **Admin**: admin_deejay / Dj*0100010001001010

## Next Phase Features (Future Enhancements)
- Overdue tracking with fine calculation system
- Book reservation and waitlist functionality
- Overdue email notifications with escalating reminders
- Transaction history export and reporting
- Barcode/QR code scanning for faster ISBN entry
- Production email configuration (SMTP/SendGrid)
- Advanced analytics and reporting dashboard
