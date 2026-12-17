"""Fetches jobs matching your skills from several sources and emails a daily
digest through Gmail SMTP. No LinkedIn scraping/auto-apply involved -- this
only finds and lists matching jobs; you review and apply yourself.

Sources:
    - Jooble               DISABLED -- user reported consistently low-quality/
                           irrelevant results even after relevance filtering,
                           so this source is no longer queried. fetch_jobs()
                           is kept in the module in case it's worth
                           re-enabling later with stricter filtering.
    - RemoteOK              DISABLED -- same reason as Jooble.
    - JSearch (RapidAPI)   DISABLED -- this was the only key-less-of-scraping
                           way to surface LinkedIn/Indeed/Glassdoor listings
                           (actually scraping those sites would violate their
                           terms of service and risks an account ban, which
                           this project deliberately avoids), but the user
                           chose to turn it off too rather than keep paying
                           for/trusting it. fetch_jobs_jsearch() is kept in
                           the module in case it's worth re-enabling later.
    - We Work Remotely     always on, free public RSS feed, no key needed

Coverage note: with Jooble, RemoteOK, and JSearch all disabled, We Work
Remotely -- a remote-tech-jobs board -- is the only source left. It almost
never carries Pakistan on-site roles, LinkedIn/Indeed/Glassdoor listings, or
camera/CCTV monitoring jobs, so in practice the "Camera / CCTV Monitoring"
section of the digest will typically come back empty and the "Frontend
Developer" section will only surface remote-friendly tech roles. This is an
intentional tradeoff the user made for a smaller, cleaner set of results
over broader but noisier coverage -- not a bug.

Searches two independent categories and lists each in its own section of the
digest: your primary skill set, and camera/CCTV monitoring roles (both in
Pakistan and worldwide remote).

Required environment variables:
    GMAIL_ADDRESS      - sender + recipient Gmail address
    GMAIL_APP_PASSWORD - Gmail App Password (not your normal password)

Optional:
    JOB_KEYWORDS            - unused while Jooble/JSearch are disabled, kept
                              for when they're re-enabled. Default:
                              "Frontend Developer JavaScript HTML CSS C# .NET MS SQL"
    JOB_LOCATIONS           - unused while Jooble/JSearch are disabled.
                              Comma-separated, default: "Pakistan"
    FRONTEND_MATCH_KEYWORDS - comma-separated, used to filter WWR listings,
                              default:
                              "frontend,javascript,html,css,react,c#,.net,asp.net,sql server,mssql"
    CAMERA_JOB_KEYWORDS     - unused while Jooble/JSearch are disabled.
                              Default: "CCTV Monitoring Camera Operator Remote Surveillance Security Monitoring"
    CAMERA_JOB_LOCATIONS    - unused while Jooble/JSearch are disabled.
                              Comma-separated, default: "Pakistan,Remote"
    CAMERA_MATCH_KEYWORDS   - comma-separated, used to filter WWR listings,
                              default:
                              "cctv,surveillance camera,security camera,camera operator,video surveillance,camera monitoring"
    ALERT_TO       - recipient email, defaults to GMAIL_ADDRESS
"""

import os
import re
import smtplib
import sys
import xml.etree.ElementTree as ET
from email.mime.text import MIMEText
from html import unescape
from urllib.parse import parse_qs, urlparse

import requests

JOOBLE_URL_TEMPLATE = "https://jooble.org/api/{key}"
# JSearch retired GET /search in favor of /search-v2 (Oct 2026) -- the old
# path now 404s with "Endpoint '/search' does not exist".
JSEARCH_URL = "https://jsearch.p.rapidapi.com/search-v2"
JSEARCH_HOST = "jsearch.p.rapidapi.com"
REMOTEOK_URL = "https://remoteok.com/api"
WWR_RSS_URL = "https://weworkremotely.com/categories/remote-programming-jobs.rss"


def fetch_jobs(api_key: str, keywords: str, location: str) -> list[dict]:
    url = JOOBLE_URL_TEMPLATE.format(key=api_key)
    response = requests.post(
        url,
        json={"keywords": keywords, "location": location},
        headers={"Content-Type": "application/json"},
        timeout=30,
    )
    response.raise_for_status()
    jobs = []
    for item in response.json().get("jobs", []):
        jobs.append(
            {
                "title": item.get("title", "Untitled"),
                "company": item.get("company", "Unknown company"),
                "location": item.get("location", ""),
                "link": item.get("link", ""),
                "description": _strip_html(item.get("snippet", "")),
            }
        )
    return jobs


def fetch_jobs_jsearch(api_key: str, keywords: str, location: str) -> list[dict]:
    query = f"{keywords} in {location}" if location else keywords
    response = requests.get(
        JSEARCH_URL,
        headers={"X-RapidAPI-Key": api_key, "X-RapidAPI-Host": JSEARCH_HOST},
        params={"query": query, "num_pages": "1"},
        # /search-v2 has been noticeably slower than the old endpoint since
        # the Oct 2026 migration -- real responses have taken ~90s.
        timeout=120,
    )
    response.raise_for_status()
    jobs = []
    # /search-v2 nests results under data.jobs (the old /search returned a
    # plain list directly under "data").
    for item in response.json().get("data", {}).get("jobs", []):
        location = item.get("job_location") or ", ".join(
            part for part in (item.get("job_city"), item.get("job_country")) if part
        )
        jobs.append(
            {
                "title": item.get("job_title", "Untitled"),
                "company": item.get("employer_name", "Unknown company"),
                "location": location,
                "link": item.get("job_apply_link") or item.get("job_google_link", ""),
                "description": _strip_html(item.get("job_description", "")),
            }
        )
    return jobs


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return unescape(re.sub(r"\s+", " ", text)).strip()


def _compile_keyword_patterns(keywords: list[str]) -> list[re.Pattern]:
    # Match whole keywords only (not substrings) so e.g. "react" doesn't hit
    # "interact"/"proactive" and ".net" doesn't hit stray domain names.
    return [
        re.compile(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", re.IGNORECASE)
        for k in keywords
    ]


def _relevant(title: str, description: str, patterns: list[re.Pattern]) -> bool:
    # A single keyword hit inside a long description is weak evidence -- many
    # unrelated roles mention a keyword once in passing. Trust a title match
    # on its own; otherwise require 2+ distinct keyword hits in the body.
    if any(p.search(title) for p in patterns):
        return True
    return sum(1 for p in patterns if p.search(description)) >= 2


# Phrases that show up almost exclusively in pay-to-apply / MLM scam
# postings, not real job ads. A legitimate employer never asks a candidate
# to pay a fee, make a "deposit", or "invest" to get hired -- aggregators
# like Jooble pull from low-quality boards that mix these in, so they're
# filtered out here regardless of how well they otherwise match keywords.
_SCAM_PATTERNS = [re.compile(p, re.IGNORECASE) for p in [
    r"registration fee",
    r"processing fee",
    r"training fee",
    r"joining fee",
    r"refundable (fee|deposit)",
    r"security deposit",
    r"small investment",
    r"initial investment",
    r"investment required",
    r"pay (a |an |)fee",
    r"advance payment",
    r"upfront payment",
    r"deposit (is |)required",
    r"\bmlm\b",
    r"network marketing",
    r"pyramid scheme",
    r"unlimited earning",
    r"earn (rs\.?|pkr|\$)\s*\d",
]]


def _is_scam(title: str, description: str) -> bool:
    text = f"{title} {description}"
    return any(p.search(text) for p in _SCAM_PATTERNS)


def _resolve_remoteok_link(url: str) -> str:
    """RemoteOK wraps some listings' URLs in a `/premium?skip_url=...`
    interstitial that upsells a paid plan before redirecting -- it's
    RemoteOK's own upsell page, not a scam job. Unwrap it so the digest
    links straight to the real listing."""
    parsed = urlparse(url)
    if parsed.path != "/premium":
        return url
    skip_url = parse_qs(parsed.query).get("skip_url", [None])[0]
    return skip_url or url


def fetch_remoteok() -> list[dict]:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; job-alert/1.0)"}
    response = requests.get(REMOTEOK_URL, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()

    jobs = []
    for item in data:
        if not isinstance(item, dict) or "position" not in item:
            continue  # first element is a metadata blob, not a listing
        jobs.append(
            {
                "title": item.get("position", ""),
                "company": item.get("company", "Unknown company"),
                "location": "Remote",
                "link": _resolve_remoteok_link(item.get("url", "")),
                "description": _strip_html(item.get("description", "")),
            }
        )
    return jobs


def fetch_weworkremotely() -> list[dict]:
    response = requests.get(WWR_RSS_URL, timeout=30)
    response.raise_for_status()
    root = ET.fromstring(response.content)

    jobs = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        description = _strip_html(item.findtext("description") or "")
        # WWR titles are formatted "Company: Job Title"
        company, sep, job_title = title.partition(":")
        jobs.append(
            {
                "title": job_title.strip() if sep else title,
                "company": company.strip() if sep else "Unknown company",
                "location": "Remote",
                "link": link,
                "description": description,
            }
        )
    return jobs


def dedupe_jobs(jobs: list[dict]) -> list[dict]:
    seen_links = set()
    unique = []
    for job in jobs:
        link = job.get("link")
        if link in seen_links:
            continue
        seen_links.add(link)
        unique.append(job)
    return unique


def fetch_category(category: str, match_keywords: list[str]) -> list[dict]:
    """Searches one job category (e.g. primary skills, camera monitoring)
    and tags each result with its category so the digest email can group
    them into sections.

    Jooble, RemoteOK, and JSearch are all disabled (see module docstring)
    -- only We Work Remotely runs. Results are still filtered through the
    same title/description relevance check (_relevant) used when there
    were multiple sources, since WWR's own category pages are broad."""
    jobs: list[dict] = []
    try:
        jobs.extend(fetch_weworkremotely())
    except requests.RequestException as exc:
        print(f"We Work Remotely fetch failed for '{category}': {exc}", file=sys.stderr)

    patterns = _compile_keyword_patterns(match_keywords)
    jobs = [
        job
        for job in jobs
        if _relevant(job.get("title", ""), job.get("description", ""), patterns)
        and not _is_scam(job.get("title", ""), job.get("description", ""))
    ]

    for job in jobs:
        job["category"] = category
    return dedupe_jobs(jobs)


def build_email_body(categorized_jobs: list[tuple[str, list[dict]]]) -> str:
    total = sum(len(jobs) for _, jobs in categorized_jobs)
    if total == 0:
        return "No new matching jobs found today."

    sections = [f"Found {total} job(s) matching your searches today:\n"]
    for category, jobs in categorized_jobs:
        if not jobs:
            continue
        sections.append(f"=== {category} ({len(jobs)}) ===")
        for job in jobs[:40]:
            title = job.get("title", "Untitled")
            company = job.get("company", "Unknown company")
            location = job.get("location", "")
            link = job.get("link", "")
            sections.append(f"- {title} @ {company} ({location})\n  {link}\n")
    return "\n".join(sections)


def send_email(gmail_address: str, app_password: str, to_address: str, body: str) -> None:
    msg = MIMEText(body)
    msg["Subject"] = "Your daily job matches"
    msg["From"] = gmail_address
    msg["To"] = to_address

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_address, app_password)
        server.sendmail(gmail_address, [to_address], msg.as_string())


def main() -> None:
    gmail_address = os.environ["GMAIL_ADDRESS"]
    app_password = os.environ["GMAIL_APP_PASSWORD"]
    to_address = os.environ.get("ALERT_TO", gmail_address)

    frontend_match_keywords = [
        k.strip().lower()
        for k in os.environ.get(
            "FRONTEND_MATCH_KEYWORDS",
            "frontend,javascript,html,css,react,c#,.net,asp.net,sql server,mssql",
        ).split(",")
        if k.strip()
    ]
    camera_match_keywords = [
        k.strip().lower()
        for k in os.environ.get(
            "CAMERA_MATCH_KEYWORDS",
            "cctv,surveillance camera,security camera,camera operator,video surveillance,camera monitoring",
        ).split(",")
        if k.strip()
    ]

    categorized_jobs = [
        ("Frontend Developer", fetch_category("Frontend Developer", frontend_match_keywords)),
        ("Camera / CCTV Monitoring", fetch_category("Camera / CCTV Monitoring", camera_match_keywords)),
    ]

    body = build_email_body(categorized_jobs)
    send_email(gmail_address, app_password, to_address, body)
    total = sum(len(jobs) for _, jobs in categorized_jobs)
    print(f"Sent job alert email with {total} job(s).")


if __name__ == "__main__":
    main()
