
import json
from datetime import datetime, timedelta, timezone as dt_timezone

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie

from .models import SleepRecord, UserProfile
from .forms import SleepRecordForm, UserProfileForm
from .analysis import (
    MAX_SESSION_HOURS,
    MIN_SESSION_HOURS,
    analyze,
    estimate_quality,
    merge_sessions,
)

# Most sessions the app may upload in one request (about two weeks).
MAX_SESSIONS_PER_SYNC = 20


# HOME PAGE
def home(request):
    return render(request, "home.html")


# LOGIN
def login_page(request):

    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("admin_dashboard")

        return redirect("dashboard")

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:
            messages.error(request, "Please enter both username and password.")
            return render(request, "index.html")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)

            if user.is_staff:
                return redirect("admin_dashboard")

            return redirect("dashboard")

        messages.error(request, "Invalid username or password.")

    return render(request, "index.html")


# SIGN UP
def signup(request):

    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("admin_dashboard")

        return redirect("dashboard")

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not username or not email or not password or not confirm_password:
            messages.error(request, "All fields are required.")
            return render(request, "signup.html")

        if len(username) > 150:
            messages.error(request, "Username cannot exceed 150 characters.")
            return render(request, "signup.html")

        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Please enter a valid email address.")
            return render(request, "signup.html")

        if User.objects.filter(username__iexact=username).exists():
            messages.error(request, "Username already exists. Please choose another.")
            return render(request, "signup.html")

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "This email address is already registered.")
            return render(request, "signup.html")

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, "signup.html")

        if len(password) < 8:
            messages.error(request, "Password must contain at least 8 characters.")
            return render(request, "signup.html")

        new_user = User(username=username, email=email)

        try:
            validate_password(password, user=new_user)
        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)

            return render(request, "signup.html")

        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        messages.success(request, "Account created successfully. Please log in.")
        return redirect("login")

    return render(request, "signup.html")


# LOGOUT
@login_required(login_url="/login/")
@require_POST
def logout_user(request):

    logout(request)

    messages.success(
        request,
        "You have been logged out successfully."
    )

    return redirect("home")


# NORMAL USER DASHBOARD
@login_required(login_url="/login/")
@ensure_csrf_cookie
def dashboard(request):

    user_profile, created = UserProfile.objects.get_or_create(
        user=request.user
    )

    records = SleepRecord.objects.filter(
        user=request.user
    ).order_by("-date")

    total_records = records.count()

    total_hours = sum(
        record.duration for record in records
    )

    average_duration = (
        round(total_hours / total_records, 1)
        if total_records else 0
    )

    return render(
        request,
        "dashboard.html",
        {
            "profile": user_profile,
            "records": records[:5],
            "total_records": total_records,
            "total_hours": round(total_hours, 1),
            "average_duration": average_duration,
        }
    )


# SLEEP TRACKING PAGE
@login_required(login_url="/login/")
@ensure_csrf_cookie
def tracking(request):

    auto_records = SleepRecord.objects.filter(
        user=request.user,
        source="auto"
    ).order_by("-date")

    return render(
        request,
        "tracking.html",
        {
            "auto_count": auto_records.count(),
            "last_auto": auto_records.first(),
        }
    )


# USER SLEEP HISTORY
@login_required(login_url="/login/")
def history(request):

    records = SleepRecord.objects.filter(
        user=request.user
    ).order_by("-date")

    return render(
        request,
        "history.html",
        {"records": records}
    )


# USER: CREATE AND VIEW OWN RECORDS WITH PAGINATION
@login_required(login_url="/login/")
def sleep_records(request):

    if request.method == "POST":
        form = SleepRecordForm(request.POST)

        if form.is_valid():
            record = form.save(commit=False)
            record.user = request.user
            record.save()

            messages.success(request, "Sleep record added successfully!")
            return redirect("sleep_records")

    else:
        form = SleepRecordForm()

    records = SleepRecord.objects.filter(
        user=request.user
    ).order_by("-date")

    paginator = Paginator(records, 5)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "sleep_records.html",
        {
            "records": page_obj,
            "page_obj": page_obj,
            "form": form
        }
    )


# USER: EDIT OWN RECORD
@login_required(login_url="/login/")
def edit_sleep_record(request, record_id):

    record = get_object_or_404(
        SleepRecord,
        id=record_id,
        user=request.user
    )

    if request.method == "POST":
        form = SleepRecordForm(request.POST, instance=record)

        if form.is_valid():
            form.save()
            messages.success(request, "Sleep record updated successfully!")
            return redirect("sleep_records")

    else:
        form = SleepRecordForm(instance=record)

    return render(
        request,
        "edit_sleep_record.html",
        {
            "form": form,
            "record": record
        }
    )


# USER: DELETE OWN RECORD
@login_required(login_url="/login/")
@require_POST
def delete_sleep_record(request, record_id):

    record = get_object_or_404(
        SleepRecord,
        id=record_id,
        user=request.user
    )

    record.delete()

    messages.success(request, "Sleep record deleted successfully!")
    return redirect("sleep_records")


# INSIGHTS
@login_required(login_url="/login/")
@ensure_csrf_cookie
def insights(request):

    records = SleepRecord.objects.filter(
        user=request.user
    ).order_by("-date")[:60]

    report = analyze([_record_to_night(record) for record in records])

    return render(request, "insights.html", {"report": report})


def _record_to_night(record):
    """Convert a SleepRecord into the plain dict used by sleep.analysis."""

    return {
        "date": record.date,
        "duration": record.duration,
        "start": (
            timezone.localtime(record.start_time)
            if record.start_time else None
        ),
        "end": (
            timezone.localtime(record.end_time)
            if record.end_time else None
        ),
        "source": record.source,
    }


# AUTOMATIC TRACKING: RECEIVE SLEEP DETECTED BY THE PHONE
@login_required(login_url="/login/")
@require_POST
def sync_sleep(request):
    """
    The mobile app posts the sleep sessions it detected:

        {"sessions": [{"startMs": 1764716400000, "endMs": 1764743400000}]}

    Times are Unix epoch milliseconds. One automatic record is stored per
    wake-up date; sending the same night again updates it instead of
    creating a duplicate.
    """

    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    raw_sessions = payload.get("sessions") if isinstance(payload, dict) else None

    if (
        not isinstance(raw_sessions, list)
        or len(raw_sessions) > MAX_SESSIONS_PER_SYNC
    ):
        return JsonResponse(
            {"error": "Expected a list of at most "
                      f"{MAX_SESSIONS_PER_SYNC} sessions."},
            status=400
        )

    now = timezone.now()
    chunks = []
    rejected = 0

    for item in raw_sessions:

        try:
            start = datetime.fromtimestamp(
                int(item["startMs"]) / 1000, tz=dt_timezone.utc
            )
            end = datetime.fromtimestamp(
                int(item["endMs"]) / 1000, tz=dt_timezone.utc
            )
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            rejected += 1
            continue

        hours = (end - start).total_seconds() / 3600

        if (
            end <= start
            or end > now + timedelta(minutes=5)
            or hours < MIN_SESSION_HOURS
            or hours > MAX_SESSION_HOURS
        ):
            rejected += 1
            continue

        chunks.append((start, end))

    created = 0
    updated = 0
    unchanged = 0

    for start, end in merge_sessions(chunks):

        hours = (end - start).total_seconds() / 3600

        if hours > MAX_SESSION_HOURS:
            rejected += 1
            continue

        wake_date = timezone.localtime(end).date()

        values = {
            "duration": round(hours, 2),
            "quality": estimate_quality(
                hours, timezone.localtime(start)
            ),
            "start_time": start,
            "end_time": end,
        }

        record = SleepRecord.objects.filter(
            user=request.user,
            source="auto",
            date=wake_date
        ).first()

        if record is None:
            SleepRecord.objects.create(
                user=request.user,
                source="auto",
                date=wake_date,
                **values
            )
            created += 1

        elif (
            record.start_time != start
            or record.end_time != end
        ):
            for field, value in values.items():
                setattr(record, field, value)
            record.save()
            updated += 1

        else:
            unchanged += 1

    return JsonResponse(
        {
            "created": created,
            "updated": updated,
            "unchanged": unchanged,
            "rejected": rejected,
        }
    )


# PROFILE: VIEW AND MANAGE PROFILE IMAGE
@login_required(login_url="/login/")
def profile(request):

    user_profile, created = UserProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":

        if request.POST.get("action") == "remove_picture":

            if user_profile.profile_image:
                user_profile.profile_image.delete(save=False)
                user_profile.profile_image = None
                user_profile.save()

            messages.success(request, "Profile picture removed successfully.")
            return redirect("profile")

        form = UserProfileForm(
            request.POST,
            request.FILES,
            instance=user_profile
        )

        if form.is_valid():

            old_image = user_profile.profile_image

            updated_profile = form.save(commit=False)
            updated_profile.user = request.user
            updated_profile.save()

            if (
                old_image
                and old_image.name
                and old_image.name != updated_profile.profile_image.name
            ):
                old_image.delete(save=False)

            messages.success(request, "Profile picture updated successfully!")
            return redirect("profile")

        messages.error(request, "Please correct the errors below.")

    else:
        form = UserProfileForm(instance=user_profile)

    return render(
        request,
        "profile.html",
        {
            "profile": user_profile,
            "form": form,
            "user": request.user,
        }
    )


# SLEEP TIPS
@login_required(login_url="/login/")
def tips(request):
    return render(request, "tips.html")


# ADMIN: DASHBOARD
@staff_member_required(login_url="/login/")
def admin_dashboard(request):

    total_users = User.objects.filter(
        is_staff=False,
        is_superuser=False
    ).count()

    total_records = SleepRecord.objects.count()

    return render(
        request,
        "admin_dashboard.html",
        {
            "total_users": total_users,
            "total_records": total_records,
        }
    )


# ADMIN: VIEW ALL RECORDS AND CREATE RECORD WITH PAGINATION
@staff_member_required(login_url="/login/")
def admin_records(request):

    users = User.objects.all().order_by("username")

    if request.method == "POST":

        form = SleepRecordForm(request.POST)
        user_id = request.POST.get("user_id")

        selected_user = User.objects.filter(
            id=user_id,
            is_staff=False,
            is_superuser=False
        ).first() if user_id else None

        if not selected_user:
            messages.error(request, "Please select a valid normal user.")

        if form.is_valid() and selected_user:

            record = form.save(commit=False)
            record.user = selected_user
            record.save()

            messages.success(request, "Sleep record created successfully!")
            return redirect("admin_records")

    else:
        form = SleepRecordForm()

    records = SleepRecord.objects.select_related(
        "user"
    ).all().order_by("-date")

    paginator = Paginator(records, 5)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "admin_records.html",
        {
            "records": page_obj,
            "page_obj": page_obj,
            "form": form,
            "users": users
        }
    )


# ADMIN: EDIT ANY RECORD
@staff_member_required(login_url="/login/")
def admin_edit_record(request, record_id):

    record = get_object_or_404(SleepRecord, id=record_id)
    users = User.objects.all().order_by("username")

    if request.method == "POST":

        form = SleepRecordForm(request.POST, instance=record)
        user_id = request.POST.get("user_id")

        selected_user = User.objects.filter(
            id=user_id,
            is_staff=False,
            is_superuser=False
        ).first() if user_id else None

        if not selected_user:
            messages.error(request, "Please select a valid normal user.")

        if form.is_valid() and selected_user:

            updated_record = form.save(commit=False)
            updated_record.user = selected_user
            updated_record.save()

            messages.success(request, "Sleep record updated successfully!")
            return redirect("admin_records")

    else:
        form = SleepRecordForm(instance=record)

    return render(
        request,
        "admin_edit_record.html",
        {
            "form": form,
            "record": record,
            "users": users
        }
    )


# ADMIN: DELETE ANY RECORD
@staff_member_required(login_url="/login/")
@require_POST
def admin_delete_record(request, record_id):

    record = get_object_or_404(SleepRecord, id=record_id)
    record.delete()

    messages.success(request, "Sleep record deleted successfully!")
    return redirect("admin_records")
