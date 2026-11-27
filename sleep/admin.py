
from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html

from .models import SleepRecord, UserProfile


# Remove Django's default User registration
admin.site.unregister(User)


# Display profile pictures in the main Users section
@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):

    list_display = BaseUserAdmin.list_display + ("profile_picture",)

    def profile_picture(self, obj):
        try:
            profile = obj.profile
        except UserProfile.DoesNotExist:
            return "No picture"

        if profile.profile_image:
            return format_html(
                '<img src="{}" width="45" height="45" '
                'style="border-radius:50%; object-fit:cover;" />',
                profile.profile_image.url
            )

        return "No picture"

    profile_picture.short_description = "Profile Picture"


# Sleep records
@admin.register(SleepRecord)
class SleepRecordAdmin(admin.ModelAdmin):

    list_display = ("id", "user", "date", "duration", "quality")
    list_filter = ("quality", "date")
    search_fields = ("user__username",)
    ordering = ("-date",)


# User profiles
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):

    list_display = ("id", "user", "profile_picture")
    search_fields = ("user__username",)

    readonly_fields = ("profile_picture_preview",)

    fields = (
        "user",
        "profile_image",
        "profile_picture_preview"
    )

    def profile_picture(self, obj):
        if obj.profile_image:
            return format_html(
                '<img src="{}" width="50" height="50" '
                'style="border-radius:50%; object-fit:cover;" />',
                obj.profile_image.url
            )

        return "No picture uploaded"

    profile_picture.short_description = "Profile Picture"

    def profile_picture_preview(self, obj):
        if obj.profile_image:
            return format_html(
                '<img src="{}" width="120" height="120" '
                'style="border-radius:50%; object-fit:cover;" />',
                obj.profile_image.url
            )

        return "No picture uploaded"

    profile_picture_preview.short_description = "Picture Preview"
