#!/usr/bin/env python3
"""Download all ISO 7010 SVG pictograms from Wikimedia Commons.

Downloads ~1 file every 2 seconds to be respectful to the server.
Skips files that already exist locally. Safe to re-run.
"""

import json
import urllib.request
import urllib.parse
import os
import re
import time

CATEGORY = "Category:ISO_7010_safety_signs_(vector_drawings)"
API_URL = "https://commons.wikimedia.org/w/api.php"
OUT_DIR = os.path.join(os.path.dirname(__file__), "iso-7010-svg")
USER_AGENT = "ISO7010-Downloader/1.0 (educational use)"
DELAY = 2  # seconds between downloads

os.makedirs(OUT_DIR, exist_ok=True)


def api_request(params):
    params["format"] = "json"
    url = API_URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def get_all_files_with_urls():
    """Get all file titles + URLs from the category in batched API calls."""
    # Step 1: get all titles
    titles = []
    params = {
        "action": "query",
        "list": "categorymembers",
        "cmtitle": CATEGORY,
        "cmtype": "file",
        "cmlimit": "500",
    }
    while True:
        data = api_request(params)
        titles.extend(m["title"] for m in data["query"]["categorymembers"])
        if "continue" in data:
            params["cmcontinue"] = data["continue"]["cmcontinue"]
        else:
            break

    # Step 2: get URLs in batches of 50 (API limit)
    files = []
    for start in range(0, len(titles), 50):
        batch = titles[start:start + 50]
        data = api_request({
            "action": "query",
            "titles": "|".join(batch),
            "prop": "imageinfo",
            "iiprop": "url",
        })
        for page in data["query"]["pages"].values():
            title = page["title"]
            url = page["imageinfo"][0]["url"]
            files.append((title, url))
        time.sleep(1)

    return files


def sanitize_filename(title):
    name = title.replace("File:", "")
    name = re.sub(r'[;,]', '', name)
    name = re.sub(r'\s+', '_', name.strip())
    return name


def main():
    print("Fetching file list and URLs from category...")
    files = get_all_files_with_urls()
    print(f"Found {len(files)} files.")

    downloaded = 0
    skipped = 0
    errors = 0

    for i, (title, url) in enumerate(files, 1):
        filename = sanitize_filename(title)
        filepath = os.path.join(OUT_DIR, filename)

        if os.path.exists(filepath):
            skipped += 1
            continue

        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req) as resp:
                svg_data = resp.read()
            with open(filepath, "wb") as f:
                f.write(svg_data)
            downloaded += 1
            print(f"  [{i}/{len(files)}] {filename}")
            time.sleep(DELAY)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print(f"  Rate limited on {filename}, waiting 30s...")
                time.sleep(30)
                # Retry once
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(req) as resp:
                        svg_data = resp.read()
                    with open(filepath, "wb") as f:
                        f.write(svg_data)
                    downloaded += 1
                    print(f"  [{i}/{len(files)}] {filename} (retry OK)")
                    time.sleep(DELAY)
                except Exception as e2:
                    print(f"  ERROR {title}: {e2}")
                    errors += 1
            else:
                print(f"  ERROR {title}: {e}")
                errors += 1
        except Exception as e:
            print(f"  ERROR {title}: {e}")
            errors += 1

    print(f"\nDone! Downloaded: {downloaded}, Skipped: {skipped}, Errors: {errors}")
    print(f"Total files in category: {len(files)}")


if __name__ == "__main__":
    main()
