
from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    profile_image = models.ImageField(
        upload_to="profile_images/",
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.user.username}'s Profile"


class SleepRecord(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    date = models.DateField()
    duration = models.FloatField()
    quality = models.CharField(max_length=20)

    # Filled in for sleep that the phone recorded automatically.
    # Records typed in by hand keep source="manual" and no times.
    source = models.CharField(max_length=10, default="manual")
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.date} - {self.duration} hours"
