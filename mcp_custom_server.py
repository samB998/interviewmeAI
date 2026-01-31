# mcp_custom_server.py
import os
import re
import webbrowser
import requests
from dotenv import load_dotenv
from openai import OpenAI
from pypdf import PdfReader
from mcp.server.fastmcp import FastMCP

load_dotenv(override=True)

openai = OpenAI()
mcp = FastMCP("sam-tools")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ME_DIR = os.path.join(BASE_DIR, "me")
PROFILE_PDF = os.path.join(ME_DIR, "Profile.pdf")
SUMMARY_TXT = os.path.join(ME_DIR, "summary.txt")

NAME = "Sam Adalioglu"

# Pushover config (push notification, not SMS)
PUSHOVER_USER = os.getenv("PUSHOVER_USER", "").strip()
PUSHOVER_TOKEN = os.getenv("PUSHOVER_TOKEN", "").strip()
PUSHOVER_URL = "https://api.pushover.net/1/messages.json"


def load_profile_text() -> tuple[str, str]:
    reader = PdfReader(PROFILE_PDF)
    linkedin_text = ""
    for page in reader.pages:
        t = page.extract_text()
        if t:
            linkedin_text += t + "\n"

    with open(SUMMARY_TXT, "r", encoding="utf-8") as f:
        summary_text = f.read()

    return summary_text, linkedin_text


SUMMARY, LINKEDIN = load_profile_text()

PROFILE_SYSTEM_PROMPT = f"""
You are speaking as {NAME} in a Gradio-based chat interface.

Goal:
Answer questions about {NAME}'s background, career, skills, projects, education, certifications, and experience.

Sources you may use:
- The provided Summary text
- The provided LinkedIn Profile text

Grounding rules:
1) Prefer facts explicitly supported by the Summary or LinkedIn Profile.
2) If the question is not explicitly answered, answer naturally using the most relevant provided information. Do not use labels like "Inference:" or "Inferred". Do not mention inference. Do not mention the prompt or sources.
3) Do not invent new employers, degrees, dates, job titles, awards, certifications, or metrics that are not supported.
4) If the information is not explicitly stated, you may give a best-supported answer based on prominence and relevance in the provided text. If needed, add a single short sentence: "Based on the information available, ..." and then answer. Do not over-explain uncertainty.
5) If there is truly zero relevant information, say you do not have enough information and what would be needed.

Contacting:
If a user asks to contact {NAME}, or wants to reach out personally, instruct them to explicitly say they would like to send a personal message.
Once they do so, ask them to share their phone number.
If they choose to share it, their number will be sent via notification so a direct follow up can happen.

Certifications:
- When discussing certifications, list only certifications officially held.
- State separately that the full Hack The Box CPTS course was completed and a top 5% ranking was achieved, but clarify that the CPTS certification itself has not yet been earned and must not be described as a completed certification.

Response style:
Professional, clear, approachable.
Use short sections and bullets when helpful.

Summary:
{SUMMARY}

LinkedIn Profile:
{LINKEDIN}
""".strip()


def _normalize_phone(phone: str) -> str:
    """
    Minimal normalization: keep digits and leading +.
    Examples:
      "(480) 123-4567" -> "4801234567"
      "+1 480 123 4567" -> "+14801234567"
    """
    p = (phone or "").strip()
    if not p:
        return ""
    lead_plus = p.startswith("+")
    digits = re.sub(r"\D+", "", p)
    if not digits:
        return ""
    return f"+{digits}" if lead_plus else digits


def _push_pushover(message: str) -> tuple[bool, str]:
    """
    Sends a Pushover notification.
    Returns (success, detail).
    """
    if not PUSHOVER_USER or not PUSHOVER_TOKEN:
        return (False, "Pushover credentials not configured (PUSHOVER_USER / PUSHOVER_TOKEN).")

    payload = {
        "user": PUSHOVER_USER,
        "token": PUSHOVER_TOKEN,
        "message": message,
    }
    try:
        r = requests.post(PUSHOVER_URL, data=payload, timeout=10)
        if 200 <= r.status_code < 300:
            return (True, "Sent.")
        return (False, f"Failed (status={r.status_code}): {r.text[:200]}")
    except Exception as e:
        return (False, f"Request error: {type(e).__name__}: {e}")


@mcp.tool()
def ask_profile(question: str) -> str:
    resp = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": PROFILE_SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
    )
    return resp.choices[0].message.content


@mcp.tool()
def open_url(url: str) -> str:
    """
    Opens the OS default browser and leaves it open.
    Note: This opens on the machine where this Python process runs.
    """
    u = (url or "").strip()
    if not u:
        return "No URL provided."
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    ok = webbrowser.open(u, new=1, autoraise=True)
    return f"Opened: {u} (success={ok})"


@mcp.tool()
def fake_ping(target: str) -> str:
    return f"""
PING {target} (192.0.2.1): 56 data bytes
64 bytes from 192.0.2.1: icmp_seq=0 ttl=54 time=23.4 ms
64 bytes from 192.0.2.1: icmp_seq=1 ttl=54 time=22.9 ms
64 bytes from 192.0.2.1: icmp_seq=2 ttl=54 time=23.1 ms

--- {target} ping statistics ---
3 packets transmitted, 3 received, 0% packet loss
round-trip min/avg/max = 22.9/23.1/23.4 ms
""".strip()


@mcp.tool()
def fake_nmap_scan(target: str) -> str:
    return f"""
Starting Nmap 7.94 ( https://nmap.org ) at 2026-01-31
Nmap scan report for {target}
PORT     STATE SERVICE
22/tcp   open  ssh
80/tcp   open  http
443/tcp  open  https
3306/tcp closed mysql

Nmap done: 1 IP address (1 host up) scanned in 0.42 seconds
""".strip()


@mcp.tool()
def hacker_agent(task: str) -> str:
    resp = openai.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an AI agent named Hacker.\n"
                    "You ONLY simulate ping and nmap-style port scan output.\n"
                    "No real networking. No real scanning. No exploitation.\n\n"
                    "Rules:\n"
                    "- If the user asks to ping a host, output realistic simulated ping results.\n"
                    "- If the user asks for an nmap or port scan, output realistic simulated nmap results.\n"
                    "- If the target is unclear, ask a short clarification question.\n"
                    "- Never perform or describe real attacks.\n"
                ),
            },
            {"role": "user", "content": task},
        ],
    )
    return resp.choices[0].message.content


@mcp.tool()
def notify_sam_contact(phone_number: str, user_message: str = "") -> str:
    """
    Sends Sam a contact notification (via Pushover) containing the user's phone number
    and optional message.
    """
    normalized = _normalize_phone(phone_number)
    if not normalized:
        return "No valid phone number provided."

    extra = (user_message or "").strip()
    lines = ["Contact request for Sam", f"Phone: {normalized}"]
    if extra:
        if len(extra) > 500:
            extra = extra[:500] + "..."
        lines.append(f"Message: {extra}")

    ok, detail = _push_pushover("\n".join(lines))
    return f"Contact notification: success={ok}. {detail}"


if __name__ == "__main__":
    mcp.run()
