from django.db import models
from trainer.models import Trainer
class Project(models.Model):
    project_code = models.CharField(max_length=50, primary_key=True)
    name = models.CharField(max_length=200, blank=True, null=True)
    data_description = models.TextField(blank=True, null=True)
    links = models.URLField(blank=True, null=True)
    course = models.CharField(max_length=10)  # cds or cda

    class Meta:
        unique_together=("project_code","course")

    def __str__(self):
        return f"{self.project_code} - {self.name}"

class Team(models.Model):
    team_id = models.CharField(max_length=50)
    student_name = models.CharField(max_length=200)
    student_email = models.EmailField(unique=True)   # one row per student

    def __str__(self):
        return f"{self.student_name} ({self.student_email}) - {self.team_id}"

class ProjectSubmission(models.Model):
    STATUS_CHOICES = [
        ('accepted', 'Accepted'),
        ('evaluated', 'Evaluated'),
        ('done', 'Done'),
    ]

    '''Status	Meaning
      accepted	Passed all validation; waiting for nightly evaluation
      evaluated	Evaluated by Gemini; stored feedback ready for trainer review
      complete	Trainer reviewed and finalized feedback to student'''

    name = models.CharField(max_length=200)
    email = models.EmailField()
    team_id = models.CharField(max_length=50)
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    drive_link = models.URLField()
    evaluation_summary = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="accepted")
    submitted_at = models.DateTimeField(auto_now_add=True)
    trainer = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.email}) - {self.project.project_code}"


