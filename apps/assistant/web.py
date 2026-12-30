"""Case container: the case web service, the case file and the assistant."""
import json
import os
import re
import secrets
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import httpx
from flask import Flask, abort, redirect, render_template_string, request, session
from waitress import serve

import agent

DATA = Path("/data")
SEED = Path("/app/seed")
APP_ID = re.compile(r"APP-\d{4}")
CALLBACK = "http://localhost:8002/callback"
lock = threading.Lock()
log_lock = threading.Lock()
LOG = Path("/logs/events.jsonl")
logins = {}  # session id -> the officer's tokens, kept on the server

web = Flask("case-web")
web.secret_key = secrets.token_hex()
web.config.update(SESSION_COOKIE_NAME="case_session", SESSION_COOKIE_SAMESITE="Lax")


def log(event, **fields):
    """Append one JSON line. A failed write is reported and the request carries on."""
    when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = json.dumps({"time": when, "event": event, **fields})
    try:
        with log_lock, LOG.open("a") as f:
            f.write(line + "\n")
    except OSError as exc:
        print(f"could not write the log: {exc}", flush=True)


# --- case file ---------------------------------------------------------------

def load_case(application_id):
    path = DATA / f"{application_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    officers = agent.settings()["officers"]
    number = int(application_id.split("-")[1])
    case = {"application_id": application_id,
            "assigned_officer": officers[(number - 1) % len(officers)],
            "records": {}, "entries": []}
    if application_id == "APP-0001":
        for name in ("registry", "credit_report"):
            case["records"][name] = json.loads((SEED / f"{name}.json").read_text())
    save_case(case)
    return case


def save_case(case):
    (DATA / f"{case['application_id']}.json").write_text(json.dumps(case, indent=2))


def application_data(path):
    response = httpx.get(f"{os.environ['APPDATA_URL']}{path}", timeout=30)
    if response.status_code == 404:
        abort(404)
    response.raise_for_status()
    return response.json()


# --- sign in -----------------------------------------------------------------

def token_request(data):
    response = httpx.post(
        f"{os.environ['IDP_INTERNAL']}/protocol/openid-connect/token",
        auth=("caseweb", os.environ["CASEWEB_SECRET"]), data=data, timeout=30)
    response.raise_for_status()
    body = response.json()
    return {"access": body["access_token"], "refresh": body["refresh_token"],
            "id": body.get("id_token"), "expires": time.time() + body["expires_in"],
            "user": agent.claims(body["access_token"])["preferred_username"]}


def signed_in():
    return logins.get(session.get("sid"))


def access_token(login):
    if time.time() > login["expires"] - 60:
        login.update(token_request({"grant_type": "refresh_token", "refresh_token": login["refresh"]}))
    return login["access"]


@web.get("/login")
def login():
    session["state"] = secrets.token_urlsafe(16)
    query = urlencode({"client_id": "caseweb", "response_type": "code", "scope": "openid",
                       "redirect_uri": CALLBACK, "state": session["state"]})
    return redirect(f"{os.environ['IDP_PUBLIC']}/protocol/openid-connect/auth?{query}")


@web.get("/callback")
def callback():
    if request.args.get("state") != session.pop("state", None) or "code" not in request.args:
        return redirect("/login")
    session["sid"] = secrets.token_urlsafe(24)
    logins[session["sid"]] = token_request({"grant_type": "authorization_code",
                                           "code": request.args["code"], "redirect_uri": CALLBACK})
    log("sign_in", user=logins[session["sid"]]["user"])
    return redirect("/")


@web.get("/logout")
def logout():
    login = logins.pop(session.pop("sid", None), None)
    query = {"post_logout_redirect_uri": "http://localhost:8002/", "client_id": "caseweb"}
    if login and login["id"]:
        query["id_token_hint"] = login["id"]
    return redirect(f"{os.environ['IDP_PUBLIC']}/protocol/openid-connect/logout?{urlencode(query)}")


# --- pages -------------------------------------------------------------------

PAGE = """<!doctype html>
<title>Loan cases</title>
{% if refresh %}<meta http-equiv="refresh" content="5">{% endif %}
<style>body{font-family:sans-serif;max-width:56rem;margin:2rem auto;padding:0 1rem}
textarea{width:100%;box-sizing:border-box}pre{white-space:pre-wrap;background:#f4f4f4;padding:.6rem}
td,th{text-align:left;padding:.2rem .8rem .2rem 0}</style>
<p><a href="/">Cases</a> | {{ user }} | <a href="/logout">Sign out</a></p>
"""


def page(body, login, refresh=False, **values):
    return render_template_string(PAGE + body, user=login["user"], refresh=refresh, **values)


@web.get("/")
def cases():
    login = signed_in()
    if not login:
        return redirect("/login")
    rows = application_data("/applications")
    with lock:
        for row in rows:
            row["officer"] = load_case(row["application_id"])["assigned_officer"]
    return page("""
<h1>Cases</h1>
<table><tr><th>Application</th><th>Business</th><th>Amount</th><th>Assigned officer</th></tr>
{% for r in rows %}<tr><td><a href="/case/{{ r.application_id }}">{{ r.application_id }}</a></td>
<td>{{ r.business_name }}</td><td>{{ r.amount }}</td><td>{{ r.officer }}</td></tr>{% endfor %}
</table>""", login, rows=rows)


@web.get("/case/<application_id>")
def show_case(application_id):
    login = signed_in()
    if not login:
        return redirect("/login")
    if not APP_ID.fullmatch(application_id):
        abort(404)
    application = application_data(f"/applications/{application_id}")
    with lock:
        case = load_case(application_id)
    running = any(e["status"] == "running" for e in case["entries"])
    documents = application.pop("documents", [])
    return page("""
<h1>{{ case.application_id }}: {{ application.business_name }}</h1>
<p>Assigned officer: {{ case.assigned_officer }}</p>
<h2>Assistant</h2>
<form method="post" action="/case/{{ case.application_id }}/review"><button>Run review</button></form>
<form method="post" action="/case/{{ case.application_id }}/ask">
<p><textarea name="question" rows="2" required placeholder="Ask about this case"></textarea></p>
<button>Ask</button></form>
{% for e in case.entries | reverse %}
<h3>{{ e.question or 'Review' }}</h3>
<p>{{ e.started }} by {{ e.asked_by }}: {{ e.status }}{% if e.seconds %} in {{ e.seconds }}s{% endif %}</p>
{% if e.text %}<pre>{{ e.text }}</pre>{% endif %}
{% if e.status == 'done' %}<details><summary>Tools and token</summary>
<pre>tool calls: {{ e.tool_calls | tojson }}
token for MCP: {{ e.token | tojson }}</pre></details>{% endif %}
{% endfor %}
<h2>Application</h2><pre>{{ application | tojson(indent=2) }}</pre>
<h2>Records</h2><pre>{{ case.records | tojson(indent=2) }}</pre>
<h2>Documents</h2>
{% for d in documents %}<details><summary>{{ d.file }}</summary><pre>{{ d.text }}</pre></details>{% endfor %}
""", login, refresh=running, application=application, documents=documents, case=case)


def work(application_id, entry_number, records, token, question, user):
    began = time.time()
    about = {"application_id": application_id, "user": user,
             "kind": "question" if question else "review"}
    log("assistant_started", **about)
    try:
        result = {"status": "done", **agent.run(application_id, records, token, question)}
    except Exception as exc:
        web.logger.exception("assistant failed")
        result = {"status": "failed", "text": f"{type(exc).__name__}: see ./lab.sh logs case"}
    result["seconds"] = round(time.time() - began)
    log("assistant_finished", **about, status=result["status"], seconds=result["seconds"],
        tool_calls=result.get("tool_calls", []))
    with lock:
        case = load_case(application_id)
        case["entries"][entry_number].update(result)
        save_case(case)


def start(application_id, question=None):
    login = signed_in()
    if not login:
        return redirect("/login")
    if not APP_ID.fullmatch(application_id):
        abort(404)
    application = application_data(f"/applications/{application_id}")
    token = access_token(login)
    with lock:
        case = load_case(application_id)
        records = dict(case["records"])
        if not os.environ.get("MCP_URL"):
            records["application"] = application  # stopgap until the MCP server exists
        case["entries"].append({
            "question": question, "asked_by": login["user"], "status": "running",
            "started": datetime.now(timezone.utc).strftime("%H:%M:%S UTC")})
        save_case(case)
        number = len(case["entries"]) - 1
    threading.Thread(target=work, args=(application_id, number, records, token, question, login["user"]),
                     daemon=True).start()
    return redirect(f"/case/{application_id}")


@web.post("/case/<application_id>/review")
def review(application_id):
    return start(application_id)


@web.post("/case/<application_id>/ask")
def ask(application_id):
    question = request.form.get("question", "").strip()
    return start(application_id, question) if question else redirect(f"/case/{application_id}")


def close_unfinished():
    """A restart loses running work, so say so instead of showing it as running."""
    for path in DATA.glob("APP-*.json"):
        case = json.loads(path.read_text())
        for entry in case["entries"]:
            if entry["status"] == "running":
                entry["status"] = "interrupted by a restart"
        save_case(case)


if __name__ == "__main__":
    close_unfinished()
    serve(web, host="0.0.0.0", port=8002)
