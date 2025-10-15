from pymongo import MongoClient
import pandas as pd

def get_feedback_for_webinar(webinar_id):
    client = MongoClient("mongodb://192.168.1.108:27016/")
    db = client['zoom']
    col = db['polls']

    specific_questions = [
        "Rate Mentor's Presentation Style",
        "Rate Session's Interactivity",
        "Rate Content Quality"
    ]


    names = []
    emails = []
    mentor_presentation_ratings = []
    session_interactivity_ratings = []
    content_quality_ratings = []


    polls = col.find({"id": webinar_id})

    for poll in polls:
        for participant in poll.get("questions", []):
            name = participant.get("name", "")
            email = participant.get("email", "")
            mentor_rating = None
            interactivity_rating = None
            content_rating = None


            for detail in participant.get("question_details", []):
                if detail.get("question") == specific_questions[0]:
                    mentor_rating = detail.get("answer")
                elif detail.get("question") == specific_questions[1]:
                    interactivity_rating = detail.get("answer")
                elif detail.get("question") == specific_questions[2]:
                    content_rating = detail.get("answer")


            names.append(name)
            emails.append(email)
            mentor_presentation_ratings.append(mentor_rating)
            session_interactivity_ratings.append(interactivity_rating)
            content_quality_ratings.append(content_rating)


    data = {
        'Name': names,
        'Email': emails,
        'Mentor Presentation Rating': mentor_presentation_ratings,
        'Session Interactivity Rating': session_interactivity_ratings,
        'Content Quality Rating': content_quality_ratings
    }

    df = pd.DataFrame(data)

    return df



