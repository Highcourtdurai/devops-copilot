import os
import json
from dataclasses import asdict
from google import genai

# ── 1. Initialize Gemini once ─────────────────────────────────
_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def _ask(prompt: str) -> str:
    response = _client.models.generate_content(
        model="gemini-3.1-flash-lite-preview",
        contents=prompt
    )
    return response.text.strip()


# ── 3. Helper: dataclass list → JSON string ──────────────────
# Converts Python dataclasses to readable JSON for prompts.

def _to_json(data) -> str:
    if isinstance(data, list):
        return json.dumps([d.dict() for d in data], indent=2, default=str)
    elif isinstance(data, dict):
        # Handle dict of lists (e.g. sprint grouped by status)
        return json.dumps(
            {k: [i.dict() for i in v] for k, v in data.items()},
            indent=2, default=str
        )
    return json.dumps(data.dict(), indent=2, default=str)


# ── 4. Reasoning Functions ────────────────────────────────────

def analyze_prs(prs: list) -> str:
    if not prs:
        return "No open pull requests found."

    prompt = f"""
You are a senior engineering lead reviewing pull requests.

Here are the open PRs:
{_to_json(prs)}

Analyze them and provide:
1. Which PRs need immediate attention (stale, no reviewers, large diffs)
2. Which are ready to merge
3. Any patterns or concerns (review bottlenecks, too many open PRs)
4. Recommended priority order

Be concise and actionable. Use bullet points.
"""
    return _ask(prompt)


def review_pr_code(pr: object) -> str:
    prompt = f"""
You are a senior software engineer doing a code review.

Here is the pull request:
{_to_json(pr)}

Provide:
1. A brief summary of what this PR does
2. Potential bugs or edge cases to check
3. Code quality concerns (naming, complexity, test coverage)
4. Security considerations if any
5. Overall recommendation: Approve / Request Changes / Needs Discussion

Be specific and reference filenames where relevant.
"""
    return _ask(prompt)


def analyze_sprint_health(sprint_tickets: dict) -> str:
    
    total = sum(len(v) for v in sprint_tickets.values())

    prompt = f"""
You are an engineering manager reviewing sprint health.

Sprint tickets grouped by status:
{_to_json(sprint_tickets)}

Total tickets: {total}

Analyze and provide:
1. Sprint health score: Red / Yellow / Green with reasoning
2. Bottlenecks (e.g. too many "In Progress", nothing "Done")
3. At-risk items (unassigned, high priority still in To Do)
4. Specific recommendations for the team

Be direct and practical.
"""
    return _ask(prompt)


def cross_reference_work_items(pr: object, tickets: list) -> str:
    prompt = f"""
You are a technical project manager cross-referencing work items.

Pull Request:
{_to_json(pr)}

Related Jira Tickets:
{_to_json(tickets)}

Analyze:
1. Does the PR scope match the Jira ticket(s)?
2. Is the PR missing work described in the ticket?
3. Are there blockers in Jira that should pause this PR?
4. Any tickets that should be linked but aren't?
5. Recommended next action

Be specific. Reference ticket IDs and filenames.
"""
    return _ask(prompt)


def generate_standup(
    merged_prs:         list,
    in_progress_tickets: list,
    blocked_tickets:     list,
    author_name:        str = None,
) -> dict:
    prompt = f"""
You are writing a daily standup update.

Merged PRs (these go in "Done"):
{_to_json(merged_prs)}

In-Progress Jira Tickets (these go in "Doing"):
{_to_json(in_progress_tickets)}

Blocked Jira Tickets (these go in "Blockers"):
{_to_json(blocked_tickets)}

Generate a standup. Return ONLY valid JSON in this exact format:
{{
  "done": ["concise item 1", "concise item 2"],
  "doing": ["concise item 1", "concise item 2"],
  "blockers": ["blocker 1"]
}}

Rules:
- Each item max 10 words
- done: reference PR numbers e.g. "Merged PR #42: fix login timeout"
- doing: reference ticket IDs e.g. "ENG-99: implement OAuth flow"
- blockers: be specific about what is blocked
- If no blockers, return empty list []
- Return ONLY the JSON, no markdown, no explanation
"""

    raw = _ask(prompt)

    try:
        # Strip markdown code fences if Gemini adds them
        clean = raw.replace("```json", "").replace("```", "").strip()
        return json.loads(clean)

    except json.JSONDecodeError:
        # Fallback — build standup manually from raw data
        return {
            "done":     [f"Merged PR #{pr.number}: {pr.title}" for pr in merged_prs],
            "doing":    [f"{t.id}: {t.summary}" for t in in_progress_tickets],
            "blockers": [f"{t.id} blocked: {t.summary}" for t in blocked_tickets],
        }


def summarize_channel_activity(messages: list, channel_name: str) -> str:
    if not messages:
        return "No recent messages in channel."

    prompt = f"""
Summarize recent activity in the Slack channel "{channel_name}".

Messages:
{_to_json(messages)}

Provide:
1. Key topics discussed (2-3 bullet points)
2. Any decisions made or action items mentioned
3. Anything urgent or unresolved

Keep it to 5 lines max. Be factual.
"""
    return _ask(prompt)