from django.http import JsonResponse, HttpResponse
from django.shortcuts import render,redirect, get_object_or_404
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.core.mail import get_connection, send_mail
from evaluation.functions import *
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.utils import timezone
from trainer.models import Trainer
from .forms import *
from .models import *
from .validators import *
from . import evaluation
from datetime import timedelta
import shutil
import json
import csv,os
from dotenv import load_dotenv

def superuser_required(view_func):
    """Decorator to restrict access to superusers only."""
    decorator = user_passes_test(lambda u: u.is_active and u.is_superuser)
    return decorator(view_func)

# Load LSTM model and other resources  - not used currently
model_path = os.path.join(settings.BASE_DIR, "evaluation/my_lstm_model.h5")
tokenizer_path = os.path.join(settings.BASE_DIR, "evaluation/tokenizer.pkl")
label_encoder_path = os.path.join(settings.BASE_DIR, "evaluation/label_encoder.pkl")
lstm_model, tokenizer, label_encoder = load_lstm_model_and_tokenizer(model_path, tokenizer_path, label_encoder_path)

UPLOAD_FOLDER = os.path.join(settings.BASE_DIR, "uploads")


# Home page  - Not used currently
#@login_required
def index(request):
    return render(request, "index.html")


# File upload - Not used currently
@csrf_exempt
#@login_required
def upload_file(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request method."}, status=400)

    uploaded_file = request.FILES.get("file")
    if not uploaded_file:
        return JsonResponse({"error": "No file uploaded!"}, status=400)

    if not uploaded_file.name.endswith(".py"):
        return JsonResponse({"error": "Invalid file type. Only .py files are allowed."}, status=400)

    fs = FileSystemStorage(location=UPLOAD_FOLDER)
    file_path = fs.save(secure_filename(uploaded_file.name), uploaded_file)
    full_file_path = os.path.join(UPLOAD_FOLDER, file_path)

    return JsonResponse({"message": "File uploaded successfully!", "file_path": full_file_path})


# Syntax check  - Not used currently
@csrf_exempt
#@login_required
def syntax_check_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request method."}, status=400)

    data = json.loads(request.body)
    file_path = data.get("file_path")
    if not file_path or not os.path.isfile(file_path):
        return JsonResponse({"error": "Invalid file path!"}, status=400)

    try:
        with open(file_path, "r") as file:
            code = file.read()

        syntax_result = syntax_check(code)
        semantic_results = semantic_check(file_path)
        syntax_references = [provide_references(err) for err in syntax_result if "Error" in err]
        semantic_references = [provide_references(err) for err in semantic_results if "Error" in err]

        return JsonResponse({
            "syntax_result": syntax_result,
            "semantic_results": semantic_results,
            "references": syntax_references + semantic_references,
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# Model check - Not used currently
@csrf_exempt
#@login_required
def model_check_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request method."}, status=400)

    data = json.loads(request.body)
    file_path = data.get("file_path")
    if not file_path or not os.path.isfile(file_path):
        return JsonResponse({"error": "Invalid file path!"}, status=400)

    try:
        categories = [
            "Preprocessing Models", "Visualization Tools", "Text Preprocessing", "Evaluation Metrics",
            "Data Splitting", "Dimensionality Reduction", "Feature Selection", "Deep Learning Frameworks",
            "Other tools", "Math tools", "Classification Models", "Regression Models", "Model Persistence",
            "Optimization Techniques"
        ]
        categorized_imports, unnecessary_imports, unnecessary_functions = analyze_code_with_lstm(
            file_path, lstm_model, tokenizer, label_encoder, max_length=50, categories=categories
        )

        return JsonResponse({
            "categorized_imports": list(categorized_imports),
            "unnecessary_imports": list(unnecessary_imports),
            "unnecessary_functions": list(unnecessary_functions),
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# Hyperparameter check - Not used currently
@csrf_exempt
#@login_required
def hyperparameter_check_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid request method."}, status=400)

    data = json.loads(request.body)
    file_path = data.get("file_path")
    if not file_path or not os.path.isfile(file_path):
        return JsonResponse({"error": "Invalid file path!"}, status=400)

    try:
        warnings = analyze_code_for_hyperparameters(file_path)
        return JsonResponse({"warnings": warnings or "No hyperparameter issues found."})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

def submit_project(request):
    step = int(request.POST.get("step", 1))  # step 1 by default
    context = {"step": step, "errors": None}

    if request.method == "POST":
        # STEP 1: Validate Team ID against email
        if step == 1:
            name = request.POST.get("name")
            email = request.POST.get("email")
            team_id = request.POST.get("team_id")
            course = "CDS"  # hard-coded for now

            try:
                team_entry = Team.objects.get(student_email=email)
                if team_entry.team_id != team_id:
                    context["errors"] = "Invalid Team ID for this email."
                else:
                    # ✅ Team validated, proceed
                    context["name"] = name
                    context["email"] = email
                    context["team_id"] = team_id
                    context["course"] = course
                    context["projects"] = Project.objects.filter(course=course)
                    step = 2
            except Team.DoesNotExist:
                context["errors"] = "This email is not registered in any team."

        # STEP 2: Validate Project + Drive Link
        elif step == 2:
            name = request.POST.get("name")
            email = request.POST.get("email")
            team_id = request.POST.get("team_id")
            project_id = request.POST.get("project")
            drive_link = request.POST.get("drive_link")

            # re-populate dropdown in case of error
            course = "CDS"
            context["projects"] = Project.objects.filter(course=course)
            context.update({"name": name, "email": email, "team_id": team_id, "course": course})

            ok, msg, files, tmp_dir = download_and_validate_drive_folder(drive_link, submission_id=email.replace("@", "_"))
            if not ok:
                if tmp_dir:
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                context["errors"] = msg
            else:
                #  Drive link validated
                project = Project.objects.get(pk=project_id)
                ProjectSubmission.objects.create(name=name,email=email,team_id=team_id,project=project,drive_link=drive_link,status='accepted',)
                shutil.rmtree(tmp_dir, ignore_errors=True)
                messages.success(request, "Project submssion accepted. Awaiting trainer review.")
                return redirect("submission_success")

    context["step"] = step
    return render(request, "evaluation/project_submit.html", context)


def submission_success(request):
    return HttpResponse(" Project submitted successfully! Awaiting trainer review.")

@superuser_required
def assign_trainers_view(request):
    """
    Superuser-only view for bulk trainer assignment.
    Lists all evaluated submissions that don't have a trainer assigned.
    Allows admin to assign multiple trainers in one go.
    """
    submissions = ProjectSubmission.objects.filter(
        status="evaluated", trainer__isnull=True
    ).select_related("project")

    trainers = Trainer.objects.all().order_by("code_name")

    if request.method == "POST":
        updated_count = 0
        for key, trainer_id in request.POST.items():
            if key.startswith("trainer_") and trainer_id:
                sub_id = key.split("_")[1]
                try:
                    submission = ProjectSubmission.objects.get(id=sub_id)
                    trainer = Trainer.objects.get(id=trainer_id)
                    submission.trainer = trainer
                    submission.assigned_at = timezone.now()
                    submission.save()
                    updated_count += 1
                except (ProjectSubmission.DoesNotExist, Trainer.DoesNotExist):
                    continue

        return redirect("assign_trainers")

    return render(
        request,
        "evaluation/assign_trainers.html",
        {"submissions": submissions, "trainers": trainers},
    )

@staff_member_required
def trainer_assigned_projects(request):
    """Show assigned evaluated projects for the logged-in trainer."""
    trainer_code = request.user.username
    submissions = ProjectSubmission.objects.filter(
        trainer__code_name=trainer_code, status="evaluated"
    ).select_related("project")

    for s in submissions:
        if s.assigned_at:
            s.duration = timezone.now() - s.assigned_at
        else:
            s.duration = timedelta(0)

    return render(request, "evaluation/trainer_assigned_projects.html", {"submissions": submissions})

def send_project_feedback(submission, updated_text):
    smtp_conn = get_connection(
        host=os.getenv("EMAIL_HOST"),
        port=int(os.getenv("EMAIL_PORT", 587)),
        username=os.getenv("EMAIL_HOST_USER"),
        password=os.getenv("EMAIL_HOST_PASSWORD"),
        use_tls=os.getenv("EMAIL_USE_TLS", "True") == "True"
    )

    subject = f"[{submission.team_id}] Evaluation for {submission.project.project_code}"
    message = (
        f"Dear {submission.name},\n\n"
        f"Here is your evaluated project feedback:\n\n"
        f"{updated_text}\n\n"
        f"Best regards,\nDataMites Evaluation Team"
    )

    send_mail(
        subject,
        message,
        os.getenv("EMAIL_HOST_USER"),
        [submission.email],
        connection=smtp_conn,
        fail_silently=False
    )


@staff_member_required
def edit_review(request, submission_id):
    """Trainer view to edit or send project feedback."""
    load_dotenv(os.path.join(os.path.dirname(__file__),'.env'))
    submission = get_object_or_404(ProjectSubmission, id=submission_id)

    if request.method == "POST":
        action = request.POST.get("action")
        updated_text = request.POST.get("evaluation_summary", "").strip()

        if action == "save":
            submission.evaluation_summary = updated_text
            submission.save()
            return redirect("trainer_assigned_projects")

        elif action == "send":
            try:
                send_project_feedback(submission,updated_text)
                submission.evaluation_summary = updated_text
                submission.status = "done"

                if submission.assigned_at:
                    submission.duration = (timezone.now() - submission.assigned_at).total_seconds() / 60
                submission.save()

            except Exception as e:
                print(f"Email send failed for {submission.email}: {e}")
                return render(
                    request,
                    "evaluation/edit_review.html",
                    {"submission": submission, "error": "Email sending failed. Please retry."},
                )
            return redirect("trainer_assigned_projects")

    return render(request, "evaluation/edit_review.html", {"submission": submission})

