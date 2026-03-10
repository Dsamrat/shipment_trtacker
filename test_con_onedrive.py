#!/usr/bin/env python3
"""
Blue Rhine — OneDrive Connection Tester
========================================
Run this script to verify your OneDrive credentials
and folder access BEFORE running bl_sync.py

USAGE:
    python test_onedrive.py

REQUIREMENTS:
    pip install msal requests python-dotenv
"""

import os, sys, json
from datetime import datetime

# Load .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ .env file loaded")
except ImportError:
    print("⚠️  python-dotenv not installed — reading system env vars only")

try:
    import msal
    import requests
except ImportError:
    print("❌ Missing libraries. Run: pip install msal requests")
    sys.exit(1)

# ─────────────────────────────────────────────────────────────
# CONFIGURATION — edit these or set in .env
# ─────────────────────────────────────────────────────────────
CLIENT_ID     = os.environ.get("ONEDRIVE_CLIENT_ID", "")
TENANT_ID     = os.environ.get("ONEDRIVE_TENANT_ID", "common")
CLIENT_SECRET = os.environ.get("ONEDRIVE_CLIENT_SECRET", "")
FOLDER_PATH   = os.environ.get("ONEDRIVE_FOLDER", "BlueRhine/BL_PDFs")
# e.g. "BlueRhine/BL_PDFs" or just "BL_PDFs"

GRAPH_URL     = "https://graph.microsoft.com/v1.0"
ONEDRIVE_USER = "brgtpurchase@bluerhine.com"

# ─────────────────────────────────────────────────────────────
# TEST 1 — Check credentials are set
# ─────────────────────────────────────────────────────────────
def test_credentials():
    print("\n" + "="*50)
    print("TEST 1: Checking credentials")
    print("="*50)

    missing = []
    if not CLIENT_ID:     missing.append("ONEDRIVE_CLIENT_ID")
    if not CLIENT_SECRET: missing.append("ONEDRIVE_CLIENT_SECRET")
    if not TENANT_ID:     missing.append("ONEDRIVE_TENANT_ID")

    if missing:
        print(f"❌ Missing env vars: {', '.join(missing)}")
        print("   Add them to your .env file:")
        for m in missing:
            print(f"   {m}=your_value_here")
        return False

    print(f"✅ CLIENT_ID     : {CLIENT_ID[:8]}...{CLIENT_ID[-4:]}")
    print(f"✅ TENANT_ID     : {TENANT_ID}")
    print(f"✅ CLIENT_SECRET : {'*' * 20} (set)")
    print(f"✅ FOLDER_PATH   : {FOLDER_PATH}")
    return True


# ─────────────────────────────────────────────────────────────
# TEST 2 — Authenticate with Microsoft
# ─────────────────────────────────────────────────────────────
def test_authentication():
    print("\n" + "="*50)
    print("TEST 2: Authenticating with Microsoft")
    print("="*50)

    try:
        app = msal.ConfidentialClientApplication(
            CLIENT_ID,
            authority=f"https://login.microsoftonline.com/{TENANT_ID}",
            client_credential=CLIENT_SECRET
        )
        result = app.acquire_token_for_client(
            scopes=["https://graph.microsoft.com/.default"]
        )

        if "access_token" in result:
            token = result["access_token"]
            expires = result.get("expires_in", 0)
            print(f"✅ Authentication successful")
            print(f"✅ Token received  : {token[:20]}...")
            print(f"✅ Token expires in: {expires}s ({expires//60} minutes)")
            return token
        else:
            err  = result.get("error", "unknown")
            desc = result.get("error_description", "no description")
            print(f"❌ Authentication failed")
            print(f"   Error     : {err}")
            print(f"   Description: {desc}")
            print("\n   Common fixes:")
            print("   - Check CLIENT_ID and CLIENT_SECRET are correct")
            print("   - Ensure app has 'Files.Read.All' permission in Azure AD")
            print("   - Make sure admin consent was granted in Azure portal")
            return None

    except Exception as e:
        print(f"❌ Authentication exception: {e}")
        return None


# ─────────────────────────────────────────────────────────────
# TEST 3 — Check Microsoft Graph API access
# ─────────────────────────────────────────────────────────────
def test_graph_api(token):
    print("\n" + "="*50)
    print("TEST 3: Microsoft Graph API access")
    print("="*50)
    user = "brgtpurchase@bluerhine.com"
    headers = {"Authorization": f"Bearer {token}"}

    try:
        #r = requests.get(f"{GRAPH_URL}/me", headers=headers, timeout=10)
        r = requests.get(f"{GRAPH_URL}/users/{user}", headers=headers, timeout=10)

        if r.status_code == 200:
            user = r.json()
            print(f"✅ Graph API accessible")
            print(f"✅ Logged in as : {user.get('displayName', 'N/A')}")
            print(f"✅ Email         : {user.get('mail') or user.get('userPrincipalName', 'N/A')}")
            return True

        elif r.status_code == 401:
            print("❌ Graph API: Unauthorized (401)")
            print("   Fix: Token may be invalid or expired")
            return False

        elif r.status_code == 403:
            print("❌ Graph API: Forbidden (403)")
            print("   Fix: App needs 'User.Read' permission in Azure AD")
            return False

        else:
            print(f"❌ Graph API returned: {r.status_code}")
            print(f"   Response: {r.text[:200]}")
            return False

    except requests.exceptions.Timeout:
        print("❌ Graph API: Request timed out")
        return False
    except Exception as e:
        print(f"❌ Graph API exception: {e}")
        return False


# ─────────────────────────────────────────────────────────────
# TEST 4 — Access OneDrive root
# ─────────────────────────────────────────────────────────────
def test_onedrive_root(token):
    print("\n" + "="*50)
    print("TEST 4: OneDrive root access")
    print("="*50)

    headers = {"Authorization": f"Bearer {token}"}

    try:
        #r = requests.get(f"{GRAPH_URL}/me/drive/root", headers=headers, timeout=10)
        user = "brgtpurchase@bluerhine.com"
        r = requests.get(f"{GRAPH_URL}/users/{user}/drive/root", headers=headers, timeout=10)

        if r.status_code == 200:
            drive = r.json()
            print(f"✅ OneDrive accessible")
            print(f"✅ Drive type  : {drive.get('driveType', 'N/A')}")
            print(f"✅ Drive ID    : {drive.get('id', 'N/A')[:20]}...")
            quota = drive.get("quota", {})
            if quota:
                used  = quota.get("used", 0) / (1024**3)
                total = quota.get("total", 0) / (1024**3)
                print(f"✅ Storage used: {used:.2f} GB / {total:.2f} GB")
            return True

        elif r.status_code == 403:
            print("❌ OneDrive: Forbidden (403)")
            print("   Fix: App needs 'Files.Read.All' permission")
            return False

        else:
            print(f"❌ OneDrive root returned: {r.status_code}")
            print(f"   Response: {r.text[:200]}")
            return False

    except Exception as e:
        print(f"❌ OneDrive root exception: {e}")
        return False


# ─────────────────────────────────────────────────────────────
# TEST 5 — Access specific BL folder
# ─────────────────────────────────────────────────────────────
def test_folder_access(token):
    print("\n" + "="*50)
    print(f"TEST 5: Folder access — '{FOLDER_PATH}'")
    print("="*50)

    headers = {"Authorization": f"Bearer {token}"}

    try:
        #url = f"{GRAPH_URL}/me/drive/root:/{FOLDER_PATH}:/children"

        user = "brgtpurchase@bluerhine.com"
        url = f"{GRAPH_URL}/users/{user}/drive/root:/{FOLDER_PATH}:/children"
        r   = requests.get(url, headers=headers, timeout=10)

        if r.status_code == 200:
            data  = r.json()
            items = data.get("value", [])
            pdfs  = [i for i in items if i["name"].lower().endswith(".pdf")]
            other = [i for i in items if not i["name"].lower().endswith(".pdf")]

            print(f"✅ Folder found and accessible")
            print(f"✅ Total items  : {len(items)}")
            print(f"✅ PDF files    : {len(pdfs)}")
            print(f"✅ Other files  : {len(other)}")

            if pdfs:
                print(f"\n   📄 PDF files found ({min(5, len(pdfs))} shown):")
                for pdf in pdfs[:5]:
                    size = pdf.get("size", 0) / 1024
                    modified = pdf.get("lastModifiedDateTime", "")[:10]
                    print(f"      • {pdf['name']:<50} {size:>8.1f} KB  {modified}")
                if len(pdfs) > 5:
                    print(f"      ... and {len(pdfs)-5} more PDF(s)")
            else:
                print("   ⚠️  No PDF files found in this folder")
                print("   Check if the folder path is correct")
                print(f"   Items in folder:")
                for item in items[:10]:
                    print(f"      • {item['name']}")

            return len(pdfs)

        elif r.status_code == 404:
            print(f"❌ Folder not found: '{FOLDER_PATH}'")
            print("   Common fixes:")
            print("   - Check the folder name spelling (case-sensitive)")
            print("   - Make sure the folder exists in your OneDrive")
            print("   - Try listing root to see available folders")
            _list_root_folders(token, headers)
            return 0

        elif r.status_code == 403:
            print(f"❌ Folder access forbidden (403)")
            print("   Fix: App needs 'Files.Read.All' permission")
            return 0

        else:
            print(f"❌ Folder access returned: {r.status_code}")
            print(f"   Response: {r.text[:300]}")
            return 0

    except Exception as e:
        print(f"❌ Folder access exception: {e}")
        return 0


def _list_root_folders(token, headers):
    """Helper — lists root folders to help find correct path."""
    try:
        r = requests.get(
            f"{GRAPH_URL}/me/drive/root/children",
            headers=headers, timeout=10
        )
        if r.status_code == 200:
            folders = [i for i in r.json().get("value", [])
                       if "folder" in i]
            if folders:
                print("\n   📁 Root folders in your OneDrive:")
                for f in folders:
                    print(f"      • {f['name']}")
    except:
        pass


# ─────────────────────────────────────────────────────────────
# TEST 6 — Download a sample PDF
# ─────────────────────────────────────────────────────────────
def test_download_sample(token):
    print("\n" + "="*50)
    print("TEST 6: Download sample PDF")
    print("="*50)

    headers = {"Authorization": f"Bearer {token}"}

    try:
        # Get first PDF in folder
        #url  = f"{GRAPH_URL}/me/drive/root:/{FOLDER_PATH}:/children"
        # If downloadUrl is empty, use this URL to get the content directly:
        user = "brgtpurchase@bluerhine.com"
        url = f"https://graph.microsoft.com/v1.0/users/{user}/drive/root:/{FOLDER_PATH}:/children"
        # This URL will return the actual file bytes directly.
        r    = requests.get(url, headers=headers, timeout=10)
        pdfs = [i for i in r.json().get("value", [])
                if i["name"].lower().endswith(".pdf")]

        if not pdfs:
            print("⚠️  No PDFs to download — skipping test")
            return False

        sample = pdfs[0]
        fname  = sample["name"]
        dl_url = sample.get("@microsoft.graph.downloadUrl")

        print(f"   Downloading: {fname}")

        dl   = requests.get(dl_url, timeout=30)
        size = len(dl.content) / 1024

        if dl.status_code == 200 and size > 0:
            print(f"✅ Download successful")
            print(f"✅ File size    : {size:.1f} KB")
            print(f"✅ Content-Type : {dl.headers.get('Content-Type', 'N/A')}")
            print(f"   File starts with: {dl.content[:4]} "
                  f"({'PDF' if dl.content[:4] == b'%PDF' else 'NOT a valid PDF'})")
            return True
        else:
            print(f"❌ Download failed: {dl.status_code}")
            return False

    except Exception as e:
        print(f"❌ Download exception: {e}")
        return False


# ─────────────────────────────────────────────────────────────
# MAIN — Run all tests
# ─────────────────────────────────────────────────────────────
def main():
    print("\n" + "🔷"*25)
    print("   Blue Rhine — OneDrive Connection Tester")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("🔷"*25)

    results = {}

    # Test 1 — Credentials
    results["credentials"] = test_credentials()
    if not results["credentials"]:
        print("\n❌ STOPPED: Fix credentials before continuing")
        print_summary(results)
        sys.exit(1)

    # Test 2 — Authentication
    token = test_authentication()
    results["authentication"] = token is not None
    if not token:
        print("\n❌ STOPPED: Fix authentication before continuing")
        print_summary(results)
        sys.exit(1)

    # Test 3 — Graph API
    results["graph_api"] = test_graph_api(token)

    # Test 4 — OneDrive root
    results["onedrive_root"] = test_onedrive_root(token)

    # Test 5 — Folder access
    pdf_count = test_folder_access(token)
    results["folder_access"] = pdf_count > 0

    # Test 6 — Download sample
    if results["folder_access"]:
        results["download"] = test_download_sample(token)
    else:
        results["download"] = False
        print("\nTEST 6: Skipped (folder not accessible)")

    print_summary(results)


def print_summary(results):
    print("\n" + "="*50)
    print("SUMMARY")
    print("="*50)
    icons = {True: "✅", False: "❌"}
    labels = {
        "credentials":    "Credentials set",
        "authentication": "Microsoft auth",
        "graph_api":      "Graph API access",
        "onedrive_root":  "OneDrive root",
        "folder_access":  "BL folder access",
        "download":       "PDF download",
    }
    passed = sum(1 for v in results.values() if v)
    total  = len(results)

    for key, label in labels.items():
        status = results.get(key, False)
        print(f"  {icons[status]}  {label}")

    print(f"\n  Result: {passed}/{total} tests passed")

    if passed == total:
        print("\n  🎉 All tests passed!")
        print("  ✅ OneDrive is ready for bl_sync.py")
        print(f"\n  Run command:")
        print(f"  python bl_sync.py \\")
        print(f"    --source onedrive://{FOLDER_PATH} \\")
        print(f"    --output ./dashboard \\")
        print(f"    --watch --interval 21600")
    else:
        print("\n  ⚠️  Fix the failed tests above before running bl_sync.py")


if __name__ == "__main__":
    main()
