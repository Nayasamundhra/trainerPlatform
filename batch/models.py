from django.db import models
from trainer.models import Trainer  # reuse existing Trainer model
from django.core.validators import MinValueValidator, MaxValueValidator

class Batch(models.Model):
    bundle_event = models.CharField(max_length=255)
    course_event = models.CharField(max_length=255)
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE, null=True, blank=True,related_name="batch_entries")
    timing = models.CharField(max_length=100, null=True)
    zoom_id = models.CharField(max_length=255, null=True)
    zoom_link = models.TextField(null=True)
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)
    wd_or_wee = models.CharField(max_length=3,choices=[("WD","Weekday"),("WEE","Weekend")])

    def __str__(self):
        return f"{self.course_event} - {self.trainer.name if self.trainer else 'No Trainer'}"

class StudentFeedback(models.Model):
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE)
    bundle_event = models.TextField()
    course_event = models.CharField(max_length=255)
    submitted_at = models.DateTimeField(auto_now_add=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    rating = models.IntegerField(validators = [MinValueValidator(1), MaxValueValidator(5)])

    def __str__(self):
        return f"{self.trainer.code_name} - {self.course_event} ({self.rating})"

