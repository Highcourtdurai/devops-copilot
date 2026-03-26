import os
from dataclasses import dataclass
from datetime import datetime
from slack_sdk import WebClient         # official Slack Python SDK
from slack_sdk.errors import SlackApiError

_client = WebClient(token=os.getenv("SLACK_BOT_TOKEN"))
DEFAULT_CHANNEL = os.getenv("SLACK_DEFAULT_CHANNEL", "#engineering")

@dataclass
class SlackMessage:
    author:      str
    text:        str
    timestamp:   str
    reply_count: int
    reactions:   list[str]

    def dict(self):
        return self.__dict__


@dataclass
class PostResult:
    success:   bool
    channel:   str
    timestamp: str

    def dict(self):
        return self.__dict__
    
def _resolve_channel_id(channel_name: str) ->str:

    if channel_name.startswith(('C','D','G')) and channel_name[1:].isupper():
        return channel_name
    name = channel_name.lstrip('#')

    response = _client.conversations_list(types='public_channel,private_channel',limit=200)
    channels = response['channels']

    match = next((c for c in channels if c['name']==name),None)

    if not match:
        raise ValueError(
            f'Channel "{channel_name}" not found. '
            f'Invite the bot first: /invite @YourBotName in that channel.'
        )

    return match["id"]

def post_message(
    message:   str,
    channel:   str = DEFAULT_CHANNEL,
    thread_ts: str = None,
) -> PostResult:
    channel_id = _resolve_channel_id(channel)

    kwargs = {
        "channel": channel_id,
        "text":    message,
        "mrkdwn":  True,
    }
    if thread_ts:
        kwargs["thread_ts"] = thread_ts

    response = _client.chat_postMessage(**kwargs)

    if not response["ok"]:
        raise SlackApiError(f"Slack error: {response['error']}", response)

    return PostResult(
        success   = True,
        channel   = channel,
        timestamp = response["ts"],
    )
def get_messages(channel: str, limit: int = 20) -> list[SlackMessage]:
    
    channel_id = _resolve_channel_id(channel)

    response = _client.conversations_history(channel=channel_id, limit=limit)

    if not response["ok"]:
        raise SlackApiError(f"Slack error: {response['error']}", response)

    messages = response["messages"]

    # Collect unique user IDs to resolve
    user_ids = list({m.get("user") for m in messages if m.get("user")})

    # Resolve IDs → names (batch)
    # Python dict comprehension — clean and readable
    user_map = {}
    for uid in user_ids[:20]:
        try:
            user_response = _client.users_info(user=uid)
            if user_response["ok"]:
                user = user_response["user"]
                user_map[uid] = user.get("real_name") or user.get("name", uid)
        except Exception:
            pass  # non-critical, fall back to raw ID

    return [
        SlackMessage(
            author      = user_map.get(m.get("user", ""), m.get("user", "Bot")),
            text        = (m.get("text", ""))[:500],
            timestamp   = datetime.fromtimestamp(float(m["ts"])).isoformat(),
            reply_count = m.get("reply_count", 0),
            reactions   = [
                f"{r['name']}({r['count']})"
                for r in m.get("reactions", [])
            ],
        )
        for m in messages
    ]

def post_standup(
    done:     list[str],
    doing:    list[str],
    blockers: list[str],
    channel:  str = DEFAULT_CHANNEL,
    author:   str = None,
) -> PostResult:
    
    today = datetime.now().strftime("%A, %B %d")
    author_label = f" — {author}" if author else ""

    # Build message lines using list + join (Pythonic way)
    lines = [
        f"*📋 Standup{author_label} — {today}*",
        "",
        "*Done:*",
        *[f"• ✅ {item}" for item in done],
        "",
        "*Doing:*",
        *[f"• 🔨 {item}" for item in doing],
        "",
        "*Blockers:*",
        *(
            [f"• 🚨 {b}" for b in blockers]
            if blockers
            else ["• None"]
        ),
    ]

    return post_message("\n".join(lines), channel)