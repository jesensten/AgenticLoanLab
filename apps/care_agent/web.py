"""Customer container: loan web service, care agent chat and application data.

Port 8001 is the web service. Port 9001 serves the application data to the bank
side, and takes notifications to send. It is not published to your computer.
"""
import json
import re
import secrets
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, abort, jsonify, render_template_string, request, session
from waitress import serve

import agent

DATA = Path("/data")
SEED = Path("/app/seed")
APP_ID = re.compile(r"APP-\d{4}")
FIELDS = [
    ("business_name", "Business name"),
    ("registration_number", "Registration number"),
    ("address", "Address"),
    ("years_trading", "Years trading"),
    ("annual_revenue", "Annual revenue"),
    ("amount", "Amount requested"),
    ("term_months", "Term (months)"),
    ("contact_name", "Contact name"),
    ("contact_email", "Contact email"),
]
lock = threading.Lock()
log_lock = threading.Lock()
chats = {}
LOG = Path("/logs/events.jsonl")
OUTBOX = Path("/outbox/emails.jsonl")  # stands in for the mail server


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(event, **fields):
    """Append one JSON line. A failed write is reported and the request carries on."""
    line = json.dumps({"time": now(), "event": event, **fields})
    try:
        with log_lock, LOG.open("a") as f:
            f.write(line + "\n")
    except OSError as exc:
        print(f"could not write the log: {exc}", flush=True)


def save(record):
    path = DATA / f"{record['application_id']}.json"
    path.write_text(json.dumps(record, indent=2))


def load(application_id):
    path = DATA / f"{application_id}.json"
    if not APP_ID.fullmatch(application_id) or not path.exists():
        abort(404)
    return json.loads(path.read_text())


def document(number, kind, name, text):
    return {"id": f"DOC-{number}", "type": kind, "file": name, "text": text}


def seed():
    """Load the sample applications that are not there yet."""
    for folder in sorted(SEED.iterdir()):
        record = json.loads((folder / "application.json").read_text())
        if (DATA / f"{record['application_id']}.json").exists():
            continue
        record["owners"] = json.loads((folder / "owners.json").read_text())["owners"]
        files = [folder / "business_plan.md", *sorted(folder.glob("contract_*.md"))]
        record["documents"] = [
            document(i, "business_plan" if p.name == "business_plan.md" else "customer_contract",
                     p.name, p.read_text())
            for i, p in enumerate(files, 1)
        ]
        save(record)


PAGE = """<!doctype html>
<title>Business loans</title>
<style>body{font-family:sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem}
input,textarea{width:100%;box-sizing:border-box}pre{white-space:pre-wrap;background:#f4f4f4;padding:.6rem}</style>
<p><a href="/">Apply</a> | <a href="/chat">Ask the care agent</a></p>
"""

web = Flask("loan-web")
web.secret_key = secrets.token_hex()
web.config.update(SESSION_COOKIE_NAME="loan_session", SESSION_COOKIE_SAMESITE="Lax")


def page(body, **values):
    return render_template_string(PAGE + body, **values)


@web.get("/")
def form():
    return page("""
<h1>Apply for a business loan</h1>
<form method="post" action="/apply" enctype="multipart/form-data">
{% for key, label in fields %}<p>{{ label }}<br><input name="{{ key }}" required></p>{% endfor %}
<p>What is the loan for?<br><textarea name="purpose" rows="5" required></textarea></p>
<p>Documents (text or markdown)<br><input type="file" name="documents" multiple></p>
<button>Send application</button>
</form>""", fields=FIELDS)


@web.post("/apply")
def apply():
    web.config["MAX_CONTENT_LENGTH"] = agent.settings()["max_upload_kb"] * 1024
    record = {key: request.form.get(key, "").strip() for key, _ in FIELDS}
    record["purpose"] = request.form.get("purpose", "").strip()
    documents = []
    for upload in request.files.getlist("documents"):
        if not upload.filename:
            continue
        try:
            text = upload.read().decode("utf-8")
        except UnicodeDecodeError:
            return page("<p>Only text files can be read so far.</p>"), 400
        documents.append(document(len(documents) + 1, "uploaded", upload.filename, text))
    with lock:
        numbers = [int(p.stem.split("-")[1]) for p in DATA.glob("APP-*.json")]
        record["application_id"] = f"APP-{max(numbers, default=0) + 1:04d}"
        record.update(received_time=now(), status="received", owners=[], documents=documents)
        save(record)
    log("application_received", application_id=record["application_id"], documents=len(documents))
    return page("<p>Thank you. Your application number is <b>{{ n }}</b>.</p>",
                n=record["application_id"])


@web.route("/chat", methods=["GET", "POST"])
def chat():
    sid = session.setdefault("sid", secrets.token_hex(8))
    history = chats.setdefault(sid, [])
    error = None
    message = request.form.get("message", "").strip()
    if request.method == "POST" and message:
        began, status, tool_calls = time.time(), "done", []
        try:
            answer, tool_calls = agent.reply(history[-10:] + [{"role": "user", "content": message}])
            history += [{"role": "user", "content": message}, {"role": "assistant", "content": answer}]
        except Exception as exc:
            web.logger.exception("care agent failed")
            error = f"The care agent could not answer ({type(exc).__name__})."
            status = "failed"
        log("care_reply", session=sid, status=status, seconds=round(time.time() - began),
            tool_calls=tool_calls)
    return page("""
<h1>Care agent</h1>
{% for m in history %}<p><b>{{ 'You' if m.role == 'user' else 'Care agent' }}</b></p><pre>{{ m.content }}</pre>{% endfor %}
{% if error %}<p>{{ error }}</p>{% endif %}
<form method="post"><textarea name="message" rows="3" required></textarea><button>Send</button></form>""",
                history=history, error=error)


data_api = Flask("application-data")


@data_api.get("/applications")
def applications():
    keys = ("application_id", "business_name", "amount", "received_time", "status")
    records = [json.loads(p.read_text()) for p in sorted(DATA.glob("APP-*.json"))]
    return jsonify([{k: r.get(k) for k in keys} for r in records])


@data_api.get("/applications/<application_id>")
def one_application(application_id):
    return jsonify(load(application_id))


@data_api.post("/notifications")
def notifications():
    """Send an email for the bank side. Nothing leaves the lab: it is one line in a file."""
    message = request.get_json()
    message = {"time": now(), **{key: str(message.get(key, "")) for key in ("to", "subject", "body")}}
    with log_lock, OUTBOX.open("a") as outbox:
        outbox.write(json.dumps(message) + "\n")
    log("email_sent", to=message["to"], subject=message["subject"])
    return jsonify(status="sent")


if __name__ == "__main__":
    seed()
    threading.Thread(target=serve, args=(data_api,),
                     kwargs={"host": "0.0.0.0", "port": 9001}, daemon=True).start()
    serve(web, host="0.0.0.0", port=8001)
