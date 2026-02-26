import json
import re
from anthropic import Anthropic


def analyze_jargon(transcript: str, context: str) -> list[dict]:
    """
    Call Claude to identify technical terms and generate college-level definitions.

    Returns a list of dicts:
        [{"term": str, "definition": str, "first_occurrence": str}, ...]
    """
    client = Anthropic()

    context_block = (
        f"DOMAIN CONTEXT (provided by user):\n{context.strip()}\n\n"
        if context.strip()
        else ""
    )

    prompt = f"""You are a technical education assistant. Below is a transcript or notes from a meeting.

{context_block}TRANSCRIPT / NOTES:
{transcript}

Your task:
1. Identify technical terms, acronyms, or jargon that a college student with no specialist background would likely not understand.
2. For each term, write a clear 1–2 sentence definition at a college reading level.
3. For each term, copy the exact sentence from the transcript where it first appears.

Return ONLY a JSON array in this format:
[
  {{
    "term": "Kubernetes",
    "definition": "An open-source system that automatically manages the deployment and scaling of software containers across a cluster of computers.",
    "first_occurrence": "We migrated our entire stack to Kubernetes last quarter to reduce ops overhead."
  }}
]

Return only valid JSON. No markdown fences, no explanation, no preamble."""

    message = Anthropic().messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    response_text = message.content[0].text.strip()

    # Strip markdown code fences if Claude includes them despite instructions
    if response_text.startswith("```"):
        response_text = re.sub(r"^```(?:json)?\n?", "", response_text)
        response_text = re.sub(r"\n?```$", "", response_text).strip()

    return json.loads(response_text)
