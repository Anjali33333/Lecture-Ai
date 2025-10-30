from django.urls import path
from django.shortcuts import render
from . import views
from . import views_pdf
from . import views_auth
from . import admin_views
from . import views_profile

urlpatterns = [
    path("", views.landing, name="landing"),
    path("ppt_modern/", lambda request: render(request, "papers/ppt_modern.html"), name="ppt_modern"),
    path("generate_pptx_modern/", views.generate_pptx_modern, name="generate_pptx_modern"),
    path("home/", views.home, name="home"),
    path("generate/", views.generate_paper, name="generate"),
    path("review/", views.review, name="review"),
    path("edit/", views.edit, name="edit"),
    path("save/", views.save_paper, name="save"),
    path("papers/<int:pk>/", views.view_paper, name="view_paper"),
    path("papers/<int:pk>/download/", views_pdf.download_pdf, name="download_pdf"),
    path("my-papers/", views.my_papers, name="my_papers"),
    # Profile URLs
    path("profile/", views_profile.profile_view, name="profile_view"),
    path("profile/edit/", views_profile.edit_profile, name="edit_profile"),
    path("profile/delete-picture/", views_profile.delete_profile_picture, name="delete_profile_picture"),
    # Staff dashboard URLs (use /staff/ prefix to avoid colliding with Django's /admin/)
    path("staff/dashboard/", admin_views.admin_dashboard, name="admin_dashboard"),
    path("staff/user/<int:user_id>/papers/", admin_views.admin_user_papers, name="admin_user_papers"),
    path("staff/user/<int:user_id>/toggle_ban/", admin_views.toggle_ban_user, name="toggle_ban_user"),
    path("staff/report/", admin_views.admin_report, name="admin_report"),
    path("staff/report/pdf/", admin_views.admin_report_pdf, name="admin_report_pdf"),
    path("staff/reminder/add/", admin_views.add_reminder, name="add_reminder"),
    path("staff/reminder/<int:reminder_id>/delete/", admin_views.delete_reminder, name="delete_reminder"),
    path("staff/reminder/<int:reminder_id>/dismiss/", admin_views.dismiss_reminder, name="dismiss_reminder"),
    path("ppt/", views.ppt_generator, name="ppt_generator"),
    path("generate_ppt/", views.generate_ppt, name="generate_ppt"),
    path("generate_pptx_download/", views.generate_pptx_download, name="generate_pptx_download"),
    path("papers/<int:pk>/download_pptx/", views.download_pptx_from_paper, name="download_pptx_from_paper"),
    # Task Generator URLs
    path("tasks/", views.task_generator, name="task_generator"),
    path("generate_tasks/", views.generate_tasks, name="generate_tasks"),
    path("download_tasks_pdf/", views.download_tasks_pdf, name="download_tasks_pdf"),
    path("register/", views_auth.register, name="register"),
    path("login/", views_auth.login_view, name="login"),
    path("logout/", views_auth.logout_view, name="logout"),
    path("forgot-password/", views_auth.forgot_password, name="forgot_password"),
    path("password-reset/<uidb64>/<token>/", views_auth.password_reset_confirm, name="password_reset_confirm"),
    # Debug routes
    path("debug-reminders/", lambda request: render(request, "papers/debug_reminders.html"), name="debug_reminders"),
    path("test-popup/", lambda request: render(request, "papers/test_popup.html"), name="test_popup"),
    path("test-todo/", admin_views.test_todo, name="test_todo"),
]
