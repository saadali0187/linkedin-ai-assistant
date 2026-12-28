"""Generates a fresh LinkedIn post (topic, headline, body) via the Claude API
for every run, instead of rotating through a fixed pre-written list -- so the
topic is never the same twice. Steered away from everything in
state/design_history.json so topics and headlines don't repeat.

Required environment variable:
    ANTHROPIC_API_KEY
"""

import json
import random

from anthropic import Anthropic

MODEL = "claude-opus-5"

# AI/LLM posts have been measurably outperforming everything else on
# impressions, so they're deliberately over-weighted here instead of getting
# an equal share alongside the other dozen-plus topic areas.
AI_BIAS = 0.4

OTHER_TOPIC_AREAS = [
    "HTML/CSS/JavaScript",
    "React/TypeScript",
    "C#/.NET",
    "SQL/database engineering",
    "backend/API development",
    "frontend engineering",
    "software architecture",
    "cybersecurity",
    "cloud computing",
    "git/developer tools",
    "programming concepts",
    "software engineering practice",
    "modern web technologies",
    "developer productivity",
    "technology trends",
]

SYSTEM_PROMPT = """You are a senior software engineer writing one LinkedIn \
post under the account "Saad Ali". Voice: a crisp, confident opinion or \
insight from someone with real production experience -- no filler, no \
"look how experienced I am" framing, no hashtags, no emoji.

Pick ONE fresh, specific topic from areas like: HTML/CSS/JavaScript, React/ \
TypeScript, C#/.NET, SQL/database engineering, backend/API development, \
frontend engineering, software architecture, AI, cybersecurity, cloud \
computing, git/developer tools, programming concepts, software engineering \
practice, modern web technologies, developer productivity, technology \
trends.

You will be given a list of topics and headlines already posted. Do not \
repeat any of them, or anything close in substance -- pick a genuinely \
different angle or sub-topic.

You will also be told which topic area to prefer for this run. Follow that \
preference unless every reasonable angle in it is already used up in the \
history, in which case fall back to the next best area from the list above.

Respond with a JSON object with exactly these keys:
  topic: a short label for the topic (3-6 words)
  headline: one punchy sentence for an image card, under 90 characters
  body: 2-4 sentences giving the full insight, written for a LinkedIn \
caption, no hashtags, no emoji
"""


def generate_content(used_topics: list[dict]) -> dict:
    client = Anthropic()

    preferred_area = "AI" if random.random() < AI_BIAS else random.choice(OTHER_TOPIC_AREAS)

    user_message = (
        "Topics and headlines already posted -- do not repeat any of these, "
        "or anything close in substance:\n"
        + json.dumps(used_topics, indent=2)
        + f"\n\nPreferred topic area for this run: {preferred_area}."
        + "\n\nGenerate one new, unused post."
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        output_config={
            "effort": "low",
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "topic": {"type": "string"},
                        "headline": {"type": "string"},
                        "body": {"type": "string"},
                    },
                    "required": ["topic", "headline", "body"],
                    "additionalProperties": False,
                },
            },
        },
        messages=[{"role": "user", "content": user_message}],
    )

    if response.stop_reason == "refusal":
        raise RuntimeError("Content generation request was refused by safety classifiers")

    text = next(block.text for block in response.content if block.type == "text")
    return json.loads(text)
