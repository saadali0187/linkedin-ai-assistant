"""Fetches jobs matching your skills from several sources and emails a daily
digest through Gmail SMTP. No LinkedIn scraping/auto-apply involved -- this
only finds and lists matching jobs; you review and apply yourself.

Sources:
    - Jooble              always on, free key required
    - JSearch (RapidAPI)   optional -- also surfaces LinkedIn/Indeed/Glassdoor,
                           needs a RAPIDAPI_KEY (free signup required, there's
                           no key-less way to pull LinkedIn/Indeed listings
                           short of scraping, which this project deliberately
                           does not do). RapidAPI retired JSearch's old
                           GET /search in Oct 2026 in favor of /search-v2,
                           which has been noticeably slower (~90s+ per
                           request) -- failures here don't break the other
                           sources, each call is wrapped in try/except.
    - RemoteOK             always on, free public API, no key needed
    - We Work Remotely     always on, free public RSS feed, no key needed

Coverage note: RemoteOK/WWR are tech-remote-work boards, so they rarely (if
ever) carry camera/CCTV monitoring listings -- that category leans on Jooble
(and JSearch, if enabled) for real results. This is a coverage gap in what
these free boards carry, not a bug.

Searches two independent categories and lists each in its own section of the
digest: your primary skill set, and camera/CCTV monitoring roles (both in
Pakistan and worldwide remote).

Required environment variables:
    JOOBLE_API_KEY     - free key from https://jooble.org/api/about
    GMAIL_ADDRESS      - sender + recipient Gmail address
    GMAIL_APP_PASSWORD - Gmail App Password (not your normal password)

Optional:
    JOB_KEYWORDS            - default: "Frontend Developer JavaScript HTML CSS C# .NET MS SQL"
    JOB_LOCATIONS           - comma-separated, default: "Pakistan"
    FRONTEND_MATCH_KEYWORDS - comma-separated, used to filter RemoteOK/WWR
                              listings, default:
                              "frontend,javascript,html,css,react,c#,.net,asp.net,sql server,mssql"
    CAMERA_JOB_KEYWORDS     - default: "CCTV Monitoring Camera Operator Remote Surveillance Security Monitoring"
    CAMERA_JOB_LOCATIONS    - comma-separated, default: "Pakistan,Remote"
    CAMERA_MATCH_KEYWORDS   - comma-separated, used to filter RemoteOK/WWR
                              listings, default:
                              "cctv,surveillance camera,security camera,camera operator,video surveillance,camera monitoring"
    ALERT_TO       - recipient email, defaults to GMAIL_ADDRESS
    RAPIDAPI_KEY   - free key from https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch
                     enables the JSearch source, which also surfaces LinkedIn
                     job postings alongside Indeed/Glassdoor/etc.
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


def fetch_category(
    category: str,
    jooble_key: str,
    rapidapi_key: str,
    keywords: str,
    locations: list[str],
    match_keywords: list[str],
) -> list[dict]:
    """Searches one job category (e.g. primary skills, camera monitoring)
    across all configured locations and tags each result with its category
    so the digest email can group them into sections.

    Every source's raw results are filtered through the same title/
    description relevance check (_relevant) before being included --
    Jooble and JSearch do their own loose keyword matching server-side and
    will happily return a job that only mentions one search term in
    passing, so without this filter the digest fills up with irrelevant
    results."""
    jobs: list[dict] = []
    for location in locations:
        location = location.strip()
        if location.lower() == "remote":
            # "Remote" isn't a real place Jooble understands as a location -
            # leave location blank to search worldwide and push "remote"
            # into the keywords so results are filtered to remote roles.
            search_location = ""
            search_keywords = f"{keywords} remote"
        else:
            search_location = location
            search_keywords = keywords
        try:
            jobs.extend(fetch_jobs(jooble_key, search_keywords, search_location))
        except requests.RequestException as exc:
            print(f"Jooble fetch failed for '{category}' in '{location}': {exc}", file=sys.stderr)

        if rapidapi_key:
            try:
                jobs.extend(fetch_jobs_jsearch(rapidapi_key, search_keywords, search_location))
            except requests.RequestException as exc:
                print(f"JSearch fetch failed for '{category}' in '{location}': {exc}", file=sys.stderr)

    # RemoteOK and WWR are global remote-job boards, not location-scoped --
    # fetch each once per category instead of once per location.
    try:
        jobs.extend(fetch_remoteok())
    except requests.RequestException as exc:
        print(f"RemoteOK fetch failed for '{category}': {exc}", file=sys.stderr)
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
    api_key = os.environ["JOOBLE_API_KEY"]
    gmail_address = os.environ["GMAIL_ADDRESS"]
    app_password = os.environ["GMAIL_APP_PASSWORD"]
    to_address = os.environ.get("ALERT_TO", gmail_address)
    rapidapi_key = os.environ.get("RAPIDAPI_KEY", "")

    keywords = os.environ.get(
        "JOB_KEYWORDS", "Frontend Developer JavaScript HTML CSS C# .NET MS SQL"
    )
    locations = os.environ.get("JOB_LOCATIONS", "Pakistan").split(",")
    frontend_match_keywords = [
        k.strip().lower()
        for k in os.environ.get(
            "FRONTEND_MATCH_KEYWORDS",
            "frontend,javascript,html,css,react,c#,.net,asp.net,sql server,mssql",
        ).split(",")
        if k.strip()
    ]

    camera_keywords = os.environ.get(
        "CAMERA_JOB_KEYWORDS",
        "CCTV Monitoring Camera Operator Remote Surveillance Security Monitoring",
    )
    camera_locations = os.environ.get("CAMERA_JOB_LOCATIONS", "Pakistan,Remote").split(",")
    camera_match_keywords = [
        k.strip().lower()
        for k in os.environ.get(
            "CAMERA_MATCH_KEYWORDS",
            "cctv,surveillance camera,security camera,camera operator,video surveillance,camera monitoring",
        ).split(",")
        if k.strip()
    ]

    categorized_jobs = [
        (
            "Frontend Developer",
            fetch_category("Frontend Developer", api_key, rapidapi_key, keywords, locations, frontend_match_keywords),
        ),
        (
            "Camera / CCTV Monitoring",
            fetch_category(
                "Camera / CCTV Monitoring",
                api_key,
                rapidapi_key,
                camera_keywords,
                camera_locations,
                camera_match_keywords,
            ),
        ),
    ]

    body = build_email_body(categorized_jobs)
    send_email(gmail_address, app_password, to_address, body)
    total = sum(len(jobs) for _, jobs in categorized_jobs)
    print(f"Sent job alert email with {total} job(s).")


if __name__ == "__main__":
    main()
