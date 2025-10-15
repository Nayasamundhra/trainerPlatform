# trainers/models.py
from django.db import models
from django.utils import timezone
from django.core.validators import MaxLengthValidator
from django.utils import timezone

def today_date():
    return timezone.now().date()

# If you use Django >= 3.1, JSONField is available in models
try:
    from django.db.models import JSONField
except ImportError:
    # for older versions you might need from django.contrib.postgres.fields import JSONField
    from django.contrib.postgres.fields import JSONField


class Trainer(models.Model):
    id = models.AutoField(primary_key=True)
    code_name = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=255)
    email_id = models.EmailField(unique=True)
    reporting_manager = models.CharField(max_length=255, null=True, blank=True)

    # convenience: courses assigned (through TrainerCourse)
    courses = models.ManyToManyField('Course', through='TrainerCourse', related_name='trainers')

    def _str_(self):
        return f"{self.code_name} — {self.name}"


class Course(models.Model):
    id = models.AutoField(primary_key=True)
    code = models.CharField(max_length=10, unique=True)  # e.g. CDS, CDE, AIE, CPD, CDA
    name = models.CharField(max_length=255, null=True, blank=True)  # optional human name

    def _str_(self):
        return self.code


class TrainerCourse(models.Model):
    id = models.AutoField(primary_key=True)
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE, related_name='trainer_courses')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='trainer_courses')

    class Meta:
        unique_together = ('trainer', 'course')

    def _str_(self):
        return f"{self.trainer.code_name} ↔ {self.course.code}"


class TaskType(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)  # e.g. recording, ppt, lms_recording, other

    def _str_(self):
        return self.name


class Task(models.Model):
    id = models.AutoField(primary_key=True)
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE, related_name='tasks')
    assignment_date = models.DateField(default=timezone.now)
    expected_end_date = models.DateField(null=True, blank=True)
    link = models.URLField(max_length=500, null=True, blank=True)
    remarks = models.TextField(null=True, blank=True)
    task_types = models.ManyToManyField(TaskType, related_name='tasks')

    def _str_(self):
        return f"Task #{self.id} for {self.trainer.code_name}"


class CourseEvent(models.Model):
    """
    Minimal fields per your spec. You can compute the event-string
    using start_of_week + related Course.code in your app logic if needed.
    """
    id = models.AutoField(primary_key=True)
    code = models.CharField(max_length=3, unique=True)   # e.g. PYF, STA, DEF
    code_num = models.IntegerField()

    # optional: store start_of_week or start_date to compute course_event label
    start_of_week = models.DateField(null=True, blank=True)

    def computed_event_string(self, course: Course):
        """
        Example helper: compute event id like '<YYYYMMDD>_<course.code>'
        (implementation can be customized)
        """
        if self.start_of_week and course and course.code:
            return f"{self.start_of_week.strftime('%Y%m%d')}_{course.code}"
        return f"{self.code}{self.code_num}"

    def _str_(self):
        return f"{self.code}-{self.code_num}"


class Bundle(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)  # e.g. DS_Bundle_A

    def _str_(self):
        return self.name


# Master tables (one per course-bundle type). We keep separate models exactly as your schema.
class CDSMaster(models.Model):
    id = models.AutoField(primary_key=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='cds_masters')
    expected_duration_weeks = models.SmallIntegerField(null=True, blank=True)

    class Meta:
        verbose_name = "CDS Master"

    def _str_(self):
        return f"CDSMaster: {self.course.code}"


class CDAMaster(models.Model):
    id = models.AutoField(primary_key=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='cda_masters')
    expected_duration_weeks = models.SmallIntegerField(null=True, blank=True)

    def _str_(self):
        return f"CDAMaster: {self.course.code}"


class AIEMaster(models.Model):
    id = models.AutoField(primary_key=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='aie_masters')
    expected_duration_weeks = models.SmallIntegerField(null=True, blank=True)

    def _str_(self):
        return f"AIEMaster: {self.course.code}"


class CDEMaster(models.Model):
    id = models.AutoField(primary_key=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='cde_masters')
    expected_duration_weeks = models.SmallIntegerField(null=True, blank=True)

    def _str_(self):
        return f"CDEMaster: {self.course.code}"


class CPDMaster(models.Model):
    id = models.AutoField(primary_key=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='cpd_masters')
    expected_duration_weeks = models.SmallIntegerField(null=True, blank=True)

    def _str_(self):
        return f"CPDMaster: {self.course.code}"


class Batch(models.Model):
    id = models.AutoField(primary_key=True)
    # I normalized to FK to Bundle. If you want plain text bundle_name instead,
    # change to models.CharField(max_length=255).
    bundle = models.ForeignKey(Bundle, on_delete=models.SET_NULL, null=True, blank=True, related_name='batches')
    course_event = models.ForeignKey(CourseEvent, on_delete=models.PROTECT, related_name='batches')
    trainer = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True, related_name='batches')
    timing = models.CharField(max_length=100, null=True, blank=True)
    zoom_id = models.CharField(max_length=255, null=True, blank=True)
    zoom_link = models.TextField(null=True, blank=True)
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)

    def _str_(self):
        return f"Batch #{self.id} ({self.bundle.name if self.bundle else 'NoBundle'})"


class MockInterviewSlot(models.Model):
    id = models.AutoField(primary_key=True)
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE, related_name='mock_slots')
    slot_date = models.DateField()
    time = models.TimeField()
    day = models.CharField(max_length=20, blank=True)  # store/compute for reporting

    class Meta:
        unique_together = ('trainer', 'slot_date', 'time')
        ordering = ['slot_date', 'time']

    def save(self, *args, **kwargs):
        # compute day from slot_date if not explicitly provided
        if self.slot_date and (not self.day or self.day.strip() == ""):
            self.day = self.slot_date.strftime("%A")  # e.g. 'Monday'
        super().save(*args, **kwargs)

    def _str_(self):
        return f"{self.trainer.code_name} - {self.slot_date} @ {self.time}"

class TrainerSessionFeedback(models.Model):
    id = models.AutoField(primary_key=True)
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE, related_name='session_feedbacks')
    date = models.DateField()
    course_event = models.CharField(max_length=100)
    on_time = models.BooleanField(default=True)
    attendees = models.IntegerField(default=0)
    low_ratings = models.IntegerField(default=0)
    remarks = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('trainer', 'date', 'course_event')

    def __str__(self):
        return f"{self.trainer.code_name} - {self.course_event} on {self.date}"


class DoubtSession(models.Model):
    id = models.AutoField(primary_key=True)
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE, related_name='doubt_sessions')
    subject = models.CharField(max_length=255)
    date = models.DateField()
    timing = models.CharField(max_length=100)
    zoom_link = models.URLField(max_length=500, blank=True, null=True)
    zoom_id = models.CharField(max_length=255, blank=True, null=True)
    password = models.CharField(max_length=255, blank=True, null=True)
    participants = models.TextField(blank=True, null=True)
    remarks = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.trainer.code_name} - {self.subject} on {self.date}"


class ProjectStatusAssignment(models.Model):
    id = models.AutoField(primary_key=True)
    date = models.DateField()
    trainer = models.ForeignKey(Trainer, on_delete=models.CASCADE, related_name='project_statuses')
    meeting_link = models.CharField(max_length=500, null=True, blank=True)
    account = models.CharField(max_length=200)  # zoom account used
    slot_status = JSONField(default=dict, blank=True)   # e.g. {"8am": "done", "3pm": "pending"}

    def _str_(self):
        return f"ProjectStatus #{self.id} for {self.trainer.code_name} on {self.date}"


class ZoomAccount(models.Model):
    id = models.AutoField(primary_key=True)
    account_name = models.CharField(max_length=255)
    user_id = models.CharField(max_length=255)   # Zoom user email or id
    password = models.CharField(max_length=255)  # store securely; better to store encrypted or in vault

    def _str_(self):
        return self.account_name