#!/bin/bash
# Double-click to start Just Plain PDF (in your browser). You can also drag a PDF onto this in Terminal.
cd "$(dirname "$0")"
python3 pdf_editor.py "$@"
