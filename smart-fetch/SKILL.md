---
name: smart-fetch
description: Fetches URL content as Markdown using a cascade of services.
---

# smart-fetch Skill

## Description
Fetches the content of a given URL as Markdown by trying a cascade of different web reader services. This skill is a more robust alternative to the built-in `web_fetch`. It can handle static pages quickly and has a powerful fallback for dynamic, JavaScript-heavy sites.

## Usage
The primary script for this skill is `run.sh`. To use it, execute the script with a URL as the argument.
Example: `~/.openclaw/workspace/skills/smart-fetch/scripts/run.sh <URL>`

## Logic
This skill attempts to retrieve the Markdown content of a URL by trying the following services in order:
1.  `markdown.new` (Fast, for simple pages)
2.  `defuddle.md` (Fast, for simple pages)
3.  `r.jina.ai` (Fast, for simple pages)
4.  **`Scrapling` (Powerful, for dynamic/protected pages)**

It will return the content from the first service that succeeds. The Scrapling step may take longer as it involves running a headless browser.
