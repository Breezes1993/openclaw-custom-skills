#!/bin/bash
# run.sh for smart-fetch skill

# Check if a URL is provided
if [ -z "$1" ]; then
  echo "Usage: $0 <URL>"
  exit 1
fi

URL="$1"

# --- Methods 1, 2, 3: Simple Fetchers ---

# Method 1: markdown.new
if curl_output=$(curl -sfL "https://markdown.new/$URL" 2>/dev/null); then
  if [ -n "$curl_output" ]; then
    echo "$curl_output"
    exit 0
  fi
fi

# Method 2: defuddle.md
if curl_output=$(curl -sfL "https://defuddle.md/$URL" 2>/dev/null); then
  if [ -n "$curl_output" ]; then
    echo "$curl_output"
    exit 0
  fi
fi

# Method 3: r.jina.ai
if curl_output=$(curl -sfL "https://r.jina.ai/$URL" 2>/dev/null); then
  if [ -n "$curl_output" ]; then
    echo "$curl_output"
    exit 0
  fi
fi

# --- Method 4: Scrapling Fallback ---
VENV_PATH=~/.openclaw/workspace/agent-reach-venv/bin/activate
if [ -f "$VENV_PATH" ]; then
  # Activate venv and run scrapling
  source "$VENV_PATH"
  if scrapling_output=$(timeout 60 scrapling extract stealthy-fetch "$URL" /dev/stdout --solve-cloudflare 2>/dev/null); then
    if [ -n "$scrapling_output" ]; then
      echo "$scrapling_output"
      exit 0
    fi
  fi
else
  echo "Scrapling venv not found at $VENV_PATH" >&2
fi

# --- Fallback to Agent-managed browser fetch ---
# If all previous methods failed, signal the calling agent to use the browser tool.
echo "OC_BROWSER_FALLBACK_NEEDED:$URL"
exit 0
