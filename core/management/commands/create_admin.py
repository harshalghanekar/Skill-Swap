from getpass import getpass
from django.core.management.base import BaseCommand, CommandError
from pymongo.errors import DuplicateKeyError, PyMongoError
from database.mongodb import ensure_connection, ensure_indexes, db
from core.forms import password_hash
from datetime import datetime, timezone
import re

class Command(BaseCommand):
    help = "Create the first SkillSwap administrator using credentials entered locally."
    def handle(self, *args, **options):
        username=input("Admin username: ").strip()
        email=input("Admin email: ").strip()
        full_name=input("Full name: ").strip()
        password=getpass("Password (minimum 10 characters): ")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,30}",username) or "@" not in email or len(password)<10:
            raise CommandError("Use a valid username, email address and password of at least 10 characters.")
        try:
            ensure_connection(); ensure_indexes()
            record={"username":username,"username_key":username.lower(),"email":email,"email_key":email.lower(),"full_name":full_name,"city":"","bio":"","photo":"","password_hash":password_hash(password),"active":True,"is_admin":True,"created_at":datetime.now(timezone.utc)}
            db().users.insert_one(record)
        except DuplicateKeyError: raise CommandError("That username or email is already registered.")
        except PyMongoError as exc: raise CommandError(f"MongoDB is unavailable: {exc}")
        self.stdout.write(self.style.SUCCESS("Administrator created."))
