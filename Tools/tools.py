import json
from typing import Any
import services.github_service as GitHub
import services.Jira_services as Jira
import services.slack_service as Slack

import ai.reasoning as Reasoning

def _ok(data: Any) -> dict:
    """Wrap any data into MCP tool response format."""
    if isinstance(data, str):
        text = data
    elif isinstance(data, list):
        text = json.dumps([d.dict() if hasattr(d, "dict") else d for d in data], indent=2, default=str)
    elif hasattr(data, "dict"):
        text = json.dumps(data.dict(), indent=2, default=str)
    elif isinstance(data, dict):
        # Handle dict values that might be dataclass lists
        serialized = {}
        for k, v in data.items():
            if isinstance(v, list):
                serialized[k] = [i.dict() if hasattr(i, "dict") else i for i in v]
            else:
                serialized[k] = v
        text = json.dumps(serialized, indent=2, default=str)
    else:
        text = str(data)

    return {"content": [{"type": "text", "text": text}]}

# ═══════════════════════════════════════════════════════════════
# GITHUB TOOLS
# ═══════════════════════════════════════════════════════════════

def tool_github_list_prs(args: dict) -> dict:
    """List pull requests — raw data."""
    state = args.get("state", "open")
    limit = args.get("limit", 10)

    prs = GitHub.fetch_pull_requests(state=state, limit=limit)
    return _ok(prs)


def tool_github_get_pr_diff(args: dict) -> dict:
    """Get file diffs for a specific PR."""
    pr_number = int(args["pr_number"])

    detail = GitHub.fetch_pr_detail(pr_number)
    return _ok(detail)


def tool_github_get_pr_reviews(args: dict) -> dict:
    """Get all reviews for a PR."""
    pr_number = int(args["pr_number"])

    reviews = GitHub.fetch_pr_reviews(pr_number)
    return _ok(reviews)


def tool_github_list_issues(args: dict) -> dict:
    """List open GitHub issues."""
    labels = args.get("labels")
    limit  = args.get("limit", 10)

    issues = GitHub.fetch_issues(labels=labels, limit=limit)
    return _ok(issues)


# ✨ AI-powered
def tool_github_analyze_prs(args: dict) -> dict:
    """Fetch PRs then ask Gemini to analyze them."""
    limit = args.get("limit", 10)

    prs      = GitHub.fetch_pull_requests(state="open", limit=limit)  # service
    analysis = Reasoning.analyze_prs(prs)                              # reasoning
    return _ok(analysis)


# ✨ AI-powered
def tool_github_review_pr(args: dict) -> dict:
    """Fetch PR diff then ask Gemini to code review it."""
    pr_number = int(args["pr_number"])

    detail = GitHub.fetch_pr_detail(pr_number)  # service
    review = Reasoning.review_pr_code(detail)    # reasoning
    return _ok(review)


# ═══════════════════════════════════════════════════════════════
# JIRA TOOLS
# ═══════════════════════════════════════════════════════════════

def tool_jira_search(args: dict) -> dict:
    """Search Jira tickets — raw data."""
    query = args["query"]
    limit = args.get("limit", 10)

    tickets = Jira.search_tickets(query=query, limit=limit)
    return _ok(tickets)


def tool_jira_get_ticket(args: dict) -> dict:
    """Get full ticket details."""
    ticket_id = args["ticket_id"]

    ticket = Jira.get_ticket(ticket_id)
    return _ok(ticket)


def tool_jira_list_sprint(args: dict) -> dict:
    """List sprint tickets grouped by status."""
    sprint = args.get("sprint", "active")

    grouped = Jira.get_sprint_tickets(sprint=sprint)
    return _ok(grouped)


def tool_jira_create_ticket(args: dict) -> dict:
    """Create a new Jira ticket."""
    result = Jira.create_ticket(
        summary     = args["summary"],
        description = args.get("description"),
        issue_type  = args.get("issue_type", "Task"),
        priority    = args.get("priority", "Medium"),
        labels      = args.get("labels", []),
    )
    return _ok(result)


# ✨ AI-powered
def tool_jira_analyze_sprint(args: dict) -> dict:
    """Fetch sprint then ask Gemini for health analysis."""
    sprint = args.get("sprint", "active")

    grouped  = Jira.get_sprint_tickets(sprint=sprint)  # service
    analysis = Reasoning.analyze_sprint_health(grouped) # reasoning
    return _ok(analysis)

def tool_jira_get_transitions(args: dict) -> dict:
    """List available status moves for a ticket."""
    ticket_id   = args["ticket_id"]
    transitions = Jira.get_available_transitions(ticket_id)
    return _ok({"ticket_id": ticket_id, "available_transitions": transitions})


def tool_jira_transition_status(args: dict) -> dict:
    """Move a Jira ticket to a new status."""
    ticket_id     = args["ticket_id"]
    target_status = args["target_status"]
    result        = Jira.transition_ticket_status(ticket_id, target_status)
    return _ok(result)

# ═══════════════════════════════════════════════════════════════
# SLACK TOOLS
# ═══════════════════════════════════════════════════════════════

def tool_slack_post_message(args: dict) -> dict:
    """Post a message to Slack."""
    result = Slack.post_message(
        message   = args["message"],
        channel   = args.get("channel"),
        thread_ts = args.get("thread_ts"),
    )
    return _ok(result)


def tool_slack_get_history(args: dict) -> dict:
    """Fetch recent channel messages."""
    channel  = args["channel"]
    limit    = args.get("limit", 20)

    messages = Slack.get_messages(channel=channel, limit=limit)
    return _ok(messages)


def tool_slack_post_standup(args: dict) -> dict:
    """Post a formatted standup to Slack."""
    result = Slack.post_standup(
        done     = args["done"],
        doing    = args["doing"],
        blockers = args["blockers"],
        channel  = args.get("channel"),
        author   = args.get("author"),
    )
    return _ok(result)


# ✨ AI-powered
def tool_slack_summarize_channel(args: dict) -> dict:
    """Fetch messages then ask Gemini to summarize activity."""
    channel = args["channel"]
    limit   = args.get("limit", 30)

    messages = Slack.get_messages(channel=channel, limit=limit)   # service
    summary  = Reasoning.summarize_channel_activity(messages, channel)  # reasoning
    return _ok(summary)


# ═══════════════════════════════════════════════════════════════
# CROSS-SERVICE TOOLS (combine multiple services + Gemini)
# ═══════════════════════════════════════════════════════════════

def tool_generate_standup(args: dict) -> dict:
    
    channel = args.get("channel")
    author  = args.get("author")

    # Step 1: fetch live data from both services
    merged_prs    = GitHub.fetch_pull_requests(state="closed", limit=10)
    sprint_groups = Jira.get_sprint_tickets(sprint="active")

    in_progress = sprint_groups.get("In Progress", [])
    blocked     = sprint_groups.get("Blocked", [])

    # Step 2: Gemini writes the standup
    standup = Reasoning.generate_standup(merged_prs, in_progress, blocked, author)

    # Step 3: post to Slack
    post_result = Slack.post_standup(
        done     = standup["done"],
        doing    = standup["doing"],
        blockers = standup["blockers"],
        channel  = channel,
        author   = author,
    )

    return _ok({"standup": standup, "posted": post_result.dict()})


def tool_cross_reference_work(args: dict) -> dict:
   
    pr_number  = int(args["pr_number"])
    jira_query = args["jira_query"]

    # Fetch both in parallel using threading for speed
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as executor:
        pr_future      = executor.submit(GitHub.fetch_pr_detail, pr_number)
        tickets_future = executor.submit(Jira.search_tickets, jira_query, 5)

    pr_detail = pr_future.result()
    tickets   = tickets_future.result()

    analysis = Reasoning.cross_reference_work_items(pr_detail, tickets)
    return _ok(analysis)