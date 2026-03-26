
import asyncio
from dotenv import load_dotenv

load_dotenv()  # load .env before importing anything that reads env vars

import mcp.server.stdio
import mcp.types as types
from mcp.server import Server

from Tools.tools import (
    # GitHub
    tool_github_list_prs,
    tool_github_get_pr_diff,
    tool_github_get_pr_reviews,
    tool_github_list_issues,
    tool_github_analyze_prs,
    tool_github_review_pr,
    # Jira
    tool_jira_search,
    tool_jira_get_ticket,
    tool_jira_list_sprint,
    tool_jira_create_ticket,
    tool_jira_analyze_sprint,
    tool_jira_get_transitions,
    tool_jira_transition_status,
    # Slack
    tool_slack_post_message,
    tool_slack_get_history,
    tool_slack_post_standup,
    tool_slack_summarize_channel,
    # Cross-service
    tool_generate_standup,
    tool_cross_reference_work,
)

# ── MCP Server instance ───────────────────────────────────────
server = Server("ai-devops-copilot")


# ── Tool Definitions ──────────────────────────────────────────
# These are what Claude sees — name, description, input schema.
# Claude reads descriptions to decide which tool to call.

ALL_TOOLS = [

    # ── GitHub (raw data) ──
    types.Tool(
        name        = "github_list_prs",
        description = "List pull requests. Returns raw data with author, state, reviewers.",
        inputSchema = {"type": "object", "properties": {
            "state": {"type": "string", "enum": ["open", "closed", "all"], "default": "open"},
            "limit": {"type": "number", "default": 10},
        }},
    ),
    types.Tool(
        name        = "github_get_pr_diff",
        description = "Get file diffs and changes for a specific PR number.",
        inputSchema = {"type": "object", "required": ["pr_number"], "properties": {
            "pr_number": {"type": "number"},
        }},
    ),
    types.Tool(
        name        = "github_get_pr_reviews",
        description = "Get all reviews (approvals, changes requested) for a PR.",
        inputSchema = {"type": "object", "required": ["pr_number"], "properties": {
            "pr_number": {"type": "number"},
        }},
    ),
    types.Tool(
        name        = "github_list_issues",
        description = "List open GitHub issues. Filter by labels optionally.",
        inputSchema = {"type": "object", "properties": {
            "labels": {"type": "string", "description": "Comma-separated labels e.g. 'bug,urgent'"},
            "limit":  {"type": "number", "default": 10},
        }},
    ),

    # ── GitHub (AI-powered) ──
    types.Tool(
        name        = "github_analyze_prs",
        description = "🤖 AI analysis of open PRs — stale PRs, bottlenecks, priority order. Powered by Gemini.",
        inputSchema = {"type": "object", "properties": {
            "limit": {"type": "number", "default": 10},
        }},
    ),
    types.Tool(
        name        = "github_review_pr",
        description = "🤖 AI code review — bugs, quality issues, security concerns. Powered by Gemini.",
        inputSchema = {"type": "object", "required": ["pr_number"], "properties": {
            "pr_number": {"type": "number"},
        }},
    ),

    # ── Jira (raw data) ──
    types.Tool(
        name        = "jira_search",
        description = "Search Jira tickets by keyword or JQL query.",
        inputSchema = {"type": "object", "required": ["query"], "properties": {
            "query": {"type": "string"},
            "limit": {"type": "number", "default": 10},
        }},
    ),
    types.Tool(
        name        = "jira_get_ticket",
        description = "Get full details of a Jira ticket including comments and subtasks.",
        inputSchema = {"type": "object", "required": ["ticket_id"], "properties": {
            "ticket_id": {"type": "string", "description": "e.g. ENG-123"},
        }},
    ),
    types.Tool(
        name        = "jira_list_sprint",
        description = "List sprint tickets grouped by status column.",
        inputSchema = {"type": "object", "properties": {
            "sprint": {"type": "string", "enum": ["active", "upcoming"], "default": "active"},
        }},
    ),
    types.Tool(
        name        = "jira_create_ticket",
        description = "Create a new Jira ticket.",
        inputSchema = {"type": "object", "required": ["summary"], "properties": {
            "summary":     {"type": "string"},
            "description": {"type": "string"},
            "issue_type":  {"type": "string", "enum": ["Bug", "Story", "Task", "Subtask"], "default": "Task"},
            "priority":    {"type": "string", "enum": ["Highest", "High", "Medium", "Low", "Lowest"], "default": "Medium"},
            "labels":      {"type": "array", "items": {"type": "string"}},
        }},
    ),

    # ── Jira (AI-powered) ──
    types.Tool(
        name        = "jira_analyze_sprint",
        description = "🤖 AI sprint health — Red/Yellow/Green score, bottlenecks, at-risk items. Powered by Gemini.",
        inputSchema = {"type": "object", "properties": {
            "sprint": {"type": "string", "enum": ["active", "upcoming"], "default": "active"},
        }},
    ),
    types.Tool(
        name        = "jira_get_transitions",
        description = "See what status moves are available for a ticket right now. Call this before transitioning.",
        inputSchema = {"type": "object", "required": ["ticket_id"], "properties": {
            "ticket_id": {"type": "string", "description": "e.g. ENG-3"},
        }},
    ),
    types.Tool(
        name        = "jira_transition_status",
        description = "Move a Jira ticket to a new status (e.g. To Do → In Progress → Done). Uses workflow transitions.",
        inputSchema = {"type": "object", "required": ["ticket_id", "target_status"], "properties": {
            "ticket_id":     {"type": "string", "description": "e.g. ENG-3"},
            "target_status": {"type": "string", "description": "e.g. In Progress, Done, To Do, In Review"},
        }},
    ),

    # ── Slack (raw data) ──
    types.Tool(
        name        = "slack_post_message",
        description = "Post a message to a Slack channel. Supports markdown.",
        inputSchema = {"type": "object", "required": ["message"], "properties": {
            "message":   {"type": "string"},
            "channel":   {"type": "string"},
            "thread_ts": {"type": "string"},
        }},
    ),
    types.Tool(
        name        = "slack_get_history",
        description = "Fetch recent messages from a Slack channel.",
        inputSchema = {"type": "object", "required": ["channel"], "properties": {
            "channel": {"type": "string"},
            "limit":   {"type": "number", "default": 20},
        }},
    ),
    types.Tool(
        name        = "slack_post_standup",
        description = "Post a formatted standup (done/doing/blockers) to Slack.",
        inputSchema = {"type": "object", "required": ["done", "doing", "blockers"], "properties": {
            "done":     {"type": "array", "items": {"type": "string"}},
            "doing":    {"type": "array", "items": {"type": "string"}},
            "blockers": {"type": "array", "items": {"type": "string"}},
            "channel":  {"type": "string"},
            "author":   {"type": "string"},
        }},
    ),

    # ── Slack (AI-powered) ──
    types.Tool(
        name        = "slack_summarize_channel",
        description = "🤖 AI summary of Slack activity — key topics, decisions, open questions. Powered by Gemini.",
        inputSchema = {"type": "object", "required": ["channel"], "properties": {
            "channel": {"type": "string"},
            "limit":   {"type": "number", "default": 30},
        }},
    ),

    # ── Cross-service (AI-powered) ──
    types.Tool(
        name        = "generate_standup",
        description = "🤖 Auto-standup: GitHub PRs + Jira tickets → Gemini writes it → posts to Slack. One command.",
        inputSchema = {"type": "object", "properties": {
            "channel": {"type": "string"},
            "author":  {"type": "string"},
        }},
    ),
    types.Tool(
        name        = "cross_reference_work",
        description = "🤖 Cross-reference GitHub PR ↔ Jira tickets. Checks scope alignment, finds gaps. Powered by Gemini.",
        inputSchema = {"type": "object", "required": ["pr_number", "jira_query"], "properties": {
            "pr_number":  {"type": "number"},
            "jira_query": {"type": "string"},
        }},
    ),
]


# ── Route: tool name → handler ────────────────────────────────
# Simple dict lookup — much cleaner than a giant if/elif chain.

TOOL_HANDLERS = {
    "github_list_prs":         tool_github_list_prs,
    "github_get_pr_diff":      tool_github_get_pr_diff,
    "github_get_pr_reviews":   tool_github_get_pr_reviews,
    "github_list_issues":      tool_github_list_issues,
    "github_analyze_prs":      tool_github_analyze_prs,
    "github_review_pr":        tool_github_review_pr,

    "jira_search":             tool_jira_search,
    "jira_get_ticket":         tool_jira_get_ticket,
    "jira_list_sprint":        tool_jira_list_sprint,
    "jira_create_ticket":      tool_jira_create_ticket,
    "jira_analyze_sprint":     tool_jira_analyze_sprint,
    "jira_get_transitions":    tool_jira_get_transitions,
    "jira_transition_status":  tool_jira_transition_status,

    "slack_post_message":      tool_slack_post_message,
    "slack_get_history":       tool_slack_get_history,
    "slack_post_standup":      tool_slack_post_standup,
    "slack_summarize_channel": tool_slack_summarize_channel,

    "generate_standup":        tool_generate_standup,
    "cross_reference_work":    tool_cross_reference_work,
}


# ── MCP Request Handlers ──────────────────────────────────────

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    """Claude asks: 'what tools do you have?' → return the menu."""
    return ALL_TOOLS


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Claude calls a tool → route to the right handler."""

    handler = TOOL_HANDLERS.get(name)
    if not handler:
        raise ValueError(f"Unknown tool: {name}")

    try:
        # Handlers are sync — run in thread pool to not block async loop
        import asyncio
        result = await asyncio.get_event_loop().run_in_executor(
            None, handler, arguments
        )
        return result["content"]

    except Exception as e:
        raise RuntimeError(f'Tool "{name}" failed: {e}') from e


# ── Start Server ──────────────────────────────────────────────

async def main():
    async with mcp.server.stdio.stdio_server() as (read, write):
        import sys
        print("AI DevOps Co-pilot (Python) running", file=sys.stderr, flush=True)
        await server.run(read, write, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())