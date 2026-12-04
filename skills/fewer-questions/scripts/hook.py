#!/usr/bin/env python3
"""Claude Code PreToolUse hook: stop questions that need no answer.

Enable with the environment variable FEWER_QUESTIONS_HOOK:
  block  stop the AskUserQuestion call (exit 2, the reason goes to Claude)
  warn   let the call through (the reason is only logged)
  unset  do nothing (default)

A question is stopped when:
  it asks to proceed, continue or go ahead, or asks whether a plan is ready
  only one of its options is not a decline (Yes next to No, Cancel, Stop, Skip)
A question that names an action needing consent (push, delete, publish,
deploy, merge, send, billed and the like) passes. A multi-select question
skips the option test.
"""
import json
import os
import re
import sys

PROCEED = re.compile(
    r"\b(should|shall|can|may) i (go ahead|proceed|continue|start|begin|move on|get started)\b"
    r"|\b(do you )?want me to (go ahead|proceed|continue|start|begin|keep going)\b"
    r"|\bis (the|this|my) (plan|approach|design) (ready|ok|okay|good|fine|acceptable)\b"
    r"|\bready (for me )?to (proceed|start|begin)\b"
    r"|\b(proceed|continue|go ahead)\s*\?\s*$",
    re.IGNORECASE,
)
DECLINE = re.compile(
    r"^(no|nope|cancel|stop|skip|abort|not now|not yet|later|don'?t|do not|leave it|keep (it )?as is"
    r"|nothing|none|neither|wait|hold off|decline)\b",
    re.IGNORECASE,
)
CONSENT = re.compile(
    r"\b(push|force|delete|remove|rm|drop|purge|wipe|overwrite|reset|rewrite history|publish|release"
    r"|deploy|merge|send|post|comment|open (a |the )?(pr|issue|pull request)|billed|bill|cost|pay|paid"
    r"|charge|uninstall|revoke|rotate)\b",
    re.IGNORECASE,
)


def label(option):
    text = option.get("label", "") if isinstance(option, dict) else str(option)
    return re.sub(r"\(recommended\)", "", text, flags=re.IGNORECASE).strip(" .!-,:")


def findings(question):
    text = question.get("question", "")
    options = question.get("options") or []
    consent = CONSENT.search(text) or any(CONSENT.search(label(o)) for o in options)
    if consent:
        return []
    found = []
    if PROCEED.search(text):
        found.append(f"\"{text}\" asks for permission the request already gave. Do the work.")
    if not question.get("multiSelect") and options:
        real = [label(o) for o in options if not DECLINE.search(label(o))]
        if len(real) <= 1:
            found.append(f"\"{text}\" has one real option ({', '.join(real) or 'none'}); the rest decline. "
                         "Take it and name the choice in the reply.")
    return found


def main():
    mode = os.environ.get("FEWER_QUESTIONS_HOOK", "").lower()
    if mode not in ("block", "warn"):
        return
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    if event.get("tool_name") != "AskUserQuestion":
        return
    found = []
    for question in (event.get("tool_input") or {}).get("questions") or []:
        if isinstance(question, dict):
            found.extend(findings(question))
    if not found:
        return
    report = (
        "This question needs no answer from the user:\n- " + "\n- ".join(found) + "\n"
        "Ask only when each answer leads to different work, or before an action that is hard to undo, "
        "reaches outside the machine or costs money. Name that action in the question. "
        "See the fewer-questions skill."
    )
    print(report, file=sys.stderr)
    sys.exit(2 if mode == "block" else 0)


if __name__ == "__main__":
    main()
