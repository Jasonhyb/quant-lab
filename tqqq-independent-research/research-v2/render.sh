#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
pandoc REPORT.md --from=markdown-smart --to=html5 --standalone --embed-resources --toc --toc-depth=2 --css=report.css -o REPORT.html
