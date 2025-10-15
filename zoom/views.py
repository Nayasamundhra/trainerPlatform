from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
import json
import csv
from io import StringIO
from pymongo import MongoClient

# MongoDB connection
client = MongoClient("mongodb://192.168.1.108:27016/")
db = client['zoom']
polls_collection = db['polls']

def index(request):
    """Render the index.html page."""
    return render(request, "zoom/index.html")

@csrf_exempt
def download_polls(request):
    """Fetch and return polls for a given webinar_id as CSV."""
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            webinar_id = data.get("webinar_id")

            if not webinar_id:
                return JsonResponse({"error": "webinar_id is required."}, status=400)

            # Query MongoDB for the webinar polls
            polls = list(polls_collection.find({"id": int(webinar_id)}, {"_id": 0}))

            if not polls:
                return JsonResponse({"error": "No polls found for this Webinar ID."}, status=404)

            # Create CSV response
            response = HttpResponse(content_type="text/csv")
            response["Content-Disposition"] = f'attachment; filename="zoom_polls_{webinar_id}.csv"'

            # Write CSV headers
            csv_writer = csv.writer(response)
            csv_writer.writerow(["Webinar ID", "UUID", "Start Time", "Participant Name", "Email", 
                                 "Question", "Answer", "Polling ID", "Response Time"])

            # Write poll data
            for poll in polls:
                for question_data in poll.get("questions", []):
                    participant_name = question_data.get("name", "")
                    email = question_data.get("email", "")
                    
                    for question_detail in question_data.get("question_details", []):
                        csv_writer.writerow([
                            poll["id"], 
                            poll["uuid"], 
                            poll["start_time"], 
                            participant_name, 
                            email,
                            question_detail["question"], 
                            question_detail["answer"], 
                            question_detail["polling_id"], 
                            question_detail["date_time"]
                        ])

            return response

        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON format."}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Only POST method is allowed."}, status=405)
