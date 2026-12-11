from datetime import datetime, timezone

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from pymongo.errors import DuplicateKeyError, PyMongoError

from database.mongodb import db, ensure_connection, ensure_indexes


DEMO_PEOPLE = [
    {
        "username": "demo_asha",
        "email": "asha@demo.skillswap.example",
        "full_name": "Asha Rao",
        "city": "Pune",
        "bio": "A patient Python mentor who enjoys helping people get started with code.",
        "teaches": [
            ("Python Programming", "Technology", "Advanced", "Python fundamentals, scripting, and small automation projects."),
            ("Django", "Technology", "Intermediate", "Build Python web apps with Django views, templates, and models."),
            ("MongoDB", "Technology", "Intermediate", "Learn MongoDB collections, queries, and connecting from Python."),
            ("Excel", "Business", "Intermediate", "Practical spreadsheets, formulas, and tidy data tables."),
        ],
        "learns": [
            ("UI/UX Design", "Design", "Beginner", "Interested in thoughtful app layouts and user research."),
            ("Photography", "Creative", "Beginner", "Learning composition and natural light."),
        ],
    },
    {
        "username": "demo_kiran",
        "email": "kiran@demo.skillswap.example",
        "full_name": "Kiran Mehta",
        "city": "Mumbai",
        "bio": "A product designer who likes turning rough ideas into clear, useful interfaces.",
        "teaches": [
            ("UI/UX Design", "Design", "Advanced", "Wireframes, accessible interface patterns, and prototyping."),
            ("Graphic Design", "Creative", "Intermediate", "Layout, typography, and visual hierarchy for beginners."),
        ],
        "learns": [
            ("Python Programming", "Technology", "Beginner", "Looking to learn the basics of programming."),
            ("Excel", "Business", "Beginner", "Interested in formulas and simple data analysis."),
        ],
    },
    {
        "username": "demo_noor",
        "email": "noor@demo.skillswap.example",
        "full_name": "Noor Ali",
        "city": "Bengaluru",
        "bio": "A creative generalist sharing design skills and learning how the web works.",
        "teaches": [
            ("Graphic Design", "Creative", "Advanced", "Poster design, color, and making a strong visual story."),
            ("Photography", "Creative", "Intermediate", "Everyday photography, framing, and editing basics."),
        ],
        "learns": [
            ("Web Development", "Technology", "Beginner", "Learning how to build and style simple websites."),
            ("Python Programming", "Technology", "Beginner", "Curious about code and small creative projects."),
        ],
    },
    {
        "username": "demo_aditi",
        "email": "aditi@demo.skillswap.example",
        "full_name": "Aditi Rao",
        "city": "Pune",
        "bio": "A web developer who enjoys teaching Python and building Django projects.",
        "teaches": [
            ("Python Programming", "Technology", "Intermediate", "Python basics, functions, and small practical projects."),
            ("Django", "Technology", "Intermediate", "Create web pages and apps with Django views, templates, and forms."),
        ],
        "learns": [
            ("MongoDB", "Technology", "Beginner", "Interested in storing and querying application data."),
        ],
    },
    {
        "username": "demo_aarav",
        "email": "aarav@demo.skillswap.example",
        "full_name": "Aarav Shah",
        "city": "Mumbai",
        "bio": "A backend developer sharing database and Python skills with new learners.",
        "teaches": [
            ("MongoDB", "Technology", "Advanced", "Collections, indexes, queries, and MongoDB with Python."),
            ("Python Programming", "Technology", "Intermediate", "Write readable Python and connect it to databases."),
        ],
        "learns": [
            ("Django", "Technology", "Beginner", "Learning to build full web applications with Django."),
        ],
    },
    {
        "username": "demo_sana",
        "email": "sana@demo.skillswap.example",
        "full_name": "Sana Iyer",
        "city": "Bengaluru",
        "bio": "A software learner who likes explaining web development step by step.",
        "teaches": [
            ("Django", "Technology", "Advanced", "Django projects, app structure, and connecting to MongoDB."),
            ("MongoDB", "Technology", "Intermediate", "MongoDB CRUD operations and designing simple collections."),
        ],
        "learns": [
            ("Python Programming", "Technology", "Intermediate", "Practicing Python for backend development."),
        ],
    },
]


class Command(BaseCommand):
    help = "Add clearly marked sample members and skills for a SkillSwap demo."

    def handle(self, *args, **options):
        try:
            ensure_connection()
            ensure_indexes()
            database = db()
            now = datetime.now(timezone.utc)
            counts = {"profiles": 0, "skills": 0}

            for person in DEMO_PEOPLE:
                username_key = person["username"].casefold()
                email_key = person["email"].casefold()
                existing = database.users.find_one({
                    "$or": [{"username_key": username_key}, {"email_key": email_key}]
                })
                if existing and not existing.get("is_demo"):
                    raise CommandError(
                        f"Refusing to modify an existing non-demo account: {person['username']}"
                    )

                if existing:
                    user_id = existing["_id"]
                    database.users.update_one(
                        {"_id": user_id},
                        {"$set": {
                            "full_name": person["full_name"],
                            "city": person["city"],
                            "bio": person["bio"],
                            "active": True,
                        }},
                    )
                else:
                    result = database.users.insert_one({
                        "username": person["username"],
                        "username_key": username_key,
                        "email": person["email"],
                        "email_key": email_key,
                        "full_name": person["full_name"],
                        "city": person["city"],
                        "bio": person["bio"],
                        "photo": "",
                        "password_hash": make_password(None),
                        "active": True,
                        "is_admin": False,
                        "is_demo": True,
                        "created_at": now,
                    })
                    user_id = result.inserted_id
                    counts["profiles"] += 1

                for kind in ("teach", "learn"):
                    for name, category, level, description in person[
                        "teaches" if kind == "teach" else "learns"
                    ]:
                        key = name.casefold()
                        result = database.skills.update_one(
                            {"owner": user_id, "kind": kind, "name_key": key},
                            {"$set": {
                                "name": name,
                                "name_key": key,
                                "category": category,
                                "level": level,
                                "description": description,
                                "demo": True,
                            }, "$setOnInsert": {"created_at": now}},
                            upsert=True,
                        )
                        if result.upserted_id:
                            counts["skills"] += 1

            self.stdout.write(self.style.SUCCESS(
                "Demo data is ready: "
                f"{counts['profiles']} new profiles and {counts['skills']} new skills added. "
                "Existing demo records were refreshed; existing member records were preserved."
            ))
        except DuplicateKeyError as exc:
            raise CommandError("Could not seed demo data because a username, email, or skill conflicts.") from exc
        except PyMongoError as exc:
            raise CommandError(f"MongoDB is unavailable: {exc}") from exc
