from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from core import views

urlpatterns = [
 path("", views.home, name="home"), path("about/", views.about, name="about"),
 path("register/", views.register, name="register"), path("membership/request/", views.request_membership, name="request_membership"), path("membership/request/received/", views.membership_request_received, name="membership_request_received"), path("login/", views.login_view, name="login"), path("admin-login/", views.admin_login_view, name="admin_login"), path("logout/", views.logout_view, name="logout"),
 path("dashboard/", views.dashboard, name="dashboard"), path("profile/", views.profile, name="profile"), path("profile/edit/", views.edit_profile, name="edit_profile"), path("settings/", views.account_settings, name="settings"), path("u/<str:user_id>/", views.public_profile, name="public_profile"),
 path("skill/<str:skill_id>/", views.skill_detail, name="skill_detail"),
 path("skills/", views.skills, name="skills"), path("skills/add/", views.add_skill, name="add_skill"), path("skills/<str:skill_id>/edit/", views.edit_skill, name="edit_skill"), path("skills/<str:skill_id>/delete/", views.delete_skill, name="delete_skill"),
 path("discover/", views.discover, name="discover"), path("requests/", views.requests_page, name="requests"), path("requests/new/<str:user_id>/", views.send_request, name="send_request"), path("requests/<str:request_id>/<str:action>/", views.request_action, name="request_action"),
 path("sessions/", views.sessions_page, name="sessions"), path("sessions/<str:session_id>/<str:action>/", views.session_action, name="session_action"), path("reviews/", views.reviews_page, name="reviews"), path("messages/", views.messages_page, name="messages"), path("messages/<str:exchange_id>/", views.messages_page, name="message_thread"),
 path("admin-panel/", views.admin_dashboard, name="admin_dashboard"), path("admin-panel/users/add/", views.admin_add_user, name="admin_add_user"), path("admin-panel/users/<str:user_id>/<str:action>/", views.admin_user_action, name="admin_user_action"), path("admin-panel/skills/<str:skill_id>/<str:action>/", views.admin_skill_action, name="admin_skill_action"), path("admin-panel/membership-requests/<str:request_id>/<str:action>/", views.admin_membership_request_action, name="admin_membership_request_action"),
]
handler403 = "core.views.error_403"
handler404 = "core.views.error_404"
handler500 = "core.views.error_500"
if settings.DEBUG:
 urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
