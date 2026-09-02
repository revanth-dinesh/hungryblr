#!/usr/bin/env python3
"""
HUNGRYBLR — Newsletter auto-publish (doPost route)
----------------------------------------------------
What this does: takes one newsletter issue markdown file (in the same
format Claude has been producing — a title line, a "## THE BIG STORY:"
lead section, one or more "##" sections, "---" dividers, and a closing
"**HUNGRYBLR** is Bangalore..." credit block) and POSTs it straight to
the deployed Apps Script Web App, which appends it as a new row in the
"Issues" sheet. No manual copy-paste into the Sheet required.

USAGE
  pip install requests markdown --break-system-packages   # one-time
  python3 publish_issue.py path/to/issue.md <APPS_SCRIPT_EXEC_URL>

  Example:
  python3 publish_issue.py claude_HUNGRYBLR_Newsletter_Issue02_2026-09-04.md \\
      "https://script.google.com/macros/s/AKfycby.../exec"

HOOKING THIS INTO THE SCHEDULED TASK
  Whatever writes the issue file (the scheduled newsletter task) should
  run this script immediately afterward, pointed at the file it just
  wrote and the same Apps Script URL that's pasted into newsletter.html.
  That's the entire automation: write issue -> run this -> live on the
  site. If the task environment can already run pip-installed Python
  and reach the open internet, no further plumbing is needed.

FILENAME CONVENTION THIS SCRIPT EXPECTS
  ..._IssueNN_YYYY-MM-DD.md   (matches what's already being produced)
  IssueNumber and Date are parsed straight from the filename. If a file
  doesn't match this pattern, pass --issue and --date explicitly instead
  (see --help).
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    import markdown
    import requests
except ImportError:
    sys.exit(
        "Missing dependencies. Run:\n"
        "  pip install requests markdown --break-system-packages"
    )


def parse_filename(path: Path):
    """Pull IssueNumber and Date out of ..._IssueNN_YYYY-MM-DD.md"""
    m = re.search(r"Issue0*(\d+)_(\d{4}-\d{2}-\d{2})", path.stem)
    if not m:
        return None, None
    issue_number = int(m.group(1))
    date_obj = datetime.strptime(m.group(2), "%Y-%m-%d")
    date_display = date_obj.strftime("%B %-d, %Y") if sys.platform != "win32" \
        else date_obj.strftime("%B %#d, %Y")
    return issue_number, date_display


def extract_fields(md_text: str):
    lines = md_text.splitlines()

    # Title: first non-empty line, minus leading '#'s
    title = next(l.lstrip("# ").strip() for l in lines if l.strip())

    # Subtitle: pull from the first "## THE BIG STORY: ..." heading if present,
    # else fall back to the first "##" heading found.
    subtitle = ""
    for l in lines:
        m = re.match(r"^##\s*THE BIG STORY:\s*(.+)$", l.strip(), re.IGNORECASE)
        if m:
            subtitle = m.group(1).strip()
            break
    if not subtitle:
        for l in lines:
            if l.strip().startswith("## "):
                subtitle = l.strip().lstrip("# ").strip()
                break

    # Body: from the first "##" heading through (not including) the closing
    # "**HUNGRYBLR** is Bangalore..." credit block.
    start_idx = next(i for i, l in enumerate(lines) if l.strip().startswith("## "))
    end_idx = next(
        (i for i, l in enumerate(lines) if l.strip().startswith("**HUNGRYBLR** is")),
        len(lines),
    )
    body_lines = lines[start_idx:end_idx]
    while body_lines and body_lines[-1].strip() in ("", "---"):
        body_lines.pop()

    # Ensure a blank line precedes any '- ' list block so python-markdown
    # treats it as a real list instead of folding it into the prior paragraph.
    fixed = []
    for line in body_lines:
        is_item = line.startswith("- ")
        prev_ok = fixed and (fixed[-1].strip() == "" or fixed[-1].startswith("- "))
        if is_item and not prev_ok:
            fixed.append("")
        fixed.append(line)

    body_html = markdown.markdown("\n".join(fixed), extensions=["nl2br"])
    body_html = body_html.replace("<h2>", "<h3>").replace("</h2>", "</h3>")

    return title, subtitle, body_html


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown_file", type=Path)
    ap.add_argument("apps_script_url")
    ap.add_argument("--issue", type=int, help="Override IssueNumber (skip filename parsing)")
    ap.add_argument("--date", help="Override Date, e.g. 'September 4, 2026'")
    ap.add_argument("--dry-run", action="store_true", help="Print the payload instead of sending it")
    args = ap.parse_args()

    if not args.markdown_file.exists():
        sys.exit(f"File not found: {args.markdown_file}")

    md_text = args.markdown_file.read_text(encoding="utf-8")

    issue_number, date_display = parse_filename(args.markdown_file)
    if args.issue is not None:
        issue_number = args.issue
    if args.date:
        date_display = args.date
    if issue_number is None or date_display is None:
        sys.exit(
            "Couldn't parse IssueNumber/Date from the filename.\n"
            "Pass them explicitly: --issue 3 --date 'September 6, 2026'"
        )

    title, subtitle, body_html = extract_fields(md_text)

    payload = {
        "IssueNumber": issue_number,
        "Date": date_display,
        "Title": title,
        "Subtitle": subtitle,
        "BodyHTML": body_html,
    }

    if args.dry_run:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    resp = requests.post(args.apps_script_url, json=payload, timeout=30)
    try:
        result = resp.json()
    except ValueError:
        sys.exit(f"Non-JSON response (HTTP {resp.status_code}): {resp.text[:300]}")

    if result.get("status") == "success":
        print(f"Published Issue {issue_number} ({title}) — row added to the Sheet.")
    else:
        sys.exit(f"Apps Script reported an error: {result.get('message')}")


if __name__ == "__main__":
    main()
