
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from sleep.views import (
    home,
    login_page,
    signup,
    logout_user,
    dashboard,
    tracking,
    history,
    insights,
    profile,
    tips,
    sleep_records,
    sync_sleep,
    edit_sleep_record,
    delete_sleep_record,
    admin_dashboard,
    admin_records,
    admin_edit_record,
    admin_delete_record,
)


urlpatterns = [
    # Django's built-in administration site
    path("admin/", admin.site.urls),

    # Home and authentication
    path("", home, name="home"),
    path("login/", login_page, name="login"),
    path("signup/", signup, name="signup"),
    path("logout/", logout_user, name="logout"),

    # Normal user pages
    path("dashboard/", dashboard, name="dashboard"),
    path("tracking/", tracking, name="tracking"),
    path("history/", history, name="history"),
    path("insights/", insights, name="insights"),
    path("profile/", profile, name="profile"),
    path("tips/", tips, name="tips"),

    # Automatic tracking (called by the mobile app)
    path("api/sleep/sync/", sync_sleep, name="sync_sleep"),

    # Sleep records
    path("sleep-records/", sleep_records, name="sleep_records"),
    path(
        "sleep-records/<int:record_id>/edit/",
        edit_sleep_record,
        name="edit_sleep_record",
    ),
    path(
        "sleep-records/<int:record_id>/delete/",
        delete_sleep_record,
        name="delete_sleep_record",
    ),

    # Admin dashboard
    path("admin-dashboard/", admin_dashboard, name="admin_dashboard"),

    # Admin sleep records
    path("admin-records/", admin_records, name="admin_records"),
    path(
        "admin-records/<int:record_id>/edit/",
        admin_edit_record,
        name="admin_edit_record",
    ),
    path(
        "admin-records/<int:record_id>/delete/",
        admin_delete_record,
        name="admin_delete_record",
    ),
]

# Serve uploaded profile images during development
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
