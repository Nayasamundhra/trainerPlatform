import json
import re
from datetime import datetime, timedelta
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db import transaction
from django.db.models import Avg, Min, Max, Count, Q
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from .forms import StudentFeedbackForm
from .models import *
from trainer.models import Trainer
import qrcode
import base64
import datetime, csv
from io import BytesIO

# --- Helpers ---
def _parse_date(value: str | None):
    """Parse YYYY-MM-DD string to date, return None if empty."""
    if not value:
        return None
    return datetime.datetime.strptime(value, "%Y-%m-%d").date()

# Regex to remove any 'continue' markers
_CONTINUE_RX = re.compile(r"(?:\(|\s|-|^)*continue(?:\)|\s|-|$)*", flags=re.IGNORECASE)

def _normalize_course_event(name: str | None) -> str:
    if not name:
        return ""
    cleaned = _CONTINUE_RX.sub(" ", name)
    return re.sub(r"\s{2,}", " ", cleaned).strip()

def _infer_wd_or_wee(course_event: str) -> str:
    """Infer Weekday/Weekend code from course_event string."""
    return "WD" if "WD" in course_event.upper() else "WE"


@csrf_exempt
def receive_data(request):
    """Receive weekly allocation batch from a sheet and apply dedup rules."""
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Only POST allowed"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))

        # Required: sheet_date and rows
        sheet_date = _parse_date(data.get("sheet_date"))
        rows = data.get("rows", [])

        if not sheet_date or not rows:
            return JsonResponse({"success": False, "error": "Missing sheet_date or rows"}, status=400)

        # Compute from/to dates from sheet_date (Saturday → next Friday)
        from_date = sheet_date
        to_date = sheet_date + timedelta(days=6)

        results = []

        for row in rows:
            bundle_event = (row.get("bundle_event") or "").strip()
            raw_course_event = (row.get("course_event") or "").strip()
            trainer_code = (row.get("trainer_code") or "").strip()
            timing = (row.get("timing") or "").strip()
            zoom_id = (row.get("zoom_id") or "").strip()
            zoom_link = (row.get("zoom_link") or "").strip()

            # Skip if essentials missing
            if not (bundle_event and raw_course_event):
                results.append({"row": row, "status": "skipped_missing_fields"})
                continue

            # Trainer lookup
            trainer = None
            if trainer_code:
                trainer = Trainer.objects.filter(code_name=trainer_code).first()
                if trainer is None:
                    results.append({"row": row, "status": f"unknown_trainer_{trainer_code}"})
                    continue
            else:
                # If no trainer → delete any existing row with same key
                deleted = Batch.objects.filter(
                    bundle_event=bundle_event,
                    course_event=_normalize_course_event(raw_course_event),
                    from_date=from_date,
                    to_date=to_date
                ).delete()
                results.append({"row": row, "status": f"deleted_{deleted[0]}rows"})
                continue

            norm_course_event = _normalize_course_event(raw_course_event)
            wd_or_wee = _infer_wd_or_wee(raw_course_event)

            with transaction.atomic():
                qs = Batch.objects.filter(
                    bundle_event=bundle_event,
                    course_event=norm_course_event,
                    from_date=from_date,
                    to_date=to_date
                )

                if qs.exists():
                    existing = qs.first()
                    if existing.trainer == trainer:
                        # Duplicate → update optional fields
                        existing.timing = timing or existing.timing
                        existing.zoom_id = zoom_id or existing.zoom_id
                        existing.zoom_link = zoom_link or existing.zoom_link
                        existing.wd_or_wee = wd_or_wee
                        existing.save(update_fields=["timing", "zoom_id", "zoom_link", "wd_or_wee"])
                        results.append({"row": row, "status": "duplicate_skipped"})
                    else:
                        # Trainer changed → update trainer
                        existing.trainer = trainer
                        existing.timing = timing or existing.timing
                        existing.zoom_id = zoom_id or existing.zoom_id
                        existing.zoom_link = zoom_link or existing.zoom_link
                        existing.wd_or_wee = wd_or_wee
                        existing.save(update_fields=["trainer", "timing", "zoom_id", "zoom_link", "wd_or_wee"])
                        results.append({"row": row, "status": "trainer_updated"})
                else:
                    # Insert new row
                    new_row = Batch.objects.create(
                        bundle_event=bundle_event,
                        course_event=norm_course_event,
                        trainer=trainer,
                        timing=timing,
                        zoom_id=zoom_id,
                        zoom_link=zoom_link,
                        from_date=from_date,
                        to_date=to_date,
                        wd_or_wee=wd_or_wee,
                    )
                    results.append({"row": row, "status": f"inserted_{new_row.id}"})

        return JsonResponse({"success": True, "processed": len(results), "details": results})

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=400)

def qr_page_view(request):
    bundle_event = request.GET.get("bundle_event")
    course_event = request.GET.get("course_event")
    trainer_code = request.GET.get("trainer")

    if not (bundle_event and course_event and trainer_code):
        return HttpResponseBadRequest("Missing Parameters")

    trainer = get_object_or_404(Trainer, code_name=trainer_code)

    #Build feedback url (students land here)
    feedback_url = f"/batch/feedback/?bundle_event={bundle_event}&course_event={course_event}&trainer={trainer.code_name}"

    #Generate QR as Base64
    qr = qrcode.make(request.build_absolute_uri(feedback_url))
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    img_str = base64.b64encode(buffer.getvalue()).decode("utf-8")
    qr_code = f"data:image/png;base64,{img_str}"

    return render(request, "batch/qr_page.html",{"qr_code": qr_code,"feedback_url": feedback_url,})

#Feedback form view (students scan QR and land here)
def feedback_view(request):
    bundle_event = request.GET.get("bundle_event")
    course_event = request.GET.get("course_event")
    trainer_code = request.GET.get("trainer")

    if not (bundle_event and course_event and trainer_code):
        return HttpResponseBadRequest("Missing Parameters")

    trainer = get_object_or_404(Trainer, code_name=trainer_code)

    if request.method == "POST":
        form = StudentFeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.trainer = trainer
            feedback.bundle_event = bundle_event
            feedback.course_event = course_event
            feedback.save()
            return render(request, "batch/feedback_thanks.html")
    else:
        form = StudentFeedbackForm()

    return render(request, "batch/feedback_form.html", {
        "form": form,
        "course_event": course_event,
        "trainer": trainer,
        "bundle_event": bundle_event,
    })

@login_required
def feedback_report(request):
    if request.user.username != "LMT":
        return HttpResponse("You are not authorized to view this report", status = 403)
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

    qs = StudentFeedback.objects.select_related("trainer")

    if start_date and end_date:
        qs = qs.filter(submitted_at__date__range=[start_date, end_date])
    elif start_date:
        qs = qs.filter(submitted_at__date__gte=start_date)
    elif end_date:
        qs = qs.filter(submitted_at__date__lte=end_date)

    if trainer_id and trainer_id != "all":
        qs = qs.filter(trainer__id=trainer_id)

    all_trainers = Trainer.objects.all().order_by("name")

    context = {
        "feedbacks": qs.order_by("-submitted_at"),
        "start_date": start_date,
        "end_date": end_date,
        "all_trainers": all_trainers,
        "selected_trainer": trainer_id,
    }
    return render(request, "batch/feedback_report.html", context)


def export_feedback_report_csv(request):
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

    qs = StudentFeedback.objects.select_related("trainer")

    if start_date and end_date:
        qs = qs.filter(submitted_at__date__range=[start_date, end_date])
    elif start_date:
        qs = qs.filter(submitted_at__date__gte=start_date)
    elif end_date:
        qs = qs.filter(submitted_at__date__lte=end_date)

    if trainer_id and trainer_id != "all":
        qs = qs.filter(trainer__id=trainer_id)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="student_feedback_{timezone.now().date()}.csv"'
    )

    writer = csv.writer(response)
    writer.writerow(
        ["Submitted At", "Trainer Code", "Trainer Name", "Bundle Event", "Course Event", "Email", "Phone", "Rating"]
    )

    for f in qs:
        writer.writerow([
            f.submitted_at,
            f.trainer.code_name,
            f.trainer.name,
            f.bundle_event,
            f.course_event,
            f.email or "",
            f.phone or "",
            f.rating,
        ])

    return response

def feedback_aggregations(request):
    # --- read params from GET ---
    agg_type = request.GET.get("agg_type", "average")
    trainer_id = request.GET.get("trainer")
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    course_event = request.GET.get("course_event")
    action = request.GET.get("action")  # new param to decide step

    qs = StudentFeedback.objects.all()

    # --- apply filters before courses ---
    if start_date:
        try:
            start_date = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
            qs = qs.filter(submitted_at__date__gte=start_date)
        except ValueError:
            start_date = None

    if end_date:
        try:
            end_date = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
            qs = qs.filter(submitted_at__date__lte=end_date)
        except ValueError:
            end_date = None

    if trainer_id and trainer_id != "all":
        qs = qs.filter(trainer_id=trainer_id)

    available_courses = []
    result = None

    # --- Step 1: Show Courses ---
    if action == "show_courses":
        available_courses = qs.values_list("course_event", flat=True).distinct()

    # --- Step 2: Run Query ---
    elif action == "run_query":
        if course_event and course_event != "all":
            qs = qs.filter(course_event=course_event)

        if qs.exists():
            if agg_type == "average":
                result = qs.aggregate(value=Avg("rating"))["value"]
            elif agg_type == "min":
                result = qs.aggregate(value=Min("rating"))["value"]
            elif agg_type == "max":
                result = qs.aggregate(value=Max("rating"))["value"]
            elif agg_type == "count":
                result = qs.aggregate(value=Count("rating"))["value"]
            elif agg_type == "count_lt_4":
                result = qs.aggregate(value=Count("rating", filter=Q(rating__lt=4)))["value"]

        # after running query, still keep available courses
        available_courses = qs.values_list("course_event", flat=True).distinct()

    # --- Trainers list for dropdown ---
    trainers = Trainer.objects.all()

    context = {
        "agg_type": agg_type,
        "trainer_id": trainer_id or "all",
        "start_date": start_date,
        "end_date": end_date,
        "course_event": course_event or "all",
        "trainers": trainers,
        "available_courses": available_courses,
        "result": result,
    }
    return render(request, "batch/feedback_aggregations.html", context)

def rating_report(request):
    # read filters
    trainer_id = request.GET.get("trainer")
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    qs = StudentFeedback.objects.all()

    # filter by dates
    if start_date:
        try:
            start_date = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
            qs = qs.filter(submitted_at__date__gte=start_date)
        except ValueError:
            start_date = None

    if end_date:
        try:
            end_date = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
            qs = qs.filter(submitted_at__date__lte=end_date)
        except ValueError:
            end_date = None

    # filter by trainer
    if trainer_id and trainer_id != "all":
        qs = qs.filter(trainer_id=trainer_id)

    # group by trainer & course_event with avg rating
    results = (
        qs.values("trainer__name", "trainer__code_name", "course_event")
        .annotate(avg_rating=Avg("rating"),count_lt_4=Count("rating",filter=Q(rating__lt=4)))
        .order_by("trainer__name", "course_event")
    )

    trainers = Trainer.objects.all()

    context = {
        "results": results,
        "trainers": trainers,
        "trainer_id": trainer_id or "all",
        "start_date": start_date,
        "end_date": end_date,
    }
    return render(request, "batch/rating_report.html", context)

def rating_report_csv(request):
    trainer_id = request.GET.get("trainer")
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    qs = StudentFeedback.objects.all()

    if start_date:
        try:
            start_date = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
            qs = qs.filter(submitted_at__date__gte=start_date)
        except ValueError:
            start_date = None

    if end_date:
        try:
            end_date = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
            qs = qs.filter(submitted_at__date__lte=end_date)
        except ValueError:
            end_date = None

    if trainer_id and trainer_id != "all":
        qs = qs.filter(trainer_id=trainer_id)

    results = (
        qs.values("trainer__name", "trainer__code_name", "course_event")
        .annotate(
            avg_rating=Avg("rating"),
            count_lt_4=Count("rating", filter=Q(rating__lt=4))
        )
        .order_by("trainer__name", "course_event")
    )

    # build CSV
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = "attachment; filename=rating_report.csv"

    writer = csv.writer(response)
    writer.writerow(["Trainer", "Code", "Course Event", "Average Rating", "Count Ratings <4"])

    for r in results:
        writer.writerow([
            r["trainer__name"],
            r["trainer__code_name"],
            r["course_event"],
            f"{r['avg_rating']:.2f}" if r["avg_rating"] is not None else "",
            r["count_lt_4"],
        ])

    return response


