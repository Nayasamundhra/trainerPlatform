from django import forms
from .models import StudentFeedback

class StudentFeedbackForm(forms.ModelForm):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]  # only 1–5 allowed

    # Override the rating field to enforce valid choices
    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect,  # optional, you can still render custom stars in template
    )

    class Meta:
        model = StudentFeedback
        fields = ["email", "phone", "rating"]

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        phone = cleaned_data.get("phone")

        if not email and not phone:
            raise forms.ValidationError("Either Email or Phone number is required.")

        return cleaned_data

