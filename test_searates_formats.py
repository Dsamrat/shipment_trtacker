#!/usr/bin/env python3
"""
SeaRates Parameter Format Tester
Tests all known API parameter formats to find which works for your key.
"""
import requests, json

API_KEY = "K-A0801312-5153-4366-8EAF-650D38AF7414"

# Known valid container for testing
TEST_CONTAINER = "WHSU2085765"   # 11-char valid format
TEST_BL        = "HQDJEA2600582"

print("=" * 60)
print("SeaRates API Format Tester")
print("=" * 60)

FORMATS = [
    # Format 1 — Bearer token + type param (current code)
    {
        "name":    "Format 1: Bearer + type=container",
        "url":     "https://tracking.searates.com/tracking",
        "headers": {"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"},
        "params":  {"number": TEST_CONTAINER, "type": "container", "sealine": "AUTO"},
    },
    # Format 2 — Bearer token WITHOUT sealine
    {
        "name":    "Format 2: Bearer + type=container (no sealine)",
        "url":     "https://tracking.searates.com/tracking",
        "headers": {"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"},
        "params":  {"number": TEST_CONTAINER, "type": "container"},
    },
    # Format 3 — api_key as query param (old style)
    {
        "name":    "Format 3: api_key param (old style)",
        "url":     "https://tracking.searates.com/tracking",
        "headers": {"Accept": "application/json"},
        "params":  {"api_key": API_KEY, "number": TEST_CONTAINER, "type": "container"},
    },
    # Format 4 — Sirius v2 BL endpoint
    {
        "name":    "Format 4: Sirius v2 BL endpoint",
        "url":     "https://sirius.searates.com/v2/tracking/bl",
        "headers": {"Authorization": f"Bearer {API_KEY}"},
        "params":  {"number": TEST_BL},
    },
    # Format 5 — Sirius v2 container endpoint
    {
        "name":    "Format 5: Sirius v2 container endpoint",
        "url":     "https://sirius.searates.com/v2/tracking/container",
        "headers": {"Authorization": f"Bearer {API_KEY}"},
        "params":  {"number": TEST_CONTAINER},
    },
    # Format 6 — api_key in header
    {
        "name":    "Format 6: X-API-Key header",
        "url":     "https://tracking.searates.com/tracking",
        "headers": {"X-API-Key": API_KEY, "Accept": "application/json"},
        "params":  {"number": TEST_CONTAINER, "type": "container"},
    },
    # Format 7 — tracking with container_number param
    {
        "name":    "Format 7: container_number param",
        "url":     "https://tracking.searates.com/tracking",
        "headers": {"Authorization": f"Bearer {API_KEY}"},
        "params":  {"container_number": TEST_CONTAINER},
    },
    # Format 8 — type as 'cn' shorthand
    {
        "name":    "Format 8: type=cn shorthand",
        "url":     "https://tracking.searates.com/tracking",
        "headers": {"Authorization": f"Bearer {API_KEY}"},
        "params":  {"number": TEST_CONTAINER, "type": "cn"},
    },
]

for fmt in FORMATS:
    try:
        r = requests.get(fmt["url"], headers=fmt["headers"],
                         params=fmt["params"], timeout=15)
        body = r.text.strip()[:200] if r.text else "(empty)"

        status_icon = "✅" if r.status_code == 200 and body else "❌"
        print(f"\n{status_icon} {fmt['name']}")
        print(f"   HTTP   : {r.status_code}")
        print(f"   Body   : {body[:150]}")

        if r.status_code == 200 and body:
            try:
                data = r.json()
                if isinstance(data, dict) and not data.get("error"):
                    print(f"   RESULT : ✅ WORKING FORMAT FOUND!")
                    print(f"   Keys   : {list(data.keys())}")
            except:
                pass
    except Exception as e:
        print(f"\n❌ {fmt['name']}")
        print(f"   Error: {e}")

print("\n" + "=" * 60)
print("Copy the working format number and report back.")
print("=" * 60)
