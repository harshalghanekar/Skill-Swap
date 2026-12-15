from django import forms
from django.contrib.auth.hashers import make_password, check_password
from django.core.validators import validate_email, URLValidator
from django.conf import settings

class RegistrationForm(forms.Form):
    full_name=forms.CharField(max_length=100); username=forms.RegexField(r"^[A-Za-z0-9_.-]{3,30}$", error_messages={"invalid":"Use 3–30 letters, digits, dots, underscores or hyphens."}); email=forms.EmailField(max_length=254); city=forms.CharField(max_length=80); bio=forms.CharField(max_length=500, required=False, widget=forms.Textarea); password=forms.CharField(min_length=10, widget=forms.PasswordInput); confirm_password=forms.CharField(widget=forms.PasswordInput)
    def clean(self):
        data=super().clean()
        if data.get("password") != data.get("confirm_password"): self.add_error("confirm_password", "Passwords do not match.")
        if data.get("username"): data["username_key"]=data["username"].lower()
        if data.get("email"): data["email_key"]=data["email"].lower()
        return data

class LoginForm(forms.Form):
    identifier=forms.CharField(label="Email or username"); password=forms.CharField(widget=forms.PasswordInput)

class MemberRequestForm(forms.Form):
    full_name=forms.CharField(max_length=100,label="Full name")
    username=forms.RegexField(r"^[A-Za-z0-9_.-]{3,30}$",max_length=30,error_messages={"invalid":"Use 3–30 letters, digits, dots, underscores or hyphens."})
    email=forms.EmailField(max_length=254)
    city=forms.CharField(max_length=80)
    reason=forms.CharField(max_length=500,label="Why would you like to join?",widget=forms.Textarea)
    password=forms.CharField(min_length=10,widget=forms.PasswordInput)
    confirm_password=forms.CharField(label="Confirm password",widget=forms.PasswordInput)
    def clean(self):
        data=super().clean()
        if data.get("password") and data.get("password")!=data.get("confirm_password"):
            self.add_error("confirm_password","Passwords do not match.")
        if data.get("username"): data["username_key"]=data["username"].strip().lower()
        if data.get("email"): data["email_key"]=data["email"].strip().lower()
        return data

class HttpHttpsURLField(forms.URLField):
    default_validators=[URLValidator(schemes=["http","https"])]
class PasswordChangeForm(forms.Form):
    current_password=forms.CharField(label="Current password",widget=forms.PasswordInput)
    new_password=forms.CharField(label="New password",min_length=10,widget=forms.PasswordInput)
    confirm_password=forms.CharField(label="Confirm new password",widget=forms.PasswordInput)
    def clean(self):
        data=super().clean()
        if data.get("new_password") and data.get("new_password")!=data.get("confirm_password"):
            self.add_error("confirm_password","The new passwords do not match.")
        return data

class ProfileForm(forms.Form):
    full_name=forms.CharField(max_length=100); email=forms.EmailField(max_length=254); city=forms.CharField(max_length=80); bio=forms.CharField(max_length=500, required=False, widget=forms.Textarea); photo=forms.ImageField(required=False)

class SkillForm(forms.Form):
    kind=forms.ChoiceField(choices=[("teach","I can teach"),("learn","I want to learn")]); name=forms.CharField(max_length=80); category=forms.CharField(max_length=60); level=forms.ChoiceField(choices=[("Beginner","Beginner"),("Intermediate","Intermediate"),("Advanced","Advanced")]); description=forms.CharField(max_length=400, required=False, widget=forms.Textarea)

class AddSkillForm(SkillForm):
    description=forms.CharField(max_length=400, widget=forms.Textarea)

class ExchangeForm(forms.Form):
    requested_skill=forms.ChoiceField(label="Skill you want to learn",choices=())
    offered_skill=forms.ChoiceField(label="Skill you can teach in return",choices=())
    message=forms.CharField(label="Message to the teacher",max_length=500,required=False,widget=forms.Textarea(attrs={"rows":4,"placeholder":"Introduce yourself and share what you hope to learn."}))

class SessionForm(forms.Form):
    starts_at=forms.DateTimeField(label="Date and time",widget=forms.DateTimeInput(attrs={"type":"datetime-local"}, format="%Y-%m-%dT%H:%M"), input_formats=["%Y-%m-%dT%H:%M"])
    meeting_url=HttpHttpsURLField(label="Online meeting link (optional)",max_length=500,required=False,help_text="Use a link from the meeting service you and your partner choose.")
    location=forms.CharField(label="Meeting location (optional)",max_length=250,required=False,help_text="For example, a library or campus location.")
    description=forms.CharField(label="Session plan",max_length=500,required=False,widget=forms.Textarea,help_text="What would you like to learn or practice together?")

class ReviewForm(forms.Form):
    rating=forms.IntegerField(min_value=1,max_value=5); text=forms.CharField(max_length=1000, widget=forms.Textarea)
class MessageForm(forms.Form):
    text=forms.CharField(max_length=1000,widget=forms.Textarea(attrs={"rows":3}))

def password_hash(raw): return make_password(raw)
def password_valid(raw, hashed): return check_password(raw, hashed)
