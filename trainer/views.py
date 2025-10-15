from calendar import monthrange
from datetime import timedelta
from django.views.decorators.csrf import csrf_protect
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, redirect
from .forms import *
from trainer.models import Trainer, Task, TaskType, MockInterviewSlot, TrainerSessionFeedback, DoubtSession, ProjectStatusAssignment, CourseEvent, Bundle, Batch
from batch.models import Batch as OldBatch  # Keep old import for compatibility if needed
from trainer.views import *
from batch.views import *
from evaluation.models import *
from django.db.models import Q
from django.http import JsonResponse
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth import authenticate, login
from django.contrib import messages
import json
from django.utils import timezone
from .forms import *
import csv
from django.views.decorators.csrf import csrf_exempt
from datetime import date
from datetime import datetime
import datetime
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from collections import defaultdict
from io import TextIOWrapper
from django.utils.dateparse import parse_date, parse_time
from collections import defaultdict
from django.utils.dateparse import parse_time
from django.db import models

@staff_member_required
def home(request):
    if request.user.is_superuser:
        trainers = Trainer.objects.all()

        # Default data setup
        dashboard_data = []
        batch_chart_labels = []
        batch_chart_data = []
        recording_chart_labels = []
        recording_chart_data = []

        # Process the filter form
        form = AdminFilterForm(request.POST or None)

        if form.is_valid():
            # Get the selected form data
            trainer = form.cleaned_data.get('trainer')
            start_date = form.cleaned_data.get('start_date')
            end_date = form.cleaned_data.get('end_date')
            task_type = form.cleaned_data.get('task_type')

            # Filter data based on the selected task and date range
            if trainer:
                trainers = [trainer]  # Filter by the specific trainer
            else:
                trainers = Trainer.objects.all()  # Show all trainers if none is selected

            # Filter by date range if provided
            today = date.today()
            if start_date and end_date:
                # Ensure start date is before end date
                if start_date > end_date:
                    messages.error(request, "Start date cannot be later than end date.")
                    return redirect('home')
            else:
                if not start_date and not end_date:
                    start_date = date(today.year,today.month,1)
                    end_date = today
                elif not start_date:
                    start_date = date(today.year, today.month,1)
                elif not end_date:
                    end_date = today
            # Logic for fetching task-specific data
            if task_type == 'all_info':
                # All data summary
                for trainer in trainers:
                    batch_count = Batch.objects.filter(trainer=trainer,from_date__lte=end_date,to_date__gte=start_date).values('course_event').distinct().count()
                    # Updated: No more YoutubeRecordings model, using Task for recordings
                    pending_recordings = Task.objects.filter(
                        trainer=trainer, 
                        task_types__name='recording'
                    ).count()
                    task_count = Task.objects.filter(trainer=trainer).count()
                    # Updated: No more OfficeTimes model
                    office_times_count = 0  # OfficeTimes model removed
                    mock_slots_count = MockInterviewSlot.objects.filter(trainer=trainer).count()
                    project_status_call_count = ProjectStatusAssignment.objects.filter(trainer=trainer).count()
                    doubt_clearings_count = DoubtSession.objects.filter(trainer=trainer).count()
                    batch_updates_count = Batch.objects.filter(trainer=trainer).count()

                    dashboard_data.append({
                        'trainer': trainer,
                        'batch_count': batch_count,
                        'pending_recordings': pending_recordings,
                        'task_count': task_count,
                        'office_times_count': office_times_count,
                        'mock_slots_count': mock_slots_count,
                        'project_status_call_count': project_status_call_count,
                        'doubt_clearings_count': doubt_clearings_count,
                        'batch_updates_count': batch_updates_count,
                    })

                    batch_chart_labels.append(trainer.name)
                    batch_chart_data.append(batch_count)

                    recording_chart_labels.append(trainer.name)
                    recording_chart_data.append(pending_recordings)

            elif task_type == 'batches':
                # Filter by batches
                for trainer in trainers:
                    batch_count = Batch.objects.filter(trainer=trainer).values('course_event').distinct().count()
                    dashboard_data.append({
                        'trainer': trainer,
                        'batch_count': batch_count,
                    })

                    batch_chart_labels.append(trainer.name)
                    batch_chart_data.append(batch_count)

            elif task_type == 'tasks':
                # Filter by tasks
                for trainer in trainers:
                    task_count = Task.objects.filter(trainer=trainer).count()
                    dashboard_data.append({
                        'trainer': trainer,
                        'task_count': task_count,
                    })

            elif task_type == 'recordings':
                # Filter by pending recordings - now using Task model with recording task type
                for trainer in trainers:
                    pending_recordings = Task.objects.filter(
                        trainer=trainer, 
                        task_types__name='recording'
                    ).count()
                    dashboard_data.append({
                        'trainer': trainer,
                        'pending_recordings': pending_recordings,
                    })

            elif task_type == 'office_timings':
                # Updated: OfficeTimes model removed
                for trainer in trainers:
                    office_times_count = 0
                    dashboard_data.append({
                        'trainer': trainer,
                        'office_times_count': office_times_count,
                    })

            elif task_type == 'mock_slots':
                # Filter by mock interview slots
                for trainer in trainers:
                    mock_slots_count = MockInterviewSlot.objects.filter(trainer=trainer).count()
                    dashboard_data.append({
                        'trainer': trainer,
                        'mock_slots_count': mock_slots_count,
                    })

            elif task_type == 'project_status_calls':
                # Filter by project status calls
                for trainer in trainers:
                    project_status_call_count = ProjectStatusAssignment.objects.filter(trainer=trainer).count()
                    dashboard_data.append({
                        'trainer': trainer,
                        'project_status_call_count': project_status_call_count,
                    })

            elif task_type == 'doubt_clearings':
                # Filter by doubt clearing sessions
                for trainer in trainers:
                    doubt_clearings_count = DoubtSession.objects.filter(trainer=trainer).count()
                    dashboard_data.append({
                        'trainer': trainer,
                        'doubt_clearings_count': doubt_clearings_count,
                    })

            elif task_type == 'batch_updates':
                # Filter by batch updates
                for trainer in trainers:
                    batch_updates_count = Batch.objects.filter(trainer=trainer).count()
                    dashboard_data.append({
                        'trainer': trainer,
                        'batch_updates_count': batch_updates_count,
                    })

            return render(request, "home.html", {
                "form": form,
                "dashboard_data": dashboard_data,
                "batch_chart_labels": batch_chart_labels,
                "batch_chart_data": batch_chart_data,
                "recording_chart_labels": recording_chart_labels,
                "recording_chart_data": recording_chart_data,
                "task_type":task_type,
            })
        return render(request,"home.html",{"form":form,"dashboard_data":[],"batch_chart_labels":[],"batch_chart_data":[],"recording_chart_labels":[],"recording_chart_data":[],"task_type":"",})
    else:
        return redirect("user_panel")

@staff_member_required
def user_panel(request):
    # User Group: Show only trainers assigned to the user
    try:
        trainer = Trainer.objects.get(code_name=request.user.username)
    except Trainer.DoesNotExist:
        return HttpResponse("No trainer found for logged user.")
    today = datetime.datetime.today()
    days_to_last_saturday = today.weekday()-5
    if days_to_last_saturday<0:  #If days are negative, we add 7 to move backward by a week
        days_to_last_saturday+=7
    last_saturday =  today - timedelta(days = days_to_last_saturday)
    this_friday = last_saturday + timedelta(days=6)

    batches = Batch.objects.filter(trainer=trainer,from_date__gte=last_saturday.date(),to_date__lte=this_friday.date())
    # Updated: Batch model structure changed
    grouped_batches = defaultdict(lambda:{'bundles':set(),'zoom_id':'','zoom_link':''})
    for batch in batches:
        ce = batch.course_event
        if batch.bundle:
            grouped_batches[ce]['bundles'].add(batch.bundle.name)
        if not grouped_batches[ce]['zoom_id']:
            grouped_batches[ce]['zoom_id'] = batch.zoom_id
        if not grouped_batches[ce]['zoom_link']:
            grouped_batches[ce]['zoom_link'] = batch.zoom_link
    
    #Creating unique batch list for this week
    unique_batches = []
    for course_event, data in grouped_batches.items():
        unique_batches.append({
            'course_event': course_event,
            'bundles': ', '.join(sorted(data['bundles'])),
            'zoom_id': data['zoom_id'],
            'zoom_link': data['zoom_link']
        })
    
    # Updated: ProjectSubmission model might not exist in new schema
    projects = []  # ProjectSubmission model removed from new schema
    tasks = Task.objects.filter(Q(trainer=trainer))  # Removed status filter as status field removed
    # Updated: Recordings are now part of Task model
    recordings = Task.objects.filter(
        Q(trainer=trainer) & 
        Q(task_types__name='recording')
    )
    
    return render(request, 'trainer/user_panel.html', {
        'trainer': trainer,
        'batches': unique_batches, 
        'projects': projects, 
        'tasks': tasks, 
        'recordings': recordings
    })

@csrf_exempt  # You can remove this if you want CSRF protection
@login_required
def show_task(request):
    try:
        trainer = Trainer.objects.get(code_name=request.user)
        tasks = Task.objects.filter(trainer=trainer)
    except Trainer.DoesNotExist:
        tasks = []

    if request.method == "POST":
        task_id = request.POST.get("task_id")
        # Updated: Status field removed from Task model
        # Just update link and remarks if needed
        task = Task.objects.filter(id=task_id, trainer=trainer).first()
        if task:
            new_link = request.POST.get("link")
            new_remarks = request.POST.get("remarks")
            if new_link:
                task.link = new_link
            if new_remarks:
                task.remarks = new_remarks
            task.save()
        return redirect("show_task")

    return render(request, "trainer/show_task.html", {"tasks": tasks})

@csrf_exempt  # This is for allowing POST requests without CSRF token in development
@login_required
def update_task_status(request):
    if request.method == 'POST':
        try:
            # Get the data from the request body
            data = json.loads(request.body)
            task_id = data.get('task_id')
            # Status field removed - updating link and remarks instead
            submission_url = data.get('submission_url', None)
            remarks = data.get('remarks', None)

            # Fetch the task object
            task = Task.objects.get(id=task_id)

            # Update task details
            if submission_url:
                task.link = submission_url
            if remarks:
                task.remarks = remarks

            # Save the changes
            task.save()

            return JsonResponse({'success': True, 'message': 'Task updated successfully!'})

        except Task.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Task not found!'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)

    return JsonResponse({'success': False, 'message': 'Invalid request method!'}, status=400)

@csrf_exempt  # This is for allowing POST requests without CSRF token in development
@login_required
def update_recording_status(request):
    if request.method == 'POST':
        try:
            # Get the data from the request body
            data = json.loads(request.body)
            recording_id = data.get('recording_id')
            # Updated: Recordings are now Tasks with recording type
            submission_status = data.get('status')  # This might not be applicable anymore
            submission_url = data.get('submission_url', None)

            # Fetch the task object (recording is now a task)
            recording_task = Task.objects.get(id=recording_id)

            # Update recording details
            if submission_url:
                recording_task.link = submission_url
            # Save the changes
            recording_task.save()

            return JsonResponse({'success': True, 'message': 'Recording updated successfully!'})

        except Task.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Recording not found!'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)

    return JsonResponse({'success': False, 'message': 'Invalid request method!'}, status=400)

@csrf_exempt
@login_required
def update_office_times(request, trainer_name):
    # Updated: OfficeTimes model has been removed
    trainer = Trainer.objects.filter(code_name=request.user).first()
    messages.info(request, "Office times functionality is currently unavailable due to system updates.")
    return redirect('user_panel')

def superuser_required(view_func):
    decorated_view_func = user_passes_test(lambda u: u.is_superuser)(view_func)
    return decorated_view_func

@login_required
@superuser_required
def assign_task(request):
    trainers = Trainer.objects.all()
    task_types = TaskType.objects.all()

    if request.method == "POST":
        trainer_id = request.POST.get("trainer_id")
        assignment_date = request.POST.get("assignment_date")
        expected_end_date = request.POST.get("expected_end_date")
        link = request.POST.get("link", "")
        remarks = request.POST.get("remarks", "")
        task_type_ids = request.POST.getlist("task_types")  # Multiple task types

        trainer = Trainer.objects.get(id=trainer_id)
        task = Task.objects.create(
            trainer=trainer,
            assignment_date=assignment_date,
            expected_end_date=expected_end_date,
            link=link,
            remarks=remarks
        )
        
        # Add task types
        for type_id in task_type_ids:
            task_type = TaskType.objects.get(id=type_id)
            task.task_types.add(task_type)

        return redirect("assign_task")

    return render(request, "assign_task.html", {
        "trainers": trainers,
        "task_types": task_types
    })

@login_required
@superuser_required
def assign_youtube_recordings(request):
    trainers = Trainer.objects.all()
    recording_task_type, created = TaskType.objects.get_or_create(name='recording')

    if request.method == "POST":
        if 'csv_file' in request.FILES:
            csv_file = request.FILES['csv_file']
            try:
                decoded_file = TextIOWrapper(csv_file.file, encoding='utf-8')
                reader = csv.DictReader(decoded_file)
                count = 0
                for row in reader:
                    trainer = Trainer.objects.filter(code_name=row['trainer_code_name']).first()
                    if not trainer:
                        messages.warning(request, f"Trainer '{row['trainer_code_name']}' not found. Row skipped")
                        continue
                    
                    # Create task with recording type
                    task = Task.objects.create(
                        trainer=trainer,
                        assignment_date=row.get('assignment_date'),
                        expected_end_date=row.get('expected_end_date'),
                        link=row.get('link', ''),
                        remarks=row.get('topic', '')  # Using topic as remarks
                    )
                    task.task_types.add(recording_task_type)
                    count += 1
                messages.success(request, f"{count} recording tasks assigned from CSV.")
            except Exception as e:
                messages.error(request, f"Error processing CSV: {str(e)}. Kindly check date formats especially")
            return redirect("assign_youtube_recordings")
        else:
            trainer_id = request.POST.get("trainer_id")
            topic = request.POST.get("topic")
            assignment_date = request.POST.get("assignment_date")
            expected_end_date = request.POST.get("expected_end_date")
            link = request.POST.get("link", "")

            try:
                trainer = Trainer.objects.get(id=trainer_id)
                task = Task.objects.create(
                    trainer=trainer,
                    assignment_date=assignment_date,
                    expected_end_date=expected_end_date,
                    link=link,
                    remarks=topic
                )
                task.task_types.add(recording_task_type)
                messages.success(request, "Recording task assigned successfully.")
            except Trainer.DoesNotExist:
                messages.error(request, "Trainer Not Found")

            return redirect("assign_youtube_recordings")

    return render(request, "assign_youtube_recordings.html", {"trainers": trainers})

@login_required
def show_youtube_recordings(request):
    try:
        trainer = Trainer.objects.get(code_name=request.user)
        # Get tasks that are recordings
        recording_task_type = TaskType.objects.filter(name='recording').first()
        recordings = Task.objects.filter(trainer=trainer, task_types=recording_task_type)
    except Trainer.DoesNotExist:
        recordings = []

    if request.method == "POST":
        recording_id = request.POST.get("recording_id")
        recording_link = request.POST.get("recording_link")
        Task.objects.filter(id=recording_id, trainer=trainer).update(
            link=recording_link
        )
        return redirect("show_youtube_recordings")

    return render(request, "trainer/show_youtube_recordings.html", {"recordings": recordings})

@login_required
def submit_session_feedback(request):
    try:
        trainer = Trainer.objects.get(code_name=request.user.username)
    except Trainer.DoesNotExist:
        return HttpResponse("Trainer not found.")
    
    print("Current logged in user:", request.user.username)

    selected_date = date.today()

    if request.method == "POST":
        selected_date_str = request.POST.get("date")
    else:
        selected_date_str = request.GET.get("date")

    if selected_date_str:
        try:
            selected_date = datetime.datetime.strptime(selected_date_str, "%Y-%m-%d").date()
        except ValueError:
            pass
    
    # Updated: Batch model structure changed
    valid_batches_qs = Batch.objects.filter(
        trainer=trainer,
        from_date__lte=selected_date,
        to_date__gte=selected_date
    ).values_list('course_event', flat=True).distinct()
    valid_batches = list(valid_batches_qs)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "show_batches":
            form = TrainerSessionFeedbackForm(trainer, initial={"date": selected_date}, batches=valid_batches)
            feedbacks = TrainerSessionFeedback.objects.filter(trainer=trainer, date=selected_date)
            return render(request, "trainer/submit_session_feedback.html", {
                "form": form,
                "trainer": trainer,
                "selected_date": selected_date,
                "feedbacks": feedbacks,
            })

        if action == "add_feedback":
            form = TrainerSessionFeedbackForm(trainer, request.POST, batches=valid_batches)
            if form.is_valid():
                obj = form.save(commit=False)
                obj.trainer = trainer
                obj.save()
                return redirect(f"{request.path}?date={obj.date}")

    form = TrainerSessionFeedbackForm(trainer, initial={'date': selected_date}, batches=valid_batches)

    feedbacks = TrainerSessionFeedback.objects.filter(trainer=trainer, date=selected_date)

    return render(request, 'trainer/submit_session_feedback.html', {
        'form': form,
        'trainer': trainer,
        'selected_date': selected_date,
        'feedbacks': feedbacks,
    })

@staff_member_required
def feedback_summary(request):
    raw_start = request.GET.get('start_date')
    raw_end = request.GET.get('end_date')
    trainer_id = request.GET.get('trainer')

    filters = {}
    start_date = None
    end_date = None
    if raw_start:
        try:
            start_date = datetime.datetime.strptime(raw_start, '%Y-%m-%d').date()
        except ValueError:
            start_date = None
    if raw_end:
        try:
            end_date = datetime.datetime.strptime(raw_end, '%Y-%m-%d').date()
        except ValueError:
            end_date = None

    feedback_entries = TrainerSessionFeedback.objects.select_related('trainer')

    if start_date and end_date:
        feedback_entries = feedback_entries.filter(date__range=[start_date, end_date])
    elif start_date:
        feedback_entries = feedback_entries.filter(date__gte=start_date)
    elif end_date:
        feedback_entries = feedback_entries.filter(date__lte=end_date)

    if trainer_id and trainer_id != "all":
        feedback_entries = feedback_entries.filter(trainer__id=trainer_id)

    all_trainers = Trainer.objects.all().order_by("name")
    context = {
        'feedback_entries': feedback_entries,
        'start_date': start_date,
        'end_date': end_date,
        'all_trainers': all_trainers,
        'selected_trainer': trainer_id,
    }
    return render(request, 'trainer/feedback_summary.html', context)

@staff_member_required
def export_feedback_summary_csv(request):
    raw_start = request.GET.get("start_date")
    raw_end = request.GET.get("end_date")
    trainer_id = request.GET.get("trainer")

    start_date = end_date = None
    if raw_start:
        try:
            start_date = datetime.datetime.strptime(raw_start, "%Y-%m-%d").date()
        except ValueError:
            pass
    if raw_end:
        try:
            end_date = datetime.datetime.strptime(raw_end, "%Y-%m-%d").date()
        except ValueError:
            pass

    qs = TrainerSessionFeedback.objects.select_related("trainer")

    if start_date and end_date:
        qs = qs.filter(date__range=[start_date, end_date])
    elif start_date:
        qs = qs.filter(date__gte=start_date)
    elif end_date:
        qs = qs.filter(date__lte=end_date)

    if trainer_id and trainer_id != "all":
        qs = qs.filter(trainer__id=trainer_id)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="feedback_summary_{timezone.now().date()}.csv"'
    )
    writer = csv.writer(response)
    writer.writerow(["Date", "Trainer Code", "Course Event", "On Time", "Attendees", "Low Ratings"])

    for f in qs:
        writer.writerow([
            f.date,
            f.trainer.code_name,
            f.course_event,
            "Yes" if f.on_time else "No",
            f.attendees,
            f.low_ratings,
        ])

    return response

@staff_member_required
def export_missing_feedbacks_csv(request):
    raw_start = request.GET.get("start_date")
    raw_end = request.GET.get("end_date")
    trainer_id = request.GET.get("trainer")

    start_date = end_date = None
    if raw_start:
        try:
            start_date = datetime.datetime.strptime(raw_start, "%Y-%m-%d").date()
        except ValueError:
            pass
    if raw_end:
        try:
            end_date = datetime.datetime.strptime(raw_end, "%Y-%m-%d").date()
        except ValueError:
            pass

    trainers = Trainer.objects.all()
    if trainer_id and trainer_id != "all":
        trainers = trainers.filter(id=trainer_id)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="missing_feedbacks_{timezone.now().date()}.csv"'
    )
    writer = csv.writer(response)
    writer.writerow(["Trainer Code", "Trainer Name", "Missing Course Events"])

    for trainer in trainers:
        # Assigned events within date range
        batches = Batch.objects.filter(trainer=trainer)
        if start_date and end_date:
            batches = batches.filter(from_date__lte=end_date, to_date__gte=start_date)
        elif start_date:
            batches = batches.filter(to_date__gte=start_date)
        elif end_date:
            batches = batches.filter(from_date__lte=end_date)

        assigned_events = set(batches.values_list("course_event", flat=True))

        # Submitted events in feedback table within date range
        feedbacks = TrainerSessionFeedback.objects.filter(trainer=trainer)
        if start_date and end_date:
            feedbacks = feedbacks.filter(date__range=[start_date, end_date])
        elif start_date:
            feedbacks = feedbacks.filter(date__gte=start_date)
        elif end_date:
            feedbacks = feedbacks.filter(date__lte=end_date)

        submitted_events = set(feedbacks.values_list("course_event", flat=True))

        missing = assigned_events - submitted_events
        if missing:
            writer.writerow([trainer.code_name, trainer.name, "; ".join(missing)])

    return response

@staff_member_required
def slot_summary(request):
    summary = []
    start_str = request.GET.get("start_date")
    end_str = request.GET.get("end_date")

    start_date = None
    end_date = None

    try:
        if start_str:
            start_date = datetime.datetime.strptime(start_str, "%Y-%m-%d").date()
        if end_str:
            end_date = datetime.datetime.strptime(end_str, "%Y-%m-%d").date()
    except ValueError:
        start_date = end_date = None

    for trainer in Trainer.objects.all():
        slots = MockInterviewSlot.objects.filter(trainer=trainer)

        if start_date and end_date:
            slots = slots.filter(slot_date__range=(start_date, end_date))
        elif start_date:
            slots = slots.filter(slot_date__gte=start_date)
        elif end_date:
            slots = slots.filter(slot_date__lte=end_date)

        slots = slots.order_by('slot_date', 'time')
        slot_list = [{
            'day': slot.day,
            'time': slot.time.strftime('%H:%M'),
            'slot_date': slot.slot_date.strftime('%Y-%m-%d')
        } for slot in slots]

        summary.append({
            'code_name': trainer.code_name,
            'slot_count': len(slot_list),
            'slots': slot_list
        })

    return render(request, 'trainer/slot_summary.html', {
        'summary': summary,
        'start_date': start_str or '',
        'end_date': end_str or ''
    })

@staff_member_required
def export_slot_summary_csv(request):
    start_str = request.GET.get("start_date")
    end_str = request.GET.get("end_date")
    start_date = None
    end_date = None

    try:
        if start_str:
            start_date = datetime.datetime.strptime(start_str, "%Y-%m-%d").date()
        if end_str:
            end_date = datetime.datetime.strptime(end_str, "%Y-%m-%d").date()
    except ValueError:
        start_date = end_date = None

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="slot_summary.csv"'
    writer = csv.writer(response)
    writer.writerow(['Trainer Code', 'Day', 'Time', 'Slot Date'])

    for trainer in Trainer.objects.all():
        slots = MockInterviewSlot.objects.filter(trainer=trainer)

        if start_date and end_date:
            slots = slots.filter(slot_date__range=(start_date, end_date))
        elif start_date:
            slots = slots.filter(slot_date__gte=start_date)
        elif end_date:
            slots = slots.filter(slot_date__lte=end_date)

        for slot in slots.order_by('slot_date', 'time'):
            writer.writerow([
                trainer.code_name,
                slot.day,
                slot.time.strftime('%H:%M'),
                slot.slot_date.strftime('%Y-%m-%d')
            ])

    return response

@staff_member_required
def export_no_slots_csv(request):
    start_str = request.GET.get("start_date")
    end_str = request.GET.get("end_date")
    start_date = None
    end_date = None

    try:
        if start_str:
            start_date = datetime.datetime.strptime(start_str, "%Y-%m-%d").date()
        if end_str:
            end_date = datetime.datetime.strptime(end_str, "%Y-%m-%d").date()
    except ValueError:
        start_date = end_date = None

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="trainers_with_no_slots.csv"'
    writer = csv.writer(response)
    writer.writerow(['Trainer Code'])

    for trainer in Trainer.objects.all():
        slots = MockInterviewSlot.objects.filter(trainer=trainer)

        if start_date and end_date:
            slots = slots.filter(slot_date__range=(start_date, end_date))
        elif start_date:
            slots = slots.filter(slot_date__gte=start_date)
        elif end_date:
            slots = slots.filter(slot_date__lte=end_date)

        if not slots.exists():
            writer.writerow([trainer.code_name])

    return response

@staff_member_required
def office_times_summary(request):
    # Updated: OfficeTimes model has been removed
    trainers = Trainer.objects.all()
    messages.info(request, "Office times functionality is currently unavailable due to system updates.")
    return render(request, 'trainer/office_times_summary.html', {
        'trainers': trainers,
        'results': []
    })

@login_required
def trainer_doubt_sessions(request):
    trainer = Trainer.objects.filter(code_name=request.user).first()
    sessions = DoubtSession.objects.filter(trainer=trainer).order_by('-date')

    if request.method == 'POST':
        session_id = request.POST.get('session_id')
        session = get_object_or_404(DoubtSession, id=session_id, trainer=trainer)
        form = DoubtSessionTrainerForm(request.POST, instance=session)
        if form.is_valid():
            form.save()
            messages.success(request, 'Session updated.')
            return redirect('trainer_doubt_sessions')
    else:
        form = DoubtSessionTrainerForm()

    return render(request, 'trainer/trainer_sessions.html', {
        'sessions': sessions,
        'form': form
    })

@staff_member_required
def upload_doubt_sessions(request):
    csv_form = CSVUploadForm()
    manual_form = ManualDoubtSessionForm()

    if request.method == 'POST':
        if 'upload_csv' in request.POST:
            csv_form = CSVUploadForm(request.POST, request.FILES)
            if csv_form.is_valid():
                file = csv_form.cleaned_data['file']
                decoded_file = file.read().decode('utf-8').splitlines()
                reader = csv.DictReader(decoded_file)
                for row in reader:
                    try:
                        trainer = Trainer.objects.filter(code_name=row['trainer_code']).first()
                        if trainer:
                            DoubtSession.objects.create(
                                trainer=trainer,
                                subject=row['subject'],
                                date=row['date'],
                                timing=row['timing'],
                                zoom_link=row['zoom_link'],
                                zoom_id=row['zoom_id']
                            )
                    except:
                        messages.error(request, f"Invalid values or formats, mostly date format, in row: {row}. Expected date format: YYYY-MM-DD")
                        continue
                messages.success(request, "CSV sessions uploaded successfully.")
                return redirect('upload_doubt_sessions')

        elif 'manual_submit' in request.POST:
            manual_form = ManualDoubtSessionForm(request.POST)
            if manual_form.is_valid():
                manual_form.save()
                messages.success(request, "Manual session added successfully.")
                return redirect('upload_doubt_sessions')

    return render(request, 'trainer/upload_sessions.html', {
        'csv_form': csv_form,
        'manual_form': manual_form,
    })

@staff_member_required
def submit_mock_slots(request):
    try:
        trainer = Trainer.objects.get(code_name=request.user.username)
    except Trainer.DoesNotExist:
        return HttpResponse("❌ Trainer not found for current user. Please check Trainer.code_name vs User.username.")

    if request.method == "GET" and "delete_slot" in request.GET:
        slot_id = request.GET.get("delete_slot")
        slot = MockInterviewSlot.objects.filter(id=slot_id, trainer=trainer).first()
        if slot:
            today = datetime.date.today()
            #preventing deletion of today's and tomorrow's slots.
            if slot.slot_date <= today + datetime.timedelta(days=1):
                messages.error(request, "You cannot delete slots submitted for today or tomorrow")
            else:
                slot.delete()
                messages.error(request, "Slot deleted successfully!")
        return redirect('submit_mock_slots')

    form = SlotInputForm(request.POST or None)

    today = datetime.date.today()
    tomorrow = today + datetime.timedelta(days=1)

    # === DISPLAY ONLY SLOTS FROM TODAY ONWARDS ===
    slots = MockInterviewSlot.objects.filter(trainer=trainer, slot_date__gte=today).order_by('slot_date', 'time')

    slot_count = slots.count()

    if request.method == "POST" and form.is_valid():
        slot_date = form.cleaned_data['day']
        time_str = form.cleaned_data['time']
        time = parse_time(time_str)

        now = datetime.datetime.now()
        slot_dt = datetime.datetime.combine(slot_date, time)

        if slot_date < today:
            messages.error(request, "Please select a date from tomorrow.")
        elif slot_date == today and slot_dt <= now:
            messages.error(request, f"For today, choose a time later than now ({now.strftime('%H:%M')}).")
        else:
            # Updated: MockInterviewSlot model changed
            MockInterviewSlot.objects.create(
                trainer=trainer,
                slot_date=slot_date,
                time=time
            )
            return redirect('submit_mock_slots')
    messages.error(request, "Note: You cannot give slots for passed time. You cannot delete slots for today and tomorrow.")
    return render(request, 'trainer/submit_mock_slots.html', {
        'trainer_name': trainer,
        'form': form,
        'slots': slots,
        'slot_count': slot_count
    })

@superuser_required
def evaluate_recordings(request):
    # Updated: Recordings are now Tasks with recording type
    recording_task_type = TaskType.objects.filter(name='recording').first()
    recordings = Task.objects.filter(task_types=recording_task_type).select_related('trainer').all().order_by('-assignment_date')

    if request.method == "POST":
        recording_id = request.POST.get("recording_id")
        # Updated: No upload_status field anymore
        remarks = request.POST.get("remarks")

        try:
            recording = Task.objects.get(id=recording_id)
            recording.remarks = remarks
            recording.save()
        except Task.DoesNotExist:
            pass  # Optionally show error

        return redirect("evaluate_recordings")

    return render(request, "trainer/evaluate_recordings.html", {"recordings": recordings})

@superuser_required
def assign_project_status(request):
    if request.method == 'POST':
        # If CSV file is uploaded
        if 'csv_file' in request.FILES:
            csv_file = request.FILES['csv_file']
            decoded_file = TextIOWrapper(csv_file.file, encoding='utf-8')
            reader = csv.DictReader(decoded_file)

            for row in reader:
                try:
                    trainer = Trainer.objects.get(code_name=row['trainer_code'])
                    date = datetime.datetime.strptime(row['date'], '%Y-%m-%d').date()

                    ProjectStatusAssignment.objects.create(
                        date=date,
                        trainer=trainer,
                        meeting_link=row['meeting_link'],
                        account=row['account'],
                        slot_status=row.get('slot_status', {})  # Updated: JSON field
                    )
                except Trainer.DoesNotExist:
                    messages.error(request, f"Trainer not found: {row.get('trainer_code')}")
                except ValueError:
                    messages.error(request, f"Invalid date format in row: {row}")
                except Exception as e:
                    messages.error(request, f"Error: {str(e)}")

            messages.success(request, "CSV processed successfully.")
            return redirect('assign_project_status')

        # If manual form is submitted
        form = ProjectStatusAssignmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Assignment saved successfully.")
            return redirect('assign_project_status')
    else:
        form = ProjectStatusAssignmentForm()

    return render(request, 'trainer/assign_project_status.html', {'form': form})

@login_required
def fill_project_status(request):
    try:
        trainer = Trainer.objects.get(code_name=request.user)
        assignments = ProjectStatusAssignment.objects.filter(trainer=trainer).order_by('-date')
    except Trainer.DoesNotExist:
        assignments = []

    if request.method == "POST":
        assignment_id = request.POST.get("assignment_id")
        # Updated: ProjectStatusAssignment model changed to use JSONField
        slot_status = {}
        if request.POST.get("status_8am"):
            slot_status["8am"] = request.POST.get("status_8am")
        if request.POST.get("status_3pm"):
            slot_status["3pm"] = request.POST.get("status_3pm")
        if request.POST.get("status_9pm"):
            slot_status["9pm"] = request.POST.get("status_9pm")

        ProjectStatusAssignment.objects.filter(id=assignment_id, trainer=trainer).update(
            slot_status=slot_status
        )
        return redirect("fill_project_status")

    return render(request, "trainer/fill_project_status.html", {"assignments": assignments})

@superuser_required
def doubt_clearing_summary(request):
    if request.GET.get("export") == "csv":
        return export_doubt_sessions_csv()
    sessions = DoubtSession.objects.select_related('trainer').order_by('-date')
    return render(request, 'trainer/doubt_clearing_summary.html', {'sessions': sessions})

def export_doubt_sessions_csv():
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="doubt_sessions.csv"'

    writer = csv.writer(response)
    writer.writerow(['Trainer', 'Subject', 'Date', 'Time', 'Zoom Link', 'Zoom ID', 'Password', 'Participants', 'Remarks'])

    for s in DoubtSession.objects.select_related('trainer').order_by('-date'):
        writer.writerow([
            s.trainer.name if s.trainer else 'Unassigned',
            s.subject, s.date, s.timing,
            s.zoom_link, s.zoom_id, s.password or '',
            s.participants or '', s.remarks
        ])
    return response

@superuser_required
def project_status_summary(request):
    if request.GET.get("export") == "csv":
        return export_project_status_csv()
    statuses = ProjectStatusAssignment.objects.select_related('trainer').order_by('-date')
    return render(request, 'trainer/project_status_summary.html', {'statuses': statuses})

def export_project_status_csv():
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="project_status_calls.csv"'

    writer = csv.writer(response)
    writer.writerow(['Date', 'Trainer', 'Account', 'Meeting Link', '8AM', '3PM', '9PM'])

    for s in ProjectStatusAssignment.objects.select_related('trainer').order_by('-date'):
        slot_status = s.slot_status or {}
        writer.writerow([
            s.date, 
            s.trainer.name, 
            s.account,
            s.meeting_link,
            slot_status.get('8am', ''),
            slot_status.get('3pm', ''),
            slot_status.get('9pm', '')
        ])
    return response

@login_required
def post_login_redirect(request):
    if request.user.username == 'PAT':
        return redirect('pat_slot_summary')
    elif request.user.username == 'HRDEP':
        return redirect('hr_attendance_summary')
    elif request.user.is_superuser:
        return redirect('home')  # or wherever appropriate
    elif request.user.username == 'LMT':
        return redirect('feedback_report')
    else:
        return redirect('user_panel')  # default trainer dashboard or wherever

@csrf_protect
def custom_login(request):
    if request.user.is_authenticated and request.user.is_active:
        # Optional: redirect superusers to admin, PAT to summary, others to panel
        return redirect('post_login_redirect')

    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None and user.is_active:
            login(request, user)
            return redirect('post_login_redirect')  # or handle manually again here
        else:
            messages.error(request, 'Invalid credentials or inactive account.')
            return redirect('custom_login')

    return render(request, 'trainer/custom_login.html')

@login_required
def pat_slot_summary(request):
    if request.user.username != 'PAT':
        return HttpResponseForbidden("Access denied.")

    start_str = request.GET.get("start_date")
    end_str = request.GET.get("end_date")
    today = datetime.date.today()
    start_date = end_date = today

    try:
        if start_str:
            start_date = datetime.datetime.strptime(start_str, "%Y-%m-%d").date()
        if end_str:
            end_date = datetime.datetime.strptime(end_str, "%Y-%m-%d").date()
    except ValueError:
        start_date = end_date = None

    summary = []
    export_rows = []

    for trainer in Trainer.objects.all().order_by('name'):
        slots_qs = MockInterviewSlot.objects.filter(trainer=trainer)

        # Apply filters
        if start_date and end_date:
            slots_qs = slots_qs.filter(slot_date__range=(start_date, end_date))
        elif start_date:
            slots_qs = slots_qs.filter(slot_date__gte=start_date)
        elif end_date:
            slots_qs = slots_qs.filter(slot_date__lte=end_date)

        if slots_qs.exists():
            formatted_slots = []
            for slot in slots_qs.order_by('slot_date', 'time'):
                formatted_date = slot.slot_date.strftime("%d-%B-%Y")
                weekday = slot.slot_date.strftime("%A")
                time_str = slot.time.strftime("%I:%M %p").lstrip("0")
                formatted_slots.append(f"{formatted_date} ({weekday}), {time_str}")
                export_rows.append((trainer.name, slot.slot_date.isoformat(), weekday, time_str,))
            summary.append({
                'trainer_name': trainer.name,
                'code_name': trainer.code_name,
                'slot_count': len(formatted_slots),
                'slots': formatted_slots,
            })
    if request.GET.get("export") == "csv":
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = (f'attachment; filename="pat_slots_{start_date}_{end_date}.csv"')
        w = csv.writer(resp)
        w.writerow(["Trainer Name", "Slot Date", "Week day", "Time"])
        for row in export_rows:
            w.writerow(row)
        return resp

    return render(request, 'trainer/pat_slot_summary.html', {
        'summary': summary,
        'start_date': start_str or '',
        'end_date': end_str or ''
    })

@staff_member_required
def trainer_summary(request):
    today = date.today()
    year, month = today.year, today.month
    selected_code = request.GET.get("trainer") or request.user.username

    # Get selected trainer object
    try:
        selected_trainer = Trainer.objects.get(code_name=selected_code)
    except Trainer.DoesNotExist:
        return HttpResponse("Trainer not found for current user. Please check the username")

    # Get list of all team members who report to this manager (including self)
    team_trainers = Trainer.objects.filter(
        models.Q(reporting_manager=request.user.username) | 
        models.Q(code_name=request.user.username)
    ).order_by('name')

    # First and last day of month
    first_day = date(year, month, 1)
    last_day = date(year, month, monthrange(year, month)[1])

    # Updated: OfficeTimes model removed, so we can't fetch office data
    mock_slot_data = MockInterviewSlot.objects.filter(trainer=selected_trainer, slot_date__range=(first_day, last_day))
    feedback_data = TrainerSessionFeedback.objects.filter(trainer=selected_trainer, date__range=(first_day, last_day))

    day_summary = {
        single_date: {
            "leave_type": "none",  # OfficeTimes removed
            "login": None,  # OfficeTimes removed
            "logout": None,  # OfficeTimes removed
            "feedback_count": 0,
            "slot_count": 0
        }
        for single_date in (first_day + timedelta(n) for n in range((last_day - first_day).days + 1))
    }

    # OfficeTimes data removed since model doesn't exist anymore

    for feedback in feedback_data:
        if feedback.date <= today:
            day_summary[feedback.date]["feedback_count"] += 1
    for slot in mock_slot_data:
        if slot.slot_date in day_summary:
            day_summary[slot.slot_date]["slot_count"] += 1

    # Build calendar rows
    start_weekday = first_day.weekday()
    total_days = (last_day - first_day).days + 1
    rows, week = [], []

    for _ in range(start_weekday):
        week.append(None)

    for n in range(total_days):
        day = first_day + timedelta(days=n)
        week.append(day_summary[day] | {"date": day})
        if len(week) == 7:
            rows.append(week)
            week = []

    if week:
        while len(week) < 7:
            week.append(None)
        rows.append(week)

    return render(request, "trainer/trainer_summary.html", {
        "rows": rows,
        "month_name": today.strftime("%B"),
        "year": year,
        "team_trainers": team_trainers,
        "selected_trainer": selected_trainer,
        "logged_in_trainer": request.user.username,
        "today": today,
    })

@login_required
def hr_attendance_summary(request):
    if request.user.username != "HRDEP":
        return HttpResponseForbidden("Access denied.")

    # Updated: OfficeTimes model removed, so attendance functionality is unavailable
    yesterday = date.today() - timedelta(days=1)
    start_str = request.GET.get("start_date")
    end_str = request.GET.get("end_date")
    trainer_code = request.GET.get("trainer")

    trainers_all = list(Trainer.objects.all().order_by("name"))
    
    messages.info(request, "Attendance summary functionality is currently unavailable due to system updates.")
    
    return render(request, "trainer/hr_attendance_summary.html", {
        "trainers": trainers_all,
        "selected_trainer": trainer_code or "all",
        "start_date": start_str or yesterday.strftime("%Y-%m-%d"),
        "end_date": end_str or yesterday.strftime("%Y-%m-%d"),
        "days": [],
        "grid": [],
    })