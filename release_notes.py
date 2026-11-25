"""Prints the CHANGELOG.md section for one version, for the GitHub Release notes.

Usage: python release_notes.py 0.9.0
"""
import re
import sys

version = sys.argv[1]
text = open("CHANGELOG.md", encoding="utf-8").read()
# A section starts at "## 0.9.0" (anything may follow on that line) and runs to the next "## ".
match = re.search(rf"^## {re.escape(version)}(?=\s).*?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
if not match:
    sys.exit(f"CHANGELOG.md has no section for {version}")
print(match.group(1).strip())
