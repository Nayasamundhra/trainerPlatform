from django import forms
from trainer.models import Trainer, Task, TaskType, MockInterviewSlot, TrainerSessionFeedback, DoubtSession, ProjectStatusAssignment, Batch
from django.utils import timezone

TIME_SLOTS = [(f"{h:02}:{m:02}", f"{h:02}:{m:02}") for h in range(10, 19) for m in (0, 30)]

# Task Form
class TaskForm(forms.ModelForm):
    task_types = forms.ModelMultipleChoiceField(
        queryset=TaskType.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )
    
    class Meta:
        model = Task
        fields = ['trainer', 'assignment_date', 'expected_end_date', 'link', 'remarks', 'task_types']
        widgets = {
            'assignment_date': forms.DateInput(attrs={'type': 'date'}),
            'expected_end_date': forms.DateInput(attrs={'type': 'date'}),
        }

# Recording Form (using Task model with recording type)
class RecordingForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['trainer', 'assignment_date', 'expected_end_date', 'link', 'remarks']
        widgets = {
            'assignment_date': forms.DateInput(attrs={'type': 'date'}),
            'expected_end_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def save(self, commit=True):
        instance = super().save(commit=commit)
        if commit:
            # Add recording task type
            recording_type, created = TaskType.objects.get_or_create(name='recording')
            instance.task_types.add(recording_type)
        return instance

# Mock interview slots
class SlotInputForm(forms.Form):
    day = forms.DateField(widget=forms.DateInput(attrs={'type':'date'}), label='Date')
    time = forms.ChoiceField(choices=TIME_SLOTS)

# Batch report
class TrainerSessionFeedbackForm(forms.ModelForm):
    class Meta:
        model = TrainerSessionFeedback
        fields = ['date', 'course_event', 'on_time', 'attendees', 'low_ratings', 'remarks']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, trainer, *args, **kwargs):
        valid_batches = kwargs.pop('batches', None)
        super().__init__(*args, **kwargs)
        self.fields['course_event'] = forms.ChoiceField(choices=[])
        if valid_batches:
            self.fields['course_event'].choices = [(b, b) for b in valid_batches]

# Doubt clearing session
class DoubtSessionTrainerForm(forms.ModelForm):
    class Meta:
        model = DoubtSession
        fields = ['participants', 'remarks']
        widgets = {
            'participants': forms.Textarea(attrs={'rows': 3}),
            'remarks': forms.Textarea(attrs={'rows': 3}),
        }

class CSVUploadForm(forms.Form):
    file = forms.FileField()

class ManualDoubtSessionForm(forms.ModelForm):
    subject_choices = [
        ('cds', 'CDS'),
        ('cde', 'CDE'), 
        ('icoe', 'ICOE'),
        ('others', 'Others'),
    ]
    subject = forms.ChoiceField(choices=subject_choices)
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    timing = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time'}))
    
    class Meta:
        model = DoubtSession
        fields = ['trainer', 'subject', 'date', 'timing', 'zoom_link', 'zoom_id', 'password']

class ProjectStatusAssignmentForm(forms.ModelForm):
    class Meta:
        model = ProjectStatusAssignment
        fields = ['date', 'trainer', 'meeting_link', 'account', 'slot_status']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'slot_status': forms.TextInput(attrs={
                'placeholder': '{"8am": "pending", "3pm": "pending", "9pm": "pending"}'
            }),
        }

# OfficeTimes form removed since OfficeTimes model no longer exists
# Replacing with a simple form for time tracking if needed
class TimeTrackingForm(forms.Form):
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=True)
    login_time = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time'}), required=False)
    logout_time = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time'}), required=False)
    leave_type = forms.ChoiceField(choices=[
        ('present', 'Present'),
        ('sick', 'Sick Leave'),
        ('casual', 'Casual Leave'),
        ('earned', 'Earned Leave'),
        ('absent', 'Absent'),
    ], required=True)

    def clean(self):
        cleaned_data = super().clean()
        leave_type = cleaned_data.get('leave_type')
        login_time = cleaned_data.get('login_time')
        logout_time = cleaned_data.get('logout_time')

        # Ensure login and logout time are provided when 'present' is selected
        if leave_type == 'present':
            if not login_time or not logout_time:
                raise forms.ValidationError('For "Present", both login and logout times must be provided.')

        return cleaned_data

class AdminFilterForm(forms.Form):
    # Trainer Dropdown: Show all trainers or choose a specific one
    trainer = forms.ModelChoiceField(
        queryset=Trainer.objects.all(), 
        required=False, 
        empty_label="-- All Trainers --", 
        label="Trainer"
    )
    
    # Date Range: Start Date and End Date for filtering
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}), 
        required=False, 
        label="Start Date"
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}), 
        required=False, 
        label="End Date"
    )
    
    # Task Dropdown: Select the type of information to view
    TASK_CHOICES = [
        ('all_info', 'All Info'),
        ('batches', 'Number of Batches'),
        ('tasks', 'Tasks'),
        ('recordings', 'Pending Recordings'),
        ('mock_slots', 'Mock Slots'),
        ('project_status_calls', 'Status Calls'),
        ('doubt_clearings', 'Doubt Clearing Sessions'),
        ('batch_updates', 'Batch Updates'),
    ]
    task_type = forms.ChoiceField(choices=TASK_CHOICES, required=True, label="Task Type")

# Additional forms for new models
class BatchForm(forms.ModelForm):
    class Meta:
        model = Batch
        fields = ['bundle', 'course_event', 'trainer', 'timing', 'zoom_id', 'zoom_link', 'from_date', 'to_date']
        widgets = {
            'from_date': forms.DateInput(attrs={'type': 'date'}),
            'to_date': forms.DateInput(attrs={'type': 'date'}),
        }

class TaskTypeForm(forms.ModelForm):
    class Meta:
        model = TaskType
        fields = ['name']

# Form for updating task status (for trainers)
class TaskUpdateForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['link', 'remarks']
        widgets = {
            'link': forms.URLInput(attrs={'placeholder': 'Enter submission URL'}),
            'remarks': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Enter any remarks'}),
        }

# Form for updating recording status (for trainers)
class RecordingUpdateForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['link']
        widgets = {
            'link': forms.URLInput(attrs={'placeholder': 'Enter recording URL'}),
        }

# Form for project status update (for trainers)
class ProjectStatusUpdateForm(forms.Form):
    status_8am = forms.ChoiceField(
        choices=[
            ('', 'Select Status'),
            ('done', 'Done'),
            ('pending', 'Pending'),
            ('cancelled', 'Cancelled')
        ],
        required=False,
        label='8 AM Status'
    )
    status_3pm = forms.ChoiceField(
        choices=[
            ('', 'Select Status'),
            ('done', 'Done'),
            ('pending', 'Pending'),
            ('cancelled', 'Cancelled')
        ],
        required=False,
        label='3 PM Status'
    )
    status_9pm = forms.ChoiceField(
        choices=[
            ('', 'Select Status'),
            ('done', 'Done'),
            ('pending', 'Pending'),
            ('cancelled', 'Cancelled')
        ],
        required=False,
        label='9 PM Status'
    )