import os

# ---- Hard memory caps BEFORE importing numpy/onnx/etc. ----
os.environ.setdefault("PYTHONUNBUFFERED", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import asyncio
import glob
import json
import threading
import time
from datetime import datetime, timezone
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, request, redirect, url_for, session, render_template_string
from google.auth.exceptions import RefreshError

from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage, SystemMessage
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IDEAS_FILE = os.path.join(BASE_DIR, "ideas.json")
TOKEN_FILE = os.path.join(BASE_DIR, "token.json")
OUTPUT_VIDEO = os.path.join(BASE_DIR, "output.mp4")

FREELM_URL = os.environ.get("ANTHROPIC_BASE_URL", "http://127.0.0.1:4000")
DASHBOARD_PASSWORD = os.environ.get("DASHBOARD_PASSWORD", "changeme")
YOUTUBE_SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "super-secret-key-change-me")


def get_token_expiry_info():
    if not os.path.exists(TOKEN_FILE):
        return None, None, True, "token.json not found"
    try:
        with open(TOKEN_FILE) as f:
            data = json.load(f)
        if not data.get("refresh_token"):
            return None, None, True, "No refresh_token in token.json"
        expiry_str = data.get("expiry")
        expiry_dt = None
        days_left = None
        if expiry_str:
            expiry_str = expiry_str.replace("Z", "+00:00")
            expiry_dt = datetime.fromisoformat(expiry_str)
            if expiry_dt.tzinfo is None:
                expiry_dt = expiry_dt.replace(tzinfo=timezone.utc)
            days_left = (expiry_dt - datetime.now(timezone.utc)).total_seconds() / 86400
        return days_left, expiry_dt, False, None
    except Exception as e:
        return None, None, True, f"Error reading token.json: {e}"


LOGIN_HTML = """
<!doctype html>
<html>
<head>
  <title>Login</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
  <div class="container" style="max-width:400px;margin-top:100px;">
    <div class="card shadow-sm">
      <div class="card-body">
        <h4 class="card-title mb-3">Dashboard Login</h4>
        {% if error %}<div class="alert alert-danger">{{ error }}</div>{% endif %}
        <form method="post">
          <div class="mb-3">
            <label class="form-label">Password</label>
            <input type="password" name="password" class="form-control" required>
          </div>
          <button type="submit" class="btn btn-primary w-100">Login</button>
        </form>
      </div>
    </div>
  </div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!doctype html>
<html>
<head>
  <title>AI YT Automation</title>
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
<div class="container py-4">
  <div class="d-flex justify-content-between align-items-center mb-4">
    <h2>AI YT Automation</h2>
    <a href="/logout" class="btn btn-outline-secondary btn-sm">Logout</a>
  </div>

  {% if token_error %}
  <div class="alert alert-danger"><strong>Token error:</strong> {{ token_error }}</div>
  {% elif token_expired %}
  <div class="alert alert-danger"><strong>token.json is invalid or missing.</strong> Re-run get_token.py and update Render Secret File.</div>
  {% elif days_left is not none and days_left < 0 %}
  <div class="alert alert-info"><strong>Access token expired, but refresh_token exists.</strong> It will auto-refresh on upload.</div>
  {% elif days_left is not none and days_left < 2 %}
  <div class="alert alert-warning"><strong>Access token expires soon:</strong> {{ "%.1f"|format(days_left) }} days left.</div>
  {% endif %}

  <div class="row mb-4">
    <div class="col-md-3">
      <div class="card text-center shadow-sm"><div class="card-body">
        <h5>Uploaded Today</h5><h1 class="display-5">{{ today_count }} / 3</h1>
      </div></div>
    </div>
    <div class="col-md-3">
      <div class="card text-center shadow-sm"><div class="card-body">
        <h5>Total Ideas</h5><h1 class="display-5">{{ total_ideas }}</h1>
      </div></div>
    </div>
    <div class="col-md-3">
      <div class="card text-center shadow-sm"><div class="card-body">
        <h5>Remaining</h5><h1 class="display-5">{{ remaining }}</h1>
      </div></div>
    </div>
    <div class="col-md-3">
      <div class="card text-center shadow-sm"><div class="card-body">
        <h5>Token Days Left</h5>
        <h1 class="display-5">{% if days_left is not none %}{{ "%.1f"|format(days_left) }}{% else %}—{% endif %}</h1>
        {% if expiry_str %}<small class="text-muted">Expires {{ expiry_str[:10] }}</small>{% endif %}
      </div></div>
    </div>
  </div>

  <div class="card shadow-sm mb-4">
    <div class="card-body">
      <h5>Add New Video Idea</h5>
      <form method="post" action="/add_idea" class="row g-2">
        <div class="col-md-9">
          <input type="text" name="topic" class="form-control" placeholder="Enter topic..." required>
        </div>
        <div class="col-md-3">
          <button class="btn btn-success w-100">Add Idea</button>
        </div>
      </form>
    </div>
  </div>

  <div class="card shadow-sm">
    <div class="card-body">
      <h5>Video Ideas</h5>
      <table class="table table-striped align-middle">
        <thead><tr><th>#</th><th>Topic</th><th>Used</th><th>Action</th></tr></thead>
        <tbody>
          {% for v in videos %}
          <tr>
            <td>{{ v.id }}</td>
            <td>{{ v.topic }}</td>
            <td>{% if v.used %}<span class="badge bg-secondary">Yes</span>{% else %}<span class="badge bg-success">No</span>{% endif %}</td>
            <td>
              <form method="post" action="/delete_idea/{{ v.id }}" style="display:inline">
                <button class="btn btn-sm btn-danger">Delete</button>
              </form>
            </td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>
</body>
</html>
"""


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form.get("password") == DASHBOARD_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        error = "Wrong password"
    return render_template_string(LOGIN_HTML, error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/health")
def health():
    return "ok", 200


@app.route("/", methods=["GET"])
@login_required
def dashboard():
    with open(IDEAS_FILE) as f:
        data = json.load(f)
    videos = data.get("videos", [])
    days_left, expiry_dt, expired, err = get_token_expiry_info()
    return render_template_string(
        DASHBOARD_HTML,
        today_count=data.get("today_count", 0),
        total_ideas=len(videos),
        remaining=len([v for v in videos if not v.get("used")]),
        videos=videos,
        days_left=days_left,
        expiry_str=expiry_dt.isoformat() if expiry_dt else None,
        token_expired=expired,
        token_error=err,
    )


@app.route("/add_idea", methods=["POST"])
@login_required
def add_idea():
    topic = request.form.get("topic", "").strip()
    if topic:
        with open(IDEAS_FILE) as f:
            data = json.load(f)
        videos = data.get("videos", [])
        next_id = max([v["id"] for v in videos], default=0) + 1
        videos.append({"id": next_id, "topic": topic, "used": False})
        data["videos"] = videos
        with open(IDEAS_FILE, "w") as f:
            json.dump(data, f, indent=2)
    return redirect(url_for("dashboard"))


@app.route("/delete_idea/<int:idea_id>", methods=["POST"])
@login_required
def delete_idea(idea_id):
    with open(IDEAS_FILE) as f:
        data = json.load(f)
    data["videos"] = [v for v in data["videos"] if v["id"] != idea_id]
    with open(IDEAS_FILE, "w") as f:
        json.dump(data, f, indent=2)
    return redirect(url_for("dashboard"))


def start_web_server():
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)


def get_youtube_service():
    if not os.path.exists(TOKEN_FILE):
        raise FileNotFoundError(f"Missing {TOKEN_FILE}")
    creds = Credentials.from_authorized_user_file(TOKEN_FILE, YOUTUBE_SCOPES)
    return build("youtube", "v3", credentials=creds)


def upload_video(youtube, file_path, title, description):
    body = {
        "snippet": {"title": title, "description": description, "categoryId": "22"},
        "status": {"privacyStatus": "public"},
    }
    media = MediaFileUpload(file_path, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%", flush=True)
    print(f"Uploaded: https://youtu.be/{response['id']}", flush=True)
    return response["id"]


def find_latest_mp4():
    candidates = glob.glob(os.path.join(BASE_DIR, "**", "*.mp4"), recursive=True)
    candidates = [c for c in candidates if ".git" not in c]
    if not candidates:
        return None
    return max(candidates, key=os.path.getmtime)


async def generate_video(topic: str) -> str:
    options = ClaudeAgentOptions(
        cwd=BASE_DIR,
        setting_sources=["project"],
        skills="all",
        allowed_tools=["Skill", "Read", "Write", "Bash"],
        env={
            "ANTHROPIC_BASE_URL": FREELM_URL,
            "ANTHROPIC_AUTH_TOKEN": "freelm",
            "CLAUDE_CODE_MAX_RETRIES": "15",
            "CLAUDE_CODE_RETRY_WATCHDOG": "1",
            "CLAUDE_CODE_OVERLOADED_RETRY_BASE_DELAY_MS": "3000",
            "CLAUDE_CODE_OVERLOADED_RETRY_MAX_DELAY_MS": "90000",
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "NUMEXPR_NUM_THREADS": "1",
            "VECLIB_MAXIMUM_THREADS": "1",
            "DISABLE_TELEMETRY": "1",
            "DISABLE_ERROR_REPORTING": "1",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        },
    )
    prompt = (
        "CRITICAL MEMORY RULES (Render Free 512MB):\n"
        "1. Run the 3 skills SEQUENTIALLY, never in parallel.\n"
        "2. Run kokoro-voiceover FIRST as a separate subprocess "
        "(python3 -I scripts/tts.py ... af_heart). Wait for it to exit completely "
        "so the ~120-330MB ONNX model is freed before rendering.\n"
        "3. Then run stickman-animator scene as a SEPARATE subprocess "
        "(python3 scene.py output.mp4 [wavs...]). "
        "Never import rig/scenery/tts in the same process.\n"
        "4. Do not print every frame/token; print only milestones.\n"
        "5. Call tools one at a time; do not batch multiple Bash commands in one message.\n\n"
        "Use my installed skills (directing-stickman-videos.skill, kokoro-voiceover.skill, stickman-animator.skill) "
        f"to generate a complete animated stickman video with voiceover about: {topic}. "
        f"Follow each SKILL.md exactly. "
        f"Save the final video to {OUTPUT_VIDEO}."
    )
    video_path = None
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, SystemMessage) and message.subtype == "init":
            print("Loaded skills:", message.data.get("skills", []), flush=True)
        if isinstance(message, ResultMessage) and message.subtype == "success":
            print("Agent done:", (message.result or "")[:200], flush=True)
            video_path = OUTPUT_VIDEO
    return video_path


def main():
    threading.Thread(target=start_web_server, daemon=True).start()

    days_left, expiry_dt, expired, err = get_token_expiry_info()
    if err:
        print(f"[TOKEN] ERROR: {err}", flush=True)
    elif expired:
        print("[TOKEN] INVALID. Re-run get_token.py and update Render Secret File.", flush=True)
    elif days_left is not None and days_left < 0:
        print(f"[TOKEN] Access token stale ({days_left:.2f}d) but refresh_token present; will auto-refresh.", flush=True)
    else:
        print(f"[TOKEN] Valid. Days left: {days_left:.2f} (expires {expiry_dt})", flush=True)

    youtube = None
    try:
        youtube = get_youtube_service()
    except Exception as e:
        print(f"[YOUTUBE] Init error: {e}", flush=True)

    while True:
        today = datetime.now(timezone.utc).date().isoformat()
        with open(IDEAS_FILE) as f:
            data = json.load(f)

        if data.get("last_run_date") != today:
            data["last_run_date"] = today
            data["today_count"] = 0
            for v in data["videos"]:
                v["used"] = False

        if data.get("today_count", 0) >= 3:
            print("Already uploaded 3 videos today. Sleeping 1 hour...", flush=True)
            with open(IDEAS_FILE, "w") as f:
                json.dump(data, f, indent=2)
            time.sleep(3600)
            continue

        pending = [v for v in data["videos"] if not v.get("used")]
        if not pending:
            print("No pending ideas. Sleeping 1 hour...", flush=True)
            with open(IDEAS_FILE, "w") as f:
                json.dump(data, f, indent=2)
            time.sleep(3600)
            continue

        idea = pending[0]
        count = data.get("today_count", 0) + 1
        print(f"[{datetime.now(timezone.utc)}] Generating video {count}/3: {idea['topic']}", flush=True)

        video_path = None
        try:
            video_path = asyncio.run(
                asyncio.wait_for(generate_video(idea["topic"]), timeout=1800)
            )
        except asyncio.TimeoutError:
            print("Generation timed out after 30 min; will retry next hour.", flush=True)
            video_path = None
        except Exception as e:
            print(f"Generation error: {str(e)[:200]}", flush=True)
            video_path = None

        if not (video_path and os.path.exists(video_path)):
            found = find_latest_mp4()
            if found:
                print(f"Found generated video at: {found}", flush=True)
                video_path = found

        if video_path and os.path.exists(video_path):
            try:
                if youtube is None:
                    youtube = get_youtube_service()
                upload_video(youtube, video_path, idea["topic"], f"Auto-generated: {idea['topic']}")
                idea["used"] = True
                data["today_count"] = count
                with open(IDEAS_FILE, "w") as f:
                    json.dump(data, f, indent=2)
                print(f"Uploaded video for: {idea['topic']}", flush=True)
            except RefreshError as e:
                print(f"[TOKEN] RefreshError: {e}", flush=True)
                print("Re-run get_token.py and update Render Secret File.", flush=True)
            except Exception as e:
                print(f"Upload failed: {str(e)[:200]}", flush=True)
            try:
                os.remove(video_path)
            except OSError:
                pass
        else:
            print("Video generation failed; retrying next hour.", flush=True)

        time.sleep(3600)


if __name__ == "__main__":
    main()