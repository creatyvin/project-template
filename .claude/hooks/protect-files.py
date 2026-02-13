#!/usr/bin/env python3
"""
Hook: protect-files
Event: PreToolUse (Edit, Write)
Purpose: Block modifications to sensitive files

Exit codes:
  0 - Allow action
  2 - Block action (shows message to user)
"""
import json
import sys


PROTECTED_PATTERNS = [
    '.env',
    '.env.bak',
    '.env.local',
    '.env.production',
    'secrets/',
    'credentials',
    '.git/',
    'package-lock.json',
    'poetry.lock',
    'yarn.lock',
    '.claude/settings.json',  # Protect global settings
]

PROTECTED_EXACT = [
    '.gitignore',  # Prevent accidental deletion
]


def main():
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        # If no valid JSON, allow action
        sys.exit(0)

    tool_input = data.get('tool_input', {})
    file_path = tool_input.get('file_path', '')

    if not file_path:
        sys.exit(0)

    # Check exact matches
    for protected in PROTECTED_EXACT:
        if file_path.endswith(protected):
            print(f"Protected file (exact): {file_path}")
            sys.exit(2)

    # Check pattern matches
    for pattern in PROTECTED_PATTERNS:
        if pattern in file_path:
            print(f"Protected file: {file_path}")
            sys.exit(2)

    # Allow action
    sys.exit(0)


if __name__ == '__main__':
    main()
