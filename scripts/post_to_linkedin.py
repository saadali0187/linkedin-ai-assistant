"""Posts a fresh, Claude-generated insight to LinkedIn using the official
LinkedIn API (UGC Posts endpoint, w_member_social scope). An on-brand image
card is generated automatically (see generate_image.py) and attached -- no
manual artwork needed.

Required environment variables:
    LINKEDIN_ACCESS_TOKEN  - OAuth access token with w_member_social scope
    LINKEDIN_PERSON_URN    - e.g. "urn:li:person:AbCdEfGhIj"
    ANTHROPIC_API_KEY      - used to generate a fresh topic/headline/body

Optional:
    WITH_IMAGE  - "false" to post text-only. Defaults to "true".

State:
    state/design_history.json - topics, headlines, and image concepts
                                 already used, so Claude never repeats a
                                 topic and the image layout doesn't repeat
                                 back-to-back.
    state/post_index.txt      - only touched as a fallback if the Claude API
                                 call fails, so a Claude outage never blocks
                                 the daily post.
"""

import json
import os
import re
import sys
import tempfile

import requests

from content_generator import generate_content
from content_pool import AI_POSTS, FOLLOW_CTA
from generate_image import generate_post_image

STATE_DIR = os.path.join(os.path.dirname(__file__), "..", "state")
POST_STATE_FILE = os.path.join(STATE_DIR, "post_index.txt")
DESIGN_HISTORY_FILE = os.path.join(STATE_DIR, "design_history.json")

UGC_POSTS_URL = "https://api.linkedin.com/v2/ugcPosts"
REGISTER_UPLOAD_URL = "https://api.linkedin.com/v2/assets?action=registerUpload"

# Maps a topic keyword (matched as a whole word/token against the post's
# topic + headline + body) to one or more LinkedIn hashtags, so posts are
# discoverable to people outside the current follower base, not just the
# existing network. A pattern can map to several tags (e.g. AI gets an extra
# tag) since AI posts have been measurably outperforming everything else on
# impressions. Falls back to generic tags only when nothing specific hits,
# since those generic tags get noticeably less engagement.
_HASHTAG_KEYWORDS = [
    (r"css", ["#CSS"]),
    (r"html", ["#HTML"]),
    (r"javascript", ["#JavaScript"]),
    (r"typescript", ["#TypeScript"]),
    (r"react", ["#ReactJS"]),
    (r"c#", ["#CSharp"]),
    (r"\.net|dotnet", ["#DotNet"]),
    (r"\bsql\b", ["#SQL"]),
    (r"database", ["#DatabaseDesign"]),
    (r"\bapi\b", ["#APIDesign"]),
    (r"backend", ["#BackendDevelopment"]),
    (r"frontend", ["#FrontendDevelopment"]),
    (
        r"\bai\b|artificial intelligence|machine learning|\bllm\b|\bllms\b|"
        r"prompt|\brag\b|hallucinat|\bgenai\b",
        ["#ArtificialIntelligence", "#AI"],
    ),
    (r"security|cyber", ["#CyberSecurity"]),
    (r"cloud|serverless|multi-region", ["#CloudComputing"]),
    (r"\bgit\b|github|rebas|bisect|commit", ["#Git"]),
    (r"architecture|microservice|monolith", ["#SoftwareArchitecture"]),
    (r"productiv|deep work|context switch|to-do", ["#DeveloperProductivity"]),
    (r"debug", ["#Debugging"]),
    (r"accessib", ["#Accessibility"]),
    (r"test|\bci\b|pipeline", ["#SoftwareTesting"]),
    (r"performance|caching|cache\b", ["#WebPerformance"]),
    (r"docker|container|kubernetes|\bk8s\b|devops", ["#DevOps"]),
    (r"node\.?js", ["#NodeJS"]),
    (r"\bpython\b", ["#Python"]),
    (r"algorithm|big-o|recursion|complexity", ["#Algorithms"]),
    (r"data structure", ["#DataStructures"]),
    (r"websocket", ["#WebSockets"]),
    (r"progressive web app|\bpwa\b", ["#PWA"]),
    (r"technical debt|postmortem|estimat|design doc", ["#SoftwareEngineering"]),
    (r"code review|pair programming", ["#CodeReview"]),
    (r"editor|refactor", ["#DeveloperTools"]),
    (r"null reference|immutab|composition|pure function|stack and heap|naming", ["#ProgrammingConcepts"]),
    (r"trend|hype cycle|low-code", ["#TechTrends"]),
]
_GENERIC_HASHTAGS = ["#SoftwareEngineering", "#WebDevelopment"]


def generate_hashtags(content: dict) -> list[str]:
    text = f"{content['topic']} {content['headline']} {content['body']}".lower()
    matched: list[str] = []
    for pattern, tags in _HASHTAG_KEYWORDS:
        if re.search(pattern, text):
            matched.extend(tags)
    # Dedupe while preserving order (a post can match the same tag twice).
    matched = list(dict.fromkeys(matched))[:4]
    for generic in _GENERIC_HASHTAGS:
        if len(matched) >= 5:
            break
        if generic not in matched:
            matched.append(generic)
    return matched[:5]


def read_index(state_file: str) -> int:
    if not os.path.exists(state_file):
        return 0
    with open(state_file, "r") as f:
        content = f.read().strip()
        return int(content) if content else 0


def write_index(state_file: str, index: int) -> None:
    os.makedirs(os.path.dirname(state_file), exist_ok=True)
    with open(state_file, "w") as f:
        f.write(str(index))


def read_history(history_file: str) -> list[dict]:
    if not os.path.exists(history_file):
        return []
    with open(history_file, "r", encoding="utf-8") as f:
        return json.load(f)


def write_history(history_file: str, history: list[dict]) -> None:
    os.makedirs(os.path.dirname(history_file), exist_ok=True)
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


def upload_image(access_token: str, person_urn: str, image_path: str) -> str:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "X-Restli-Protocol-Version": "2.0.0",
        "Content-Type": "application/json",
    }

    register_payload = {
        "registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": person_urn,
            "serviceRelationships": [
                {
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent",
                }
            ],
        }
    }
    register_response = requests.post(
        REGISTER_UPLOAD_URL, json=register_payload, headers=headers, timeout=30
    )
    register_response.raise_for_status()
    register_data = register_response.json()["value"]

    upload_url = register_data["uploadMechanism"][
        "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"
    ]["uploadUrl"]
    asset_urn = register_data["asset"]

    with open(image_path, "rb") as f:
        upload_response = requests.put(
            upload_url,
            data=f,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=60,
        )
    upload_response.raise_for_status()

    return asset_urn


def get_post_content(history: list[dict]) -> dict:
    """Generates fresh content via Claude; falls back to the AI-only
    content_pool rotation if the API call fails, so a Claude outage never
    blocks the daily post."""
    used_topics = [{"topic": h["topic"], "headline": h["headline"]} for h in history[-50:]]
    try:
        return generate_content(used_topics)
    except Exception as exc:
        print(f"Content generation failed, falling back to content pool: {exc}", file=sys.stderr)
        post_index = read_index(POST_STATE_FILE) % len(AI_POSTS)
        insight = AI_POSTS[post_index]
        write_index(POST_STATE_FILE, post_index + 1)
        return {"topic": "ai", "headline": insight[:90], "body": insight}


def main() -> None:
    access_token = os.environ["LINKEDIN_ACCESS_TOKEN"]
    person_urn = os.environ["LINKEDIN_PERSON_URN"]
    want_image = os.environ.get("WITH_IMAGE", "true").lower() == "true"

    history = read_history(DESIGN_HISTORY_FILE)
    content = get_post_content(history)
    hashtags = generate_hashtags(content)
    caption = f"{content['headline']}\n\n{content['body']}\n\n{FOLLOW_CTA}\n\n{' '.join(hashtags)}"

    asset_urn = None
    concept = None
    if want_image:
        last_concept = history[-1]["visual_concept"] if history else None
        with tempfile.TemporaryDirectory() as tmp_dir:
            image_path = os.path.join(tmp_dir, "post.png")
            concept = generate_post_image(
                content["headline"], content["body"], image_path, avoid_concept=last_concept
            )
            asset_urn = upload_image(access_token, person_urn, image_path)

    share_content = {
        "shareCommentary": {"text": caption},
        "shareMediaCategory": "IMAGE" if asset_urn else "NONE",
    }
    if asset_urn:
        share_content["media"] = [{"status": "READY", "media": asset_urn}]

    payload = {
        "author": person_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": share_content},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }

    headers = {
        "Authorization": f"Bearer {access_token}",
        "X-Restli-Protocol-Version": "2.0.0",
        "Content-Type": "application/json",
    }

    response = requests.post(UGC_POSTS_URL, json=payload, headers=headers, timeout=30)

    if response.status_code not in (200, 201):
        print(f"LinkedIn post failed: {response.status_code} {response.text}", file=sys.stderr)
        sys.exit(1)

    print(f"Posted (topic={content['topic']!r}, concept={concept}): {content['headline']}")

    history.append(
        {"topic": content["topic"], "headline": content["headline"], "visual_concept": concept}
    )
    write_history(DESIGN_HISTORY_FILE, history)


if __name__ == "__main__":
    main()
