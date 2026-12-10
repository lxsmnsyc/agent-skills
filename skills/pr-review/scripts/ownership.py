#!/usr/bin/env python3
"""Does the session user own the repo a pull request goes to? Prints JSON.

Usage:
  ownership.py                 # the repo of the current checkout
  ownership.py --repo o/name   # a given repo

The target repo is the parent when the checkout is a fork, since a pull request
from a fork goes to the parent. The user owns the target when it is their user
repo, or when they have admin or maintain permission on it. A repo with no
remote is the user's own. When gh cannot answer, "own" is null.

Owned repos follow the user's own skills in full. In other repos, the repo's own
conventions decide (see "Repos the user does not own" in pr-author and pr-review).
"""
import argparse
import json
import subprocess
import sys

OWNER_PERMISSIONS = ("ADMIN", "MAINTAIN")


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def decide(me, owner, permission):
    """(own, reason) from the session user, the target repo's owner and the user's permission on it."""
    if me and owner and me.lower() == owner.lower():
        return True, "the user owns the repo"
    if permission in OWNER_PERMISSIONS:
        return True, f"the user has {permission.lower()} permission"
    if permission or (me and owner):
        return False, f"owned by {owner}; the user has {(permission or 'no').lower()} permission"
    return None, "gh could not tell who owns the repo"


def repo_view(repo):
    fields = "nameWithOwner,owner,isFork,parent,viewerPermission"
    out = run(["gh", "repo", "view"] + ([repo] if repo else []) + ["--json", fields])
    return json.loads(out) if out else None


def check(repo=None):
    if not repo and not run(["git", "remote"]):
        return {"repo": None, "own": True, "reason": "local repo with no remote"}
    info = repo_view(repo)
    if info and info.get("isFork") and info.get("parent"):
        parent = info["parent"]
        target = repo_view(f"{parent['owner']['login']}/{parent['name']}") or {}
        fork = info["nameWithOwner"]
        info = target or {"nameWithOwner": f"{parent['owner']['login']}/{parent['name']}",
                          "owner": parent["owner"]}
        info["fork"] = fork
    me = run(["gh", "api", "user", "--jq", ".login"])
    if not info:
        return {"repo": repo, "own": None, "reason": "gh could not read the repo", "session_user": me}
    owner = info["owner"]["login"]
    own, reason = decide(me, owner, info.get("viewerPermission"))
    out = {"repo": info["nameWithOwner"], "owner": owner, "session_user": me,
           "permission": info.get("viewerPermission"), "own": own, "reason": reason}
    if info.get("fork"):
        out["fork"] = info["fork"]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", help="owner/name; default: the current checkout's repo")
    args = ap.parse_args()
    print(json.dumps(check(args.repo), indent=2))


if __name__ == "__main__":
    sys.exit(main())
