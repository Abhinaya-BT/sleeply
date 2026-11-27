
from django import forms
from .models import SleepRecord, UserProfile


class SleepRecordForm(forms.ModelForm):
    class Meta:
        model = SleepRecord
        fields = ["date", "duration", "quality"]

        widgets = {
            "date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "duration": forms.NumberInput(
                attrs={"min": "0.1", "step": "0.1"}
            ),
            "quality": forms.Select(
                choices=[
                    ("Poor", "Poor"),
                    ("Average", "Average"),
                    ("Good", "Good"),
                    ("Excellent", "Excellent"),
                ]
            ),
        }


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ["profile_image"]

        widgets = {
            "profile_image": forms.ClearableFileInput(
                attrs={
                    "accept": "image/jpeg,image/png,image/webp",
                }
            ),
        }

    def clean_profile_image(self):
        image = self.cleaned_data.get("profile_image")

        if not image:
            return image

        # Maximum image size: 5 MB
        max_size = 5 * 1024 * 1024

        if image.size > max_size:
            raise forms.ValidationError(
                "Image size must not exceed 5 MB."
            )

        # Validate permitted extensions
        allowed_extensions = ["jpg", "jpeg", "png", "webp"]

        extension = image.name.rsplit(".", 1)[-1].lower()

        if extension not in allowed_extensions:
            raise forms.ValidationError(
                "Only JPG, JPEG, PNG and WEBP images are allowed."
            )

        # Verify that the uploaded file is a valid image
        from PIL import Image

        try:
            image.seek(0)
            with Image.open(image) as img:
                if img.format not in ["JPEG", "PNG", "WEBP"]:
                    raise forms.ValidationError(
                        "Invalid image format."
                    )
                img.verify()

            image.seek(0)

        except forms.ValidationError:
            raise

        except Exception:
            raise forms.ValidationError(
                "Please upload a valid image file."
            )

        return image
