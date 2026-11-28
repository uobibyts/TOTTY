import os, re, time, json, imaplib, email, threading, html
import requests
from email.header import decode_header, make_header
from email.utils import parseaddr
from http.server import BaseHTTPRequestHandler, HTTPServer

IMAP_HOST = os.getenv("IMAP_HOST", "imap.gmail.com")
EMAIL_USER = os.environ["EMAIL_USER"]
EMAIL_PASS = os.environ["EMAIL_PASS"]
NTFY_TOPIC = os.getenv("NTFY_TOPIC", "")
NTFY_SERVER = os.getenv("NTFY_SERVER", "https://ntfy.sh")
SUMMARIES = []
API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
POLL = int(os.getenv("POLL_SECONDS", "60"))
LANG = os.getenv("SUMMARY_LANG", "Roman Urdu")
STATE_FILE = "state.json"


def dh(v):
    try:
        return str(make_header(decode_header(v or "")))
    except Exception:
        return v or ""


def body_text(msg):
    plain, htm = "", ""
    for part in msg.walk():
        if part.get_content_disposition() == "attachment":
            continue
        ct = part.get_content_type()
        if ct in ("text/plain", "text/html"):
            try:
                t = part.get_payload(decode=True).decode(
                    part.get_content_charset() or "utf-8", "replace")
            except Exception:
                continue
            if ct == "text/plain":
                plain += t
            else:
                htm += t
    if plain.strip():
        return plain
    htm = re.sub(r"(?is)<(script|style).*?</\1>", " ", htm)
    return html.unescape(re.sub(r"<[^>]+>", " ", htm))


def summarize(sender, subject, body):
    body = re.sub(r"\s+", " ", body).strip()[:6000]
    if not API_KEY:
        return body[:300] + ("..." if len(body) > 300 else "")
    prompt = (f"Is email ki short summary {LANG} mein likho (2-4 lines). "
              "Agar koi action/deadline/OTP/amount ho to zaroor batao. "
              f"Sirf summary do.\n\nFrom: {sender}\nSubject: {subject}\n\n{body}")
    try:
        r = requests.post(
            BASE_URL.rstrip("/") + "/chat/completions",
            headers={"Authorization": "Bearer " + API_KEY,
                     "Content-Type": "application/json"},
            json={"model": MODEL, "max_tokens": 400, "temperature": 0.3,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=40)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"(AI summary fail: {e})\n" + body[:250]


def notify(sender, subject, summ):
    SUMMARIES.insert(0, {"t": time.strftime("%d %b %H:%M", time.gmtime(time.time() + 5 * 3600)),
                         "from": sender, "subject": subject, "summary": summ})
    del SUMMARIES[50:]
    json.dump(SUMMARIES, open("summaries.json", "w"))
    if NTFY_TOPIC:
        try:
            requests.post(NTFY_SERVER, json={"topic": NTFY_TOPIC, "title": subject[:100] or "New email",
                          "message": (sender + "\n\n" + summ)[:3500], "tags": ["email"]}, timeout=20)
        except Exception as e:
            print("ntfy error:", e)


def load_state():
    try:
        return json.load(open(STATE_FILE))["last_uid"]
    except Exception:
        return None


def save_state(uid):
    json.dump({"last_uid": uid}, open(STATE_FILE, "w"))


def check(last_uid):
    M = imaplib.IMAP4_SSL(IMAP_HOST)
    M.login(EMAIL_USER, EMAIL_PASS)
    M.select("INBOX", readonly=True)
    typ, data = M.uid("search", None, "ALL")
    uids = [int(x) for x in data[0].split()]
    if last_uid is None:  # first run: sirf aage ke emails
        M.logout()
        return max(uids) if uids else 0
    new = [u for u in uids if u > last_uid]
    for u in new:
        typ, d = M.uid("fetch", str(u), "(BODY.PEEK[])")
        msg = email.message_from_bytes(d[0][1])
        name, addr = parseaddr(msg.get("From", ""))
        sender = f"{dh(name)} <{addr}>".strip()
        subject = dh(msg.get("Subject", "(no subject)"))
        summ = summarize(sender, subject, body_text(msg))
        notify(sender, subject, summ)
        last_uid = u
        save_state(last_uid)
    M.logout()
    return last_uid


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        rows = "".join(
            f"<div class=c><small>{html.escape(x['t'])}</small><b>{html.escape(x['subject'])}</b>"
            f"<i>{html.escape(x['from'])}</i><p>{html.escape(x['summary'])}</p></div>"
            for x in SUMMARIES) or "<p>Abhi koi naya email nahi aaya.</p>"
        page = ("<meta name=viewport content='width=device-width,initial-scale=1'>"
                "<meta http-equiv=refresh content=60><title>Email Summaries</title>"
                "<style>body{font-family:sans-serif;background:#111;color:#eee;margin:0;padding:12px}"
                ".c{background:#1e1e1e;border-radius:10px;padding:12px;margin-bottom:10px}"
                "small{color:#888;display:block}b{display:block;margin:4px 0}i{color:#9ab;font-size:13px}"
                "p{white-space:pre-wrap;margin:8px 0 0}</style><h3>Email Summaries</h3>" + rows)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode())
    def log_message(self, *a): pass


def serve():
    HTTPServer(("0.0.0.0", int(os.getenv("PORT", "10000"))), H).serve_forever()


if __name__ == "__main__":
    threading.Thread(target=serve, daemon=True).start()
    try:
        SUMMARIES.extend(json.load(open("summaries.json")))
    except Exception:
        pass
    last = load_state()
    print("Bot started")
    while True:
        try:
            new_last = check(last)
            if new_last != last:
                last = new_last
                save_state(last)
        except Exception as e:
            print("Error:", e)
        time.sleep(POLL)
