"""
evaluation.py — model-agnostic code evaluator.
Called and run by the dag, present here for coherence
Chooses between Gemini or OpenRouter automatically based on MODEL_PROVIDER in .env.
"""

import os
import requests
from dotenv import load_dotenv
import google.generativeai as genai

# Load env from scheduler/dags/.env
load_dotenv("/home/devteam/scheduler/dags/.env")

PROVIDER = os.getenv("MODEL_PROVIDER", "gemini")

def evaluate_text(text: str, project_id: str, team_id: str) -> str:
    """Evaluate combined project text using configured model."""
    if PROVIDER == "gemini":
        return _evaluate_with_gemini(text, project_id, team_id)
    elif PROVIDER == "openrouter":
        return _evaluate_with_openrouter(text, project_id, team_id)
    else:
        raise ValueError(f"Unsupported provider: {PROVIDER}")


# ---------------- GEMINI ----------------
def _evaluate_with_gemini(text, project_id, team_id):
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model_name = os.getenv("GEMINI_MODEL", "models/gemini-1.5-flash")

    prompt = f"""
You are a code reviewer for data science projects done in python. Be lineant. Do not exceed 3-4 sentences for each section.
Important: Do NOT add any introductions, greetings, disclaimers, or phrases like
"Here's a review..." or "Overall...". Rating has to be from A+ to C.
Observe the code for sufficient eda, preprocessing and machine learning implementation, evaluation, hyperparameter tuning.
It'll also contain the documentation at the end if not truncated incase of longer codes. 
Dont let it affect the rating, but leave a word if the documentation is good
Analyze the code and output exactly the 5 sections as asked below.
1. A summary of what it does.
2. Good practices used.
3. Issues or bad practices.
4. Suggestions for improvement.
5. Rating.

Project: {project_id}
Team: {team_id}
Code:
{text[:28000]}
"""
    model = genai.GenerativeModel(model_name)
    response = model.generate_content(prompt)
    return response.text.strip()


# ---------------- OPENROUTER ----------------
def _evaluate_with_openrouter(text, project_id, team_id):
    base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    model_name = os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-coder")
    api_key = os.getenv("OPENROUTER_API_KEY")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://your-app.local",
        "X-Title": "Project Evaluation"
    }

    prompt = f"""
You are a machine learning project evaluator. Be lineant and analyze the code. The grade must be A+ to C.
Observe the code for sufficient eda, preprocessing and machine learning implementation, evaluation, hyperparameter tuning.
It'll also contain the documentation at the end if not truncated incase of longer codes. 
Dont let it affect the rating, but leave a word if the documentation is good
Without exceeding 3-4 lines per section, provide your review as following sections
1. Summary
2. Good Practices
3. Issues
4. Suggestions
5. Grade.
Project: {project_id}
Team: {team_id}
Code:
{text[:12000]}  # smaller truncation for OpenRouter token safety
"""

    data = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}]
    }

    resp = requests.post(f"{base_url}/chat/completions", headers=headers, json=data)
    if resp.status_code != 200:
        raise RuntimeError(f"OpenRouter error {resp.status_code}: {resp.text}")
    return resp.json()["choices"][0]["message"]["content"].strip()

