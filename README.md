# SkillSwap

SkillSwap is a peer-to-peer skill exchange application for finding people who can teach what you want to learn. Members list skills they can teach and skills they want to learn, discover providers, arrange exchanges and sessions, then leave reviews.

## Problem and objectives

Courses can be expensive, while many people already have useful knowledge to share. SkillSwap makes it easier to find local peers and organize mutual learning without payments or paid APIs. Its objectives are to support accessible learning, skill discovery, safe exchange workflows and feedback between members.

## Features

- MongoDB-backed registration, login, profiles and role-based admin access.
- Sign in with either email or username; update passwords from account settings.
- Hashed passwords, CSRF protection and signed-cookie sessions.
- Skills offered and wanted, category and experience information, duplicate prevention and deletion.
- Discovery filters for name, category, level and city; reciprocal matches are ranked first.
- Exchange requests with receiver accept/reject and sender cancellation.
- Sessions for accepted exchanges, completion/cancellation and participant checks.
- Private conversations between participants in accepted or completed exchanges.
- Dashboard notifications and recently added skills, backed by MongoDB.
- Reviews for completed exchanges, one review per reviewer per exchange, ratings displayed on profiles.
- Admin counts, user list and account suspension controls.
- Profile images restricted to JPG, PNG or WebP and 2 MB.

## Technology and data architecture

Python 3.12, Django templates/forms, Bootstrap 5, and PyMongo. MongoDB is the source of truth for users, skills, exchanges, exchange requests, learning sessions, reviews, messages and notifications. `database/mongodb.py` owns the reusable connection, collections and indexes; views use its collections. Django's relational ORM is deliberately not used. Session data uses Django's signed-cookie backend, and CSRF middleware remains enabled. Images are stored under local `media/` (for a single-server demonstration).

## Project structure

```text
config/       Django settings, URL routing and WSGI entry point
core/         forms, application views, tests and management commands
database/     PyMongo connection and indexes
templates/    Django template pages
static/css/   responsive site styles
manage.py
requirements.txt
.env.example
```

## Prerequisites

- Python 3.12 (recommended; Django 5.2)
- MongoDB Community Server on this computer or a MongoDB Atlas cluster
- PowerShell or a terminal

Install Python from [python.org](https://www.python.org/downloads/) and MongoDB Community Server from [MongoDB](https://www.mongodb.com/try/download/community), or create an Atlas cluster. For Atlas, configure a database user and allow your client IP in Network Access; copy the application connection URI. Do not paste credentials into chat or commit them.

## Setup and run (PowerShell)

From the project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Generate a secret using Django's utility after installation:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Edit `.env` in the project root. Set `SECRET_KEY` to the generated value. Local development can keep MongoDB connection settings in `.env.local`, which overrides those values in `.env` and is ignored by Git; the included local settings use `mongodb://localhost:27017/` and database `SkillSwap`. For Atlas, remove or edit `.env.local` and use its `mongodb+srv://...` URI in `.env` or your environment. Start MongoDB locally before running the site. Then:

```powershell
python manage.py check
python manage.py test
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). The first account can register normally. Create the administrator from a local terminal with `python manage.py create_admin`; enter the credentials only in the terminal. This command creates an admin record in the configured MongoDB database and never prints or stores a plaintext password.

To add clearly marked sample people and skills for a demonstration, run `python manage.py seed_demo`. The command is safe to rerun and preserves existing non-demo accounts and records. Demo accounts cannot sign in or receive exchange requests; they are there to preview search results and profiles.

## Manual configuration required

All values belong in the root `.env` file (copy `.env.example` first).

| Variable | Required | Value |
|---|---|---|
| `SECRET_KEY` | Yes | Generate locally using the Django command above. Keep private. |
| `DEBUG` | Yes | `True` for local development; set `False` for deployment. |
| `ALLOWED_HOSTS` | Yes | Comma-separated hostnames, default local hosts shown in the example. |
| `MONGODB_URI` | Yes | Local MongoDB URI or the URI from your Atlas cluster. |
| `MONGODB_DATABASE` | Yes | Database name, e.g. `skillswap_db`. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | No | Optional placeholders only; email is not used by core functionality. |

Email credentials are not needed to run this version. Never commit `.env`. There are no API keys or paid services.

## Tests and common issues

`python manage.py test` runs form validation, password hashing and access-control tests without requiring a relational database. A live MongoDB connection is required to use the application. If MongoDB connection fails, check that the local service is running or that Atlas network access and the URI are correct. If Django reports a missing/short `SECRET_KEY`, edit `.env`. If activation is blocked in PowerShell, run `Set-ExecutionPolicy -Scope Process RemoteSigned` in that terminal, then activate the venv. Image uploads must be valid JPG, PNG or WebP images no larger than 2 MB.

## Current scope notes

The admin dashboard supports user search and suspension. A dedicated user report workflow is not included. Profiles/media are local filesystem storage, appropriate for local demos rather than multi-server deployment. Bootstrap is loaded from its public CDN, so a network connection is needed for the styled layout.
