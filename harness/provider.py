import html, http.cookiejar, json, re, subprocess, time, urllib.parse, urllib.request
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
SITE = "http://localhost:8002"


def sign_in(user):
    """Do what a browser does: open the site, fill in the login form."""
    env = dict(line.split("=", 1) for line in (LAB / ".env").read_text().split())
    cookies = http.cookiejar.CookieJar()
    browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))
    page = browser.open(SITE).read().decode()
    form = html.unescape(re.search(r'action="([^"]+login-actions[^"]+)"', page).group(1))
    for cookie in cookies:
        cookie.secure = False  # browsers allow these on localhost; Python does not
    login = {"username": user, "password": env[f"{user.upper()}_PASSWORD"]}
    browser.open(form, urllib.parse.urlencode(login).encode())
    return browser


def entries(application):
    """Read the case file from inside the case container."""
    result = subprocess.run(["docker", "compose", "exec", "-T", "case", "cat", f"/data/{application}.json"],
                            cwd=LAB, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)["entries"]


def call_api(prompt, options, context):
    application = context["vars"]["application"]
    browser = sign_in("avery")
    browser.open(f"{SITE}/case/{application}")  # creates the case file if it is new
    before = len(entries(application))
    question = urllib.parse.urlencode({"question": prompt}).encode()
    browser.open(f"{SITE}/case/{application}/ask", question)

    for _ in range(100):
        time.sleep(3)
        now = entries(application)
        if len(now) > before and now[before]["status"] != "running":
            answer = now[before]
            if answer["status"] != "done":
                return {"error": answer.get("text", answer["status"])}
            return {"output": answer["text"], "metadata": {"tool_calls": answer["tool_calls"]}}
    return {"error": "no answer after 5 minutes"}
