# SkillSwap – Peer-to-Peer Skill Exchange Platform

SkillSwap is a Python-based peer-to-peer skill exchange platform that connects people who want to learn new skills with people who are willing to teach them.

Users can create profiles, list skills they can teach, add skills they want to learn, discover other members, exchange learning requests, arrange sessions, communicate privately, and review completed exchanges.

The main goal of SkillSwap is to make learning accessible, affordable, and collaborative without requiring payments or paid third-party APIs.

---

## 1. Project Objectives

- Provide a platform for sharing knowledge and skills.
- Connect learners with people who can teach their desired skills.
- Encourage mutual learning through skill exchanges.
- Make skill discovery easier through search and filters.
- Provide a safe and organized exchange-request workflow.
- Allow users to communicate and arrange learning sessions.
- Build a community based on collaboration and knowledge sharing.

## 2. Key Features

### User Authentication
- User registration and login.
- Login using email or username.
- Secure password hashing.
- Session management using signed cookies.
- Password updates through account settings.
- CSRF protection.

### User Profile Management
- Create and update user profiles.
- Upload profile pictures.
- Display skills offered and skills wanted.
- Show user ratings and reviews.
- Manage personal account information.

### Skill Management
- Add skills users can teach.
- Add skills users want to learn.
- Select skill categories.
- Specify experience levels.
- Add skill descriptions.
- Prevent duplicate skill entries.
- Delete existing skills.

### Skill Discovery
- Search for available skills.
- Filter by skill name.
- Filter by category.
- Filter by experience level.
- Filter by city.
- Prioritize reciprocal skill matches.
- View skill providers and their profiles.

### Skill Exchange Requests
- Send exchange requests to other users.
- Accept or reject incoming requests.
- Cancel outgoing requests.
- Track exchange request status.
- Prevent unauthorized request actions.

### Learning Sessions
- Arrange sessions for accepted exchanges.
- Track learning sessions.
- Mark exchanges as completed.
- Cancel sessions when necessary.
- Verify exchange participants.

### Private Messaging
- Private conversations between exchange participants.
- Messaging available for accepted or completed exchanges.
- Protect conversations from unauthorized access.

### Notifications
- Receive exchange request notifications.
- Get updates when requests are accepted or rejected.
- View dashboard notifications.
- Display recently added skills.

### Reviews and Ratings
- Review completed exchanges.
- Submit one review per reviewer per exchange.
- Display ratings on user profiles.
- Encourage trust and accountability.

### Admin Dashboard
- View total users and platform statistics.
- View registered users.
- Search user accounts.
- Suspend user accounts.
- Manage platform administration.

---

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Backend programming |
| Django 5.2 | Web framework |
| MongoDB | Database |
| PyMongo | MongoDB connectivity |
| HTML5 | Page structure |
| CSS3 | Styling |
| Bootstrap 5 | Responsive UI |
| JavaScript | Frontend interactions |
| Django Templates | Dynamic web pages |
| Git & GitHub | Version control |

### Database Architecture

SkillSwap uses MongoDB as its primary database.

The Django relational ORM is intentionally not used for application data. Database operations are handled through PyMongo.

MongoDB stores:

- Users
- Skills
- Exchange requests
- Exchanges
- Learning sessions
- Messages
- Notifications
- Reviews

The reusable MongoDB connection, collections, and indexes are managed through:

`database/mongodb.py`

---

## 4. Project Structure

```text
SkillSwap/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── core/
│   ├── forms.py
│   ├── views.py
│   ├── tests.py
│   └── management/
│       └── commands/
│           ├── create_admin.py
│           └── seed_demo.py
│
├── database/
│   └── mongodb.py
│
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── profile.html
│   └── ...
│
├── static/
│   └── css/
│       └── style.css
│
├── media/
│   └── profile_images/
│
├── .venv/
├── .env
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

*The structure above represents the main project components. Additional templates, static files, and modules may exist.*

---

# 5. Installation and Setup Guide

Follow these steps to install and run SkillSwap on your Windows computer.

## Step 1: Install Python

Download and install Python 3.12.

Official website:

https://www.python.org/downloads/

During installation, enable:

**Add Python to PATH**

Verify installation:

```powershell
python --version
```

Expected output:

```text
Python 3.12.x
```

If the `python` command is unavailable, try:

```powershell
py -3.12 --version
```

## Step 2: Install MongoDB Community Server

Download MongoDB Community Server:

https://www.mongodb.com/try/download/community

Installation settings:

- Select Windows.
- Choose the MSI package.
- Select Complete installation.
- Enable Install MongoDB as a Service.
- Keep the default port `27017`.

Install MongoDB Shell separately if it is not included:

https://www.mongodb.com/try/download/shell

### Verify MongoDB

Open PowerShell:

```powershell
mongosh
```

If the MongoDB Shell opens successfully, the installation is working.

You can also check the MongoDB Windows service:

```powershell
Get-Service MongoDB
```

If the service is stopped, start it using an Administrator PowerShell:

```powershell
Start-Service MongoDB
```

## Step 3: Download or Clone the Project

If you are using Git:

```powershell
git clone YOUR_GITHUB_REPOSITORY_URL
```

Navigate to the project directory:

```powershell
cd SkillSwap
```

Alternatively, download and extract the project ZIP file from GitHub.

## Step 4: Create a Python Virtual Environment

Create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

After successful activation, your terminal should display:

```text
(.venv) PS C:\SkillSwap>
```

## Step 5: Install Required Dependencies

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

Install project dependencies:

```powershell
pip install -r requirements.txt
```

This installs Django, PyMongo, and the other required packages specified by the project.

## Step 6: Configure Environment Variables

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Generate a secure Django secret key:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copy the generated key and add it to your root `.env` file.

Example configuration:

```env
SECRET_KEY=your_generated_secret_key

DEBUG=True

ALLOWED_HOSTS=127.0.0.1,localhost

MONGODB_URI=mongodb://localhost:27017/

MONGODB_DATABASE=SkillSwap

EMAIL_HOST=
EMAIL_PORT=
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EMAIL_USE_TLS=False
DEFAULT_FROM_EMAIL=
```

Use the actual variable names expected by `config/settings.py` and `database/mongodb.py` if they differ from this example.

### Local MongoDB Configuration

The project includes local development settings in `.env.local`, which overrides the corresponding values in `.env` and is ignored by Git.

For local development, use:

```env
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DATABASE=SkillSwap
```

Start the local MongoDB service before running the application.

### MongoDB Atlas Configuration (Optional)

If you prefer cloud hosting, create a free MongoDB Atlas cluster:

https://www.mongodb.com/cloud/atlas

Configure:

1. A database user.
2. Network access for your client IP.
3. Your MongoDB connection URI.

Use the Atlas connection URI in your environment configuration instead of the local MongoDB URI.

Never upload your database credentials or `.env` files to GitHub.

## Step 7: Check the Project Configuration

Run Django's system checks:

```powershell
python manage.py check
```

If everything is configured correctly, Django should report:

```text
System check identified no issues.
```

## Step 8: Run the Tests

Execute:

```powershell
python manage.py test
```

This runs the project's application tests, including form validation, password hashing, and access-control checks.

A live MongoDB connection is required for normal application functionality.

## Step 9: Create an Admin Account

Create the administrator account:

```powershell
python manage.py create_admin
```

Follow the terminal prompts to enter the administrator credentials.

The command creates an admin record in the configured MongoDB database.

Do not share your administrator credentials.

## Step 10: Add Demonstration Data (Optional)

To add sample users and skills:

```powershell
python manage.py seed_demo
```

The command can be run repeatedly and preserves existing non-demo accounts and records.

Demo accounts are intended for previewing profiles and search results. They cannot sign in or receive exchange requests.

## Step 11: Start the Development Server

Run:

```powershell
python manage.py runserver
```

Expected output:

```text
Starting development server at
http://127.0.0.1:8000/
```

Open your browser:

http://127.0.0.1:8000/

**Congratulations! Your SkillSwap application is now running locally.**

---

# 6. Application Workflow

The SkillSwap platform follows this workflow:

1. Register a new account.
2. Log in to the application.
3. Complete your user profile.
4. Add skills you can teach.
5. Add skills you want to learn.
6. Explore available skill providers.
7. Search and filter skills.
8. Send a skill exchange request.
9. Wait for the receiver to accept or reject.
10. Communicate through private messages after acceptance.
11. Arrange learning sessions.
12. Complete the exchange.
13. Submit a review and rating.

---

# 7. Database Collections

The application uses the following MongoDB collections:

| Collection | Description |
|---|---|
| users | Stores user accounts and profile details |
| skills | Stores skills offered and wanted |
| exchange_requests | Stores incoming and outgoing requests |
| exchanges | Stores accepted skill exchanges |
| sessions | Stores learning session information |
| messages | Stores private conversations |
| notifications | Stores user notifications |
| reviews | Stores exchange reviews and ratings |

MongoDB is the source of truth for application data.

---

# 8. Security Features

SkillSwap includes the following security measures:

- Secure password hashing.
- Django CSRF protection.
- Signed-cookie session management.
- Role-based administrator access.
- Protected application routes.
- Participant verification for exchanges.
- Private messaging access control.
- Duplicate request prevention.
- Secure environment variable configuration.
- Profile image validation.

### Profile Image Restrictions

Supported formats:

- JPG
- JPEG
- PNG
- WebP

Maximum image size:

**2 MB**

---

# 9. Common Problems and Solutions

### Problem 1: PowerShell Activation Error

Error:

```text
running scripts is disabled on this system
```

Solution:

```powershell
Set-ExecutionPolicy -Scope Process RemoteSigned
```

Then:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Problem 2: MongoDB Connection Error

Check whether MongoDB is running:

```powershell
Get-Service MongoDB
```

Start it if necessary:

```powershell
Start-Service MongoDB
```

Verify the local connection:

```powershell
mongosh "mongodb://localhost:27017/"
```

### Problem 3: Missing Python Packages

Run:

```powershell
pip install -r requirements.txt
```

### Problem 4: Django SECRET_KEY Error

Generate a new secret:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Add the generated value to `.env`.

### Problem 5: MongoDB Atlas Connection Error

Check:

- Database username and password.
- Connection URI.
- Network Access IP allowlist.
- Internet connection.
- Database configuration.

### Problem 6: Profile Image Upload Error

Make sure:

- The image is JPG, PNG or WebP.
- The image size does not exceed 2 MB.
- The media directory is writable.

### Problem 7: Bootstrap Styling Not Loading

Bootstrap is loaded through a public CDN. Check your internet connection and browser console for network errors.

---

# 10. Project Scope and Limitations

- The application is designed primarily for local development and demonstration.
- Profile images are stored locally in the `media/` directory.
- Multi-server media storage is not included.
- Email credentials are optional and are not required for core functionality.
- A dedicated user-report workflow is not currently implemented.
- Bootstrap uses a public CDN and requires an internet connection for its styling.
- Production deployment requires additional security and infrastructure configuration.

---

# 11. Future Enhancements

Possible future improvements include:

- Real-time messaging.
- Video-based learning sessions.
- Advanced skill recommendations.
- User reporting and moderation.
- Email notifications.
- Calendar integration.
- Improved learning progress tracking.
- Mobile application.
- Advanced analytics and reporting.

---

# 12. Running Commands – Quick Reference

| Task | Command |
|---|---|
| Create virtual environment | `py -3.12 -m venv .venv` |
| Activate environment | `.\.venv\Scripts\Activate.ps1` |
| Install dependencies | `pip install -r requirements.txt` |
| Check Django | `python manage.py check` |
| Run tests | `python manage.py test` |
| Create admin | `python manage.py create_admin` |
| Add demo data | `python manage.py seed_demo` |
| Start server | `python manage.py runserver` |
| Open MongoDB Shell | `mongosh` |

---

# 13. Author and Project Information

**Project Name:** SkillSwap

**Project Type:** Python Web Application

**Backend:** Python and Django

**Database:** MongoDB

**Frontend:** HTML, CSS, Bootstrap 5 and JavaScript

**Purpose:** Peer-to-peer skill exchange and collaborative learning.

---

## Conclusion

SkillSwap provides a collaborative platform where people can share their knowledge, discover new skills, and learn from one another.

By connecting learners and skill providers, the application encourages accessible education, knowledge sharing, and community-based learning without requiring paid courses or expensive services.

**Learn Together. Share Knowledge. Grow Together.**