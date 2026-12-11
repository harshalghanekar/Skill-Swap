from unittest.mock import patch
from django.test import SimpleTestCase, RequestFactory
from django.http import HttpResponseForbidden
from django.core.exceptions import ValidationError
from django import forms
from core.forms import RegistrationForm, LoginForm, PasswordChangeForm, SessionForm, password_hash, password_valid
from core.views import admin_required, oid
from bson import ObjectId
from django.http import Http404
from django.test import Client
from pymongo.errors import ServerSelectionTimeoutError

class CoreValidationTests(SimpleTestCase):
    def test_registration_password_confirmation(self):
        form=RegistrationForm(data={"full_name":"Test User","username":"test_user","email":"test@example.com","city":"Pune","bio":"","password":"long-passphrase","confirm_password":"different"})
        self.assertFalse(form.is_valid())
        self.assertIn("confirm_password",form.errors)
    def test_username_restrictions(self):
        form=RegistrationForm(data={"full_name":"Test User","username":"a!","email":"test@example.com","city":"Pune","password":"long-passphrase","confirm_password":"long-passphrase"})
        self.assertFalse(form.is_valid())
    def test_password_is_hashed_and_verifiable(self):
        encoded=password_hash("correct-horse-battery")
        self.assertNotEqual(encoded,"correct-horse-battery")
        self.assertTrue(password_valid("correct-horse-battery",encoded))
        self.assertFalse(password_valid("incorrect",encoded))
    def test_object_id_validation(self):
        value=ObjectId()
        self.assertEqual(oid(str(value)),value)
        with self.assertRaises(Http404): oid("not-an-object-id")
    def test_login_accepts_identifier_field(self):
        form=LoginForm(data={"identifier":"member@example.com","password":"correct-horse"})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["identifier"],"member@example.com")
    def test_password_change_requires_matching_new_passwords(self):
        form=PasswordChangeForm(data={"current_password":"old-password","new_password":"new-password-long","confirm_password":"different-password"})
        self.assertFalse(form.is_valid())
        self.assertIn("confirm_password",form.errors)
    def test_session_link_requires_http_or_https(self):
        good=SessionForm(data={"starts_at":"2027-01-01T10:30","meeting_url":"https://meet.example.org/room","location":"","description":"Practice together"})
        bad=SessionForm(data={"starts_at":"2027-01-01T10:30","meeting_url":"javascript:alert(1)","location":"","description":"Practice together"})
        self.assertTrue(good.is_valid())
        self.assertFalse(bad.is_valid())
        self.assertIn("meeting_url",bad.errors)

class AccessControlTests(SimpleTestCase):
    def setUp(self): self.factory=RequestFactory()
    @patch("core.views.current",return_value=None)
    def test_admin_redirects_anonymous_user(self,_):
        response=admin_required(lambda request:None)(self.factory.get("/admin-panel/"))
        self.assertEqual(response.status_code,302)
    @patch("core.views.current",return_value={"is_admin":False})
    def test_admin_forbids_normal_user(self,_):
        response=admin_required(lambda request:None)(self.factory.get("/admin-panel/"))
        self.assertIsInstance(response,HttpResponseForbidden)

class PageSmokeTests(SimpleTestCase):
    def test_home_and_registration_pages_render(self):
        client=Client()
        self.assertEqual(client.get("/").status_code,200)
        self.assertContains(client.get("/register/"),"Create your account")
    @patch("core.views.ensure_indexes",side_effect=ServerSelectionTimeoutError("offline"))
    def test_registration_displays_database_failure_without_crashing(self,_):
        response=Client().post("/register/",{
            "full_name":"Demo Person","username":"demo_person","email":"demo@example.com",
            "city":"Pune","bio":"","password":"a-long-demo-password","confirm_password":"a-long-demo-password"
        })
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"MongoDB is unavailable")
    @patch("core.views.ensure_connection")
    @patch("core.views.db")
    def test_login_accepts_email_and_username(self,mock_db,_ensure):
        account={"_id":ObjectId(),"username":"demo_member","email_key":"demo@example.com","password_hash":password_hash("correct-long-password"),"active":True,"is_admin":False}
        mock_db.return_value.users.find_one.return_value=account
        for identifier in ("demo_member","DEMO@example.com"):
            with self.subTest(identifier=identifier):
                response=Client().post("/login/",{"identifier":identifier,"password":"correct-long-password"},HTTP_HOST="localhost")
                self.assertEqual(response.status_code,302)
                self.assertEqual(response["Location"],"/dashboard/")

