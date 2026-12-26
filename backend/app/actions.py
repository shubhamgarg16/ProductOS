"""External actions. The only code that writes outside this app, and it runs only after approval."""
import re

import httpx

from .config import get_settings

REPO = re.compile(r"[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}")


class ActionError(RuntimeError):
    pass


def create_github_issue(payload: dict) -> dict:
    token = get_settings().github_token
    if not token:
        raise ActionError("GITHUB_TOKEN is not set on the server")
    try:
        r = httpx.post(f"https://api.github.com/repos/{payload['repo']}/issues", timeout=20,
                       headers={"Authorization": f"Bearer {token.get_secret_value()}", "Accept": "application/vnd.github+json"},
                       json={"title": payload["title"], "body": payload["body"]})
    except httpx.HTTPError as e:
        raise ActionError("GitHub did not answer. Check the repository before trying again: the issue may have been created") from e
    if r.status_code != 201:
        reason = {401: "GitHub rejected the token", 403: "The token cannot create issues there", 404: "Repository not found, or the token cannot see it", 410: "Issues are turned off for this repository"}
        raise ActionError(reason.get(r.status_code, f"GitHub returned {r.status_code}"))
    return {"url": r.json()["html_url"]}


HANDLERS = {"github_issue": create_github_issue}
