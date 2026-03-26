
import os
import re
from dataclasses import dataclass
from typing import Optional
from jira import JIRA  # jira-python library

# ── 1. Create ONE shared Jira client ─────────────────────────
_client = None

def _get_client():
    global _client
    if _client is None:
        _client = JIRA(
            server=os.getenv("JIRA_BASE_URL"),
            basic_auth=(
                os.getenv("JIRA_EMAIL"),
                os.getenv("JIRA_API_TOKEN"),
            )
        )
    return _client
PROJECT = os.getenv("JIRA_PROJECT_KEY", "DEV")


# ── 2. Clean Data Classes ────────────────────────────────────

@dataclass
class JiraTicket:
    id:         str          # e.g. "ENG-123"
    summary:    str
    status:     str
    assignee:   str
    priority:   str
    labels:     list[str]
    updated_at: str
    url:        str

    def dict(self):
        return self.__dict__


@dataclass
class Comment:
    author:     str
    body:       str
    created_at: str

    def dict(self):
        return self.__dict__


@dataclass
class JiraTicketDetail:
    id:              str
    summary:         str
    status:          str
    assignee:        str
    priority:        str
    labels:          list[str]
    updated_at:      str
    url:             str
    description:     str
    parent_id:       Optional[str]
    subtasks:        list[dict]
    recent_comments: list[Comment]

    def dict(self):
        return {
            **self.__dict__,
            "recent_comments": [c.dict() for c in self.recent_comments]
        }


@dataclass
class CreateTicketResult:
    ticket_id: str
    url:       str

    def dict(self):
        return self.__dict__


@dataclass
class TransitionResult:
    ticket_id:  str
    old_status: str
    new_status: str
    success:    bool
    message:    str

    def dict(self):
        return self.__dict__


# ── 3. Service Functions ─────────────────────────────────────

def search_tickets(query: str, limit: int = 10) -> list[JiraTicket]:
    
    is_jql = bool(re.search(r'\b(AND|OR|ORDER BY|=|!=)\b', query, re.I))
    jql    = query if is_jql else f'project = {PROJECT} AND text ~ "{query}" ORDER BY updated DESC'

    issues = _get_client().search_issues(jql, maxResults=limit)

    return [
        JiraTicket(
            id         = i.key,
            summary    = i.fields.summary,
            status     = i.fields.status.name,
            assignee   = i.fields.assignee.displayName if i.fields.assignee else "Unassigned",
            priority   = i.fields.priority.name if i.fields.priority else "None",
            labels     = list(i.fields.labels),
            updated_at = str(i.fields.updated),
            url        = f"{os.getenv('JIRA_BASE_URL')}/browse/{i.key}",
        )
        for i in issues
    ]


def get_ticket(ticket_id: str) -> JiraTicketDetail:
    """Get full details of one ticket including description, subtasks, and last 5 comments."""
    i            = _get_client().issue(ticket_id)
    all_comments = _get_client().comments(i)
    recent       = all_comments[-5:] if len(all_comments) > 5 else all_comments

    comments = [
        Comment(
            author     = c.author.displayName,
            body       = c.body[:300] if c.body else "",
            created_at = str(c.created),
        )
        for c in recent
    ]

    subtasks    = [{"id": s.key, "summary": s.fields.summary} for s in (i.fields.subtasks or [])]
    description = (i.fields.description or "")[:800]

    return JiraTicketDetail(
        id              = i.key,
        summary         = i.fields.summary,
        status          = i.fields.status.name,
        assignee        = i.fields.assignee.displayName if i.fields.assignee else "Unassigned",
        priority        = i.fields.priority.name if i.fields.priority else "None",
        labels          = list(i.fields.labels),
        updated_at      = str(i.fields.updated),
        url             = f"{os.getenv('JIRA_BASE_URL')}/browse/{i.key}",
        description     = description,
        parent_id       = getattr(i.fields, "parent", None) and i.fields.parent.key,
        subtasks        = subtasks,
        recent_comments = comments,
    )


def get_sprint_tickets(sprint: str = "active") -> dict[str, list[JiraTicket]]:
  
    sprint_filter = "openSprints()" if sprint == "active" else "futureSprints()"
    jql           = f"project = {PROJECT} AND sprint in {sprint_filter} ORDER BY priority DESC"
    issues        = _get_client().search_issues(jql, maxResults=50)

    grouped: dict[str, list[JiraTicket]] = {}
    for i in issues:
        status = i.fields.status.name
        if status not in grouped:
            grouped[status] = []
        grouped[status].append(JiraTicket(
            id         = i.key,
            summary    = i.fields.summary,
            status     = status,
            assignee   = i.fields.assignee.displayName if i.fields.assignee else "Unassigned",
            priority   = i.fields.priority.name if i.fields.priority else "None",
            labels     = list(i.fields.labels),
            updated_at = str(i.fields.updated),
            url        = f"{os.getenv('JIRA_BASE_URL')}/browse/{i.key}",
        ))

    return grouped


def create_ticket(
    summary:     str,
    description: Optional[str] = None,
    issue_type:  str = "Task",
    priority:    Optional[str] = None,   # Optional — only set if field exists on your screen
    labels:      Optional[list[str]] = None,
) -> CreateTicketResult:
    """Create a new Jira ticket. Priority is optional."""
    fields = {
        "project":   {"key": PROJECT},
        "summary":   summary,
        "issuetype": {"name": issue_type},
        "labels":    labels or [],
    }

    if priority:
        fields["priority"] = {"name": priority}

    if description:
        fields["description"] = description

    issue = _get_client().create_issue(fields=fields)

    return CreateTicketResult(
        ticket_id = issue.key,
        url       = f"{os.getenv('JIRA_BASE_URL')}/browse/{issue.key}",
    )



def get_available_transitions(ticket_id: str) -> list[dict]:
  
    issue       = _get_client().issue(ticket_id)
    transitions = _get_client().transitions(issue)

    return [
        {
            "id":        t["id"],
            "name":      t["name"],
            "to_status": t["to"]["name"],
        }
        for t in transitions
    ]


def transition_ticket_status(ticket_id: str, target_status: str) -> TransitionResult:
  
    # Step 1: get current status
    issue      = _get_client().issue(ticket_id)
    old_status = issue.fields.status.name

    # Step 2: get available transitions
    transitions = _get_client().transitions(issue)

    # Step 3a: try exact match first (case-insensitive)
    match = next(
        (t for t in transitions if t["name"].lower() == target_status.lower()),
        None
    )

    # Step 3b: fall back to partial match
    # e.g. user types "progress" → matches "In Progress"
    if not match:
        match = next(
            (t for t in transitions if target_status.lower() in t["name"].lower()),
            None
        )

    # No match found — return helpful error with available options
    if not match:
        available = [t["name"] for t in transitions]
        return TransitionResult(
            ticket_id  = ticket_id,
            old_status = old_status,
            new_status = old_status,    # unchanged
            success    = False,
            message    = (
                f'❌ Cannot move to "{target_status}". '
                f'Current status: "{old_status}". '
                f'Available moves: {available}'
            ),
        )

    # Step 4: execute the transition
    _get_client().transition_issue(issue, match["id"])

    # Confirm by re-fetching the ticket
    updated    = _get_client().issue(ticket_id)
    new_status = updated.fields.status.name

    return TransitionResult(
        ticket_id  = ticket_id,
        old_status = old_status,
        new_status = new_status,
        success    = True,
        message    = f'✅ {ticket_id} moved: "{old_status}" → "{new_status}"',
    )