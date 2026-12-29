#!/usr/bin/env python3
"""Create or update a pull request comment holding a diff.

Usage: pr-comment.py <id> <diff file>
Needs API (repository API URL), PR (number) and TOKEN in the environment.
"""

import json
import os
import sys
import urllib.request


def call(method, path, body=None):
    request = urllib.request.Request(
        os.environ["API"] + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": f"token {os.environ['TOKEN']}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


MAX_LENGTH = 50_000

comment_id, diff_file = sys.argv[1:]
marker = f"<!-- {comment_id} -->"
with open(diff_file, encoding="utf-8") as file:
    diff = file.read().strip()

issue = f"/issues/{os.environ['PR']}/comments"
existing = next((c for c in call("GET", issue) if c["body"].startswith(marker)), None)

# A pull request without changes needs no comment, but an outdated one must go.
if diff or existing:
    # The diff can itself contain ``` so use a longer fence.
    note = ""
    if len(diff) > MAX_LENGTH:
        diff = diff[:MAX_LENGTH]
        note = "\n\nThe diff is cut off here, see the job log for all of it."
    text = f"`````diff\n{diff}\n`````{note}" if diff else "No changes."
    body = {"body": f"{marker}\n**{comment_id}**\n\n{text}"}
    if existing:
        call("PATCH", f"/issues/comments/{existing['id']}", body)
    else:
        call("POST", issue, body)
