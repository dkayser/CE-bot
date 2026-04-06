#!/bin/bash
# Download ISO 7010 SVGs from Wikimedia Commons
# 1 file every 2 seconds, skips existing files

OUTDIR="$(dirname "$0")/iso-7010-svg"
TITLES="/tmp/iso7010_titles_clean.txt"
UA="ISO7010-Downloader/1.0 (educational use)"
API="https://commons.wikimedia.org/w/api.php"

mkdir -p "$OUTDIR"

total=$(wc -l < "$TITLES")
downloaded=0
skipped=0
errors=0
i=0

while IFS= read -r title; do
    i=$((i + 1))

    # Sanitize filename
    filename=$(echo "$title" | sed 's/^File://' | sed 's/[;,]//g' | sed 's/ /_/g')
    filepath="$OUTDIR/$filename"

    if [ -f "$filepath" ]; then
        skipped=$((skipped + 1))
        continue
    fi

    # Get download URL from API
    encoded_title=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$title'))" 2>/dev/null || echo "$title" | sed 's/ /%20/g')
    url=$(curl -s -A "$UA" "${API}?action=query&titles=$(echo "$title" | python3 -c 'import sys,urllib.parse; print(urllib.parse.quote(sys.stdin.read().strip()))')&prop=imageinfo&iiprop=url&format=json" \
        | python3 -c "import json,sys; d=json.load(sys.stdin); [print(p['imageinfo'][0]['url']) for p in d['query']['pages'].values()]" 2>/dev/null)

    if [ -z "$url" ]; then
        echo "  ERROR: no URL for $title"
        errors=$((errors + 1))
        sleep 2
        continue
    fi

    # Download the SVG
    http_code=$(curl -s -A "$UA" -o "$filepath" -w "%{http_code}" "$url")

    if [ "$http_code" = "200" ]; then
        downloaded=$((downloaded + 1))
        echo "  [$i/$total] $filename"
    elif [ "$http_code" = "429" ]; then
        echo "  Rate limited on $filename, waiting 30s..."
        rm -f "$filepath"
        sleep 30
        # Retry
        http_code=$(curl -s -A "$UA" -o "$filepath" -w "%{http_code}" "$url")
        if [ "$http_code" = "200" ]; then
            downloaded=$((downloaded + 1))
            echo "  [$i/$total] $filename (retry OK)"
        else
            echo "  ERROR: $filename (HTTP $http_code)"
            rm -f "$filepath"
            errors=$((errors + 1))
        fi
    else
        echo "  ERROR: $filename (HTTP $http_code)"
        rm -f "$filepath"
        errors=$((errors + 1))
    fi

    sleep 2
done < "$TITLES"

echo ""
echo "Done! Downloaded: $downloaded, Skipped: $skipped, Errors: $errors, Total: $total"
