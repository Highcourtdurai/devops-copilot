import os
from dataclasses import dataclass
from typing import Optional
from github import Github

_repo = None

def _get_repo():
    global _repo
    if _repo is None:
        client = Github(os.getenv("GITHUB_TOKEN"))
        _repo  = client.get_repo(
            f"{os.getenv('GITHUB_OWNER')}/{os.getenv('GITHUB_REPO')}"
        )
    return _repo
@dataclass
class PullRequest:
    number:    int
    title:     str
    author:    str
    state:     str
    is_draft:  bool
    created_at: str
    updated_at: str
    url:       str
    reviewers: list[str]

    def dict(self):
        return self.__dict__


@dataclass
class FileChange:
    filename:  str
    status:    str
    additions: int
    deletions: int
    patch:     Optional[str]

    def dict(self):
        return self.__dict__


@dataclass
class PRDetail:
    number:       int
    title:        str
    body:         str
    author:       str
    base_branch:  str
    head_branch:  str
    additions:    int
    deletions:    int
    changed_files: int
    files:        list[FileChange]

    def dict(self):
        return {
            **self.__dict__,
            "files": [f.dict() for f in self.files]
        }


@dataclass
class Review:
    reviewer:     str
    state:        str
    submitted_at: str
    body:         str

    def dict(self):
        return self.__dict__


@dataclass
class GitHubIssue:
    number:    int
    title:     str
    author:    str
    labels:    list[str]
    assignees: list[str]
    created_at: str
    url:       str

    def dict(self):
        return self.__dict__
    
def fetch_pull_requests(
        state: str ="open",
        limit: int =10
) ->list[PullRequest]:
    
    prs=list(_get_repo().get_pulls(state=state)[:limit])

    return [
        PullRequest(
            number    = pr.number,
            title     = pr.title,
            author    = pr.user.login if pr.user else "unknown",
            state     = pr.state,
            is_draft  = pr.draft,
            created_at = str(pr.created_at),
            updated_at = str(pr.updated_at),
            url       = pr.html_url,
            reviewers = [r.login for r in pr.requested_reviewers],
        )
        for pr in prs
    ]

def fetch_pr_detail(pr_number:int) ->PRDetail:
    pr = _get_repo().get_pull(pr_number)
    files = list(pr.get_files())[:20]

    file_change=[
        FileChange(
            filename  = f.filename,
            status    = f.status,
            additions = f.additions,
            deletions = f.deletions,
            # Truncate large patches so we don't blow context window
            patch     = (f.patch[:500] + "...[truncated]") if f.patch and len(f.patch) > 500 else f.patch,
        )
        for f in files
    ]

    return PRDetail(
        number        = pr.number,
        title         = pr.title,
        body          = (pr.body or "")[:1000],
        author        = pr.user.login if pr.user else "unknown",
        base_branch   = pr.base.ref,
        head_branch   = pr.head.ref,
        additions     = pr.additions,
        deletions     = pr.deletions,
        changed_files = pr.changed_files,
        files         = file_change,
    )

def fetch_pr_reviews(pr_number:int) ->list[Review]:
    pr = _get_repo().get_pull(pr_number)
    reviews = list(pr.get_reviews())

    return [
        Review(
            reviewer     = r.user.login if r.user else "unknown",
            state        = r.state,
            submitted_at = str(r.submitted_at),
            body         = (r.body or "")[:500],
        )
        for r in reviews
    ]

def fetch_issues(
        labels: Optional[str]=None,
        limit: int =10
) -> list[GitHubIssue]:
    label_list = [l.strip() for l in labels.split(",")] if labels else []

    # get_issues() returns both issues AND PRs — filter PRs out
    issues = [
        i for i in _get_repo().get_issues(state="open", labels=label_list)
        if not i.pull_request
    ][:limit]

    return [
        GitHubIssue(
            number    = i.number,
            title     = i.title,
            author    = i.user.login if i.user else "unknown",
            labels    = [l.name for l in i.labels],
            assignees = [a.login for a in i.assignees],
            created_at = str(i.created_at),
            url       = i.html_url,
        )
        for i in issues
    ]
