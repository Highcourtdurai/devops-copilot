# 🛠️ AI DevOps Co-pilot — MCP Server | GitHub + Jira + Slack + Gemini

> **A production-grade MCP (Model Context Protocol) server** that connects Claude AI to three enterprise platforms — GitHub, Jira, and Slack — with a Gemini AI reasoning layer. Exposes 17 custom tools that Claude can call in plain English, enabling engineering teams to manage their entire DevOps workflow from a single conversational interface.

---

## 📌 Project Overview

DevOps engineers constantly switch between tools — opening GitHub to review PRs, Jira to update tickets, Slack to send standup updates, and back again. Each context switch adds friction and overhead. This project eliminates that entirely.

The **AI DevOps Co-pilot** is a custom MCP server that plugs directly into Claude Desktop. Once connected, Claude gains 17 tools to interact with GitHub, Jira, and Slack in real time — analysed and enriched by Gemini AI reasoning. A user can type *"Analyse my active sprint and post a standup to #engineering"* and Claude will fetch sprint data from Jira, ask Gemini to score its health, and post the result to Slack — in a single conversation turn.

---

## 🎯 Problem Statement

> *Give Claude AI direct access to GitHub, Jira, and Slack — so engineering teams can manage their entire DevOps workflow through natural language without switching tools.*

**Time saved per team (10 engineers):**
- Standup preparation: **70+ hours/year** eliminated
- PR review triage: hours of manual scanning replaced with instant prioritised lists
- Incident management: ticket creation, Slack alerts, and root cause cross-referencing in seconds
- Sprint health monitoring: Red/Yellow/Green scoring replaces manual burn-down checking

---

## 🏗️ System Architecture

```
User (Claude Desktop)
"Analyse my active sprint and flag any blockers"
            │
            ▼ MCP Protocol (JSON-RPC over stdio)
┌──────────────────────────────────────────────┐
│              server.py                       │
│              MCP Entry Point & Tool Router   │
│  Receives tool call → routes to tools.py     │
└────────────────────┬─────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────┐
│              tools/tools.py                  │
│              17 Tool Handler Functions       │
│  GitHub (6) | Jira (7) | Slack (3) | AI (2) │
└──────┬───────────────┬───────────────┬───────┘
       │               │               │
       ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ services/    │ │ services/    │ │ services/    │
│ github_      │ │ jira_        │ │ slack_       │
│ service.py   │ │ service.py   │ │ service.py   │
│              │ │              │ │              │
│ GitHub API   │ │ Jira Cloud   │ │ Slack API    │
│ PRs, diffs,  │ │ tickets,     │ │ post, search,│
│ reviews,     │ │ sprints,     │ │ channel      │
│ issues       │ │ transitions  │ │ history      │
└──────────────┘ └──────┬───────┘ └──────────────┘
                        │
                        ▼
              ┌──────────────────────┐
              │ reasoning/           │
              │ gemini_reasoning.py  │
              │                      │
              │ Gemini 2.0 Flash     │
              │ Sprint health scoring│
              │ PR risk analysis     │
              │ Standup generation   │
              │ Code review          │
              └──────────────────────┘
```

**Complete data flow example — "Analyse my active sprint":**
1. Claude receives the natural language request
2. Claude identifies the right tool (`jira_analyze_sprint`) and calls it via MCP
3. `server.py` receives the JSON-RPC call and routes to `tools.py`
4. `tools.py` calls `jira_service.py` to fetch raw sprint data from Jira Cloud API
5. `tools.py` passes structured data to `gemini_reasoning.py`
6. Gemini returns Red/Yellow/Green health scoring with specific recommendations
7. `tools.py` formats the result and returns it to Claude via MCP
8. Claude presents the analysis to the user in natural language

---

## 🗂️ Project Structure

```
devops-copilot/
│
├── server.py                    # MCP entry point — tool registry and JSON-RPC router
├── run.bat                      # Windows startup script (UTF-8 encoding fix)
├── .env                         # Environment variables (not committed)
├── requirements.txt             # Python dependencies
│
├── tools/
│   └── tools.py                 # 17 MCP tool handler functions
│
├── services/
│   ├── github_service.py        # GitHub API — PRs, diffs, reviews, issues
│   ├── jira_service.py          # Jira Cloud API — tickets, sprints, transitions
│   └── slack_service.py         # Slack API — post messages, search history
│
├── reasoning/
│   └── gemini_reasoning.py      # Gemini 2.0 Flash — AI analysis and generation
│
├── ai_devops_copilot_demo.html  # Browser demo UI
└── AI_DevOps_Copilot_Portfolio.docx  # Full technical documentation
```

---

## 🔧 Complete Tool Reference — 17 MCP Tools

### GitHub Tools (6)

| Tool | What it does |
|---|---|
| `github_list_prs` | Lists open pull requests with status and reviewer info |
| `github_get_pr_diff` | Fetches the full diff of a specific PR |
| `github_review_pr` | Sends PR diff to Gemini for AI code review — security, performance, error handling |
| `github_merge_pr` | Merges a PR after validation checks |
| `github_list_issues` | Lists open issues with labels and priority |
| `github_create_issue` | Creates a new GitHub issue with title, body, and labels |

### Jira Tools (7)

| Tool | What it does |
|---|---|
| `jira_get_ticket` | Fetches full ticket details — status, assignee, description, comments |
| `jira_create_ticket` | Creates a new Jira ticket with type, priority, and assignment |
| `jira_transition_status` | Moves a ticket to a new status via workflow transitions (fuzzy matching) |
| `jira_add_comment` | Adds a comment to a Jira ticket |
| `jira_search` | Searches tickets by keyword or raw JQL — auto-detects input type |
| `jira_list_sprint` | Lists all tickets in the current active sprint |
| `jira_analyze_sprint` | Sends sprint data to Gemini for Red/Yellow/Green health scoring |

### Slack Tools (3)

| Tool | What it does |
|---|---|
| `slack_post_message` | Posts a message to any channel by name |
| `slack_get_channel_history` | Retrieves recent messages from a channel |
| `slack_find_channel` | Looks up a channel ID by name |

### Cross-Service AI Tools (2)

| Tool | What it does |
|---|---|
| `generate_standup` | Fetches open PRs + active sprint → sends to Gemini → posts standup to Slack |
| `incident_response` | Creates Jira ticket + posts Slack alert + cross-references recent PRs for root cause |

---

## 🔬 Technical Deep Dive

### 1. Lazy Loading Pattern — Preventing Startup Crashes

All service clients use lazy initialisation to prevent crashes when Claude Desktop starts. API clients are only created when a tool is first called, not at import time.

**Why this matters:** When Python imports a module, top-level code executes immediately. If API credentials are read at import time but environment variables haven't loaded yet, the client is created with `None` credentials and fails silently.

```python
# ❌ BROKEN — executes at import time before env vars load
_client = Github(os.getenv('GITHUB_TOKEN'))   # token = None!
_repo   = _client.get_repo('owner/repo')      # fails silently

# ✅ FIXED — executes only when tool is first called
_repo = None
def _get_repo():
    global _repo
    if _repo is None:
        client = Github(os.getenv('GITHUB_TOKEN'))
        _repo  = client.get_repo(f"{os.getenv('GITHUB_OWNER')}/{os.getenv('GITHUB_REPO')}")
    return _repo
```

### 2. Jira Workflow Transitions — Status Changes Done Right

Jira does not allow directly setting a ticket status. Every status change must follow the workflow transition system — each transition is a named path between states (e.g. `Start Progress` moves `To Do → In Progress`).

The `jira_transition_status` tool implements **fuzzy matching** on transition names — so `"in progress"` correctly matches `"In Progress"`, `"IN PROGRESS"`, or any capitalisation variant:

```python
def transition_ticket_status(ticket_id: str, target_status: str):
    transitions = _get_client().transitions(ticket_id)
    target = target_status.lower().strip()
    match = next((t for t in transitions
                  if target in t['name'].lower()
                  or t['to']['name'].lower() == target), None)
    if not match:
        raise ValueError(f'No transition to "{target_status}" available')
    _get_client().transition_issue(ticket_id, match['id'])
```

### 3. Windows Unicode Fix — Solving the Emoji Crash

Claude Desktop on Windows communicates with MCP servers via stdout using JSON. Windows defaults to CP1252 encoding, which cannot encode emoji. Any `print()` containing an emoji crashes the entire server.

**Symptom:** `UnicodeEncodeError: 'charmap' codec can't encode character '\U0001f680'`

**Fix 1 — Force UTF-8 in `run.bat`:**
```bat
chcp 65001 >nul    :: Switch Windows console to UTF-8 before launching Python
```

**Fix 2 — Redirect all debug output away from stdout:**
```python
print('Server started', file=sys.stderr, flush=True)  # stderr is safe
# NEVER print to stdout — MCP uses stdout exclusively for JSON-RPC messages
```

### 4. JQL Auto-Detection — Smart Query Routing

The `jira_search` tool accepts both plain English keywords and raw JQL queries. It auto-detects the input type using regex:

```python
def search_tickets(query: str, limit: int = 10):
    is_jql = bool(re.search(r'(AND|OR|ORDER BY|\s=\s|!=)', query, re.I))
    if is_jql:
        jql = query  # Use raw JQL as-is
    else:
        jql = f'project = {PROJECT_KEY} AND text ~ "{query}" ORDER BY updated DESC'
```

This means users can type *"authentication bug"* or `project = PROJ AND status = "In Progress" ORDER BY created DESC` — both work correctly.

### 5. Gemini 2.0 Flash — Reasoning Layer

The reasoning layer uses Google's `google-genai` SDK (v1.0+) with `gemini-2.0-flash` for fast, high-quality analysis:

```python
from google import genai

def _ask(prompt: str) -> str:
    response = _get_client().models.generate_content(
        model='gemini-2.0-flash',
        contents=prompt
    )
    return response.text.strip()
```

Gemini is used for four reasoning tasks: sprint health scoring (Red/Yellow/Green), PR risk analysis, standup generation, and automated code review.

---

## 💬 Real Usage Examples

```
User:  "Generate today's standup and post it to #engineering"
Claude: [calls generate_standup]
        → Fetches open PRs from GitHub
        → Fetches active sprint from Jira
        → Sends both to Gemini for standup generation
        → Posts formatted standup to #engineering on Slack
        ✅ Posted to #engineering

User:  "Which pull requests need urgent attention?"
Claude: [calls github_list_prs + github_review_pr]
        → 3 PRs identified as urgent:
        • PR #47 — open 5 days, 2 unresolved review comments
        • PR #52 — approved but not merged, base branch has diverged
        • PR #55 — security issue flagged by Gemini code review

User:  "Analyse my active sprint"
Claude: [calls jira_analyze_sprint]
        🔴 Sprint Health: RED
        • 4 of 12 tickets still In Progress with 2 days remaining
        • PROJ-234 and PROJ-241 appear blocked — no updates in 3 days
        • Scope creep detected: 2 tickets added after sprint start
        Recommendation: Hold an immediate sync on PROJ-234 and PROJ-241

User:  "Move PROJ-289 to In Review and comment that PR is ready"
Claude: [calls jira_transition_status + jira_add_comment]
        ✅ PROJ-289 moved to In Review
        ✅ Comment added
```

---

## 🛠️ Tech Stack

| Category | Tools |
|---|---|
| Language | Python 3.11 (Anaconda `mcp_env`) |
| AI Protocol | MCP — Model Context Protocol (`mcp` Python SDK) |
| AI Client | Claude Desktop (tool caller) |
| Reasoning LLM | Google Gemini 2.0 Flash (`google-genai`) |
| GitHub Integration | PyGithub |
| Jira Integration | `jira` Python SDK |
| Slack Integration | `slack-sdk` |
| Config | `python-dotenv` |
| Testing | MCP Inspector (`npx @modelcontextprotocol/inspector`) |
| Platform | Windows (Claude Desktop) |

---

## 🚀 Setup & Run

### 1. Environment Variables (`.env`)

```env
GITHUB_TOKEN=ghp_your_token
GITHUB_OWNER=your_username
GITHUB_REPO=your_repo_name
JIRA_BASE_URL=https://yourname.atlassian.net
JIRA_EMAIL=your@email.com
JIRA_API_TOKEN=your_jira_token
JIRA_PROJECT_KEY=PROJ
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_CHANNEL_ID=C1234567890
GEMINI_API_KEY=your_gemini_key
```

### 2. Install Dependencies

```bash
conda activate mcp_env
pip install python-dotenv mcp PyGithub jira slack-sdk google-genai
```

### 3. Configure Claude Desktop

Add to `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "ai-devops-copilot": {
      "command": "cmd",
      "args": ["/c", "C:\\path\\to\\run.bat"]
    }
  }
}
```

### 4. Start the Server

```bat
run.bat
```

Or test without Claude Pro using **MCP Inspector**:

```bash
# Terminal 1
python server.py

# Terminal 2
npx @modelcontextprotocol/inspector
# Browser: Transport = STDIO, Command = cmd, Args = /c run.bat → Connect
```

---

## 💡 Key Learnings & Takeaways

- **MCP is the right protocol for connecting Claude to real tools** — rather than building a separate chatbot or API layer, MCP lets Claude natively discover and call tools. The LLM itself decides when and how to use each tool based on user intent.
- **Lazy loading is non-negotiable in MCP servers** — the order in which Claude Desktop initialises processes and loads environment variables makes top-level API client instantiation unreliable. The lazy init pattern is the production-correct solution.
- **Jira's transition system reflects real enterprise complexity** — most tutorials use simple REST PATCH calls to update status. Real Jira instances enforce workflow transitions with approval gates. Implementing fuzzy-matched transition resolution is what makes the tool actually work in enterprise environments.
- **stdout is sacred in MCP** — the JSON-RPC protocol uses stdout exclusively for structured communication. A single stray `print()` statement (especially one containing emoji on Windows) corrupts the message stream and crashes the server. Every debug log must go to stderr.
- **Gemini as a reasoning layer, not a chatbot** — using Gemini purely for structured analysis tasks (sprint scoring, PR review, standup generation) rather than open-ended chat keeps outputs consistent and parseable. Prompts are engineered for structured output, not conversational responses.
- **Three-layer architecture makes enterprise integrations maintainable** — separating `services/` (API calls), `tools/` (MCP handlers), and `reasoning/` (AI analysis) means adding a new integration (e.g., PagerDuty) requires only a new service file and new tool handlers — nothing else changes.

---

## 🔮 Planned Enhancements

- **HTTP transport mode** — deploy as a shared team server accessible by multiple engineers simultaneously
- **Per-user authentication** — each engineer connects with their own API tokens
- **Redis caching** — cache GitHub and Jira responses to reduce latency and API rate limit usage
- **Additional integrations** — PagerDuty (incidents), Datadog (metrics), Jenkins (CI/CD triggers)
- **Historical analytics** — store sprint health scores over time for trend analysis
- **Webhook support** — proactive Slack alerts when PRs go stale or sprint falls behind schedule

---

## 👩‍💻 Author

**Charunya**
🔗 [GitHub Profile](https://github.com/Charu305)

---

## 📄 License

This project is developed for educational and portfolio purposes.
