import json
import time
import urllib.request
import websocket

DEBUG_URL = "http://127.0.0.1:9222/json/list"
SPOTIFY_URL = "https://open.spotify.com"

def internet_available():
    try:
        urllib.request.urlopen(SPOTIFY_URL, timeout=8)
        return True
    except Exception:
        return False

def get_target_tab():
    try:
        tabs = json.load(
            urllib.request.urlopen(DEBUG_URL, timeout=5)
        )

        pages = [
            tab for tab in tabs
            if tab.get("type") == "page"
        ]

        # Prefer an existing Spotify tab.
        for tab in pages:
            if "open.spotify.com" in tab.get("url", ""):
                return tab

        # Otherwise use the empty browser tab.
        for tab in pages:
            if tab.get("url", "") in ("", "about:blank"):
                return tab

    except Exception as error:
        print("Browser check failed:", error)

    return None

def recover_spotify():
    tab = get_target_tab()

    if not tab:
        print("No suitable browser tab found.")
        return

    try:
        ws = websocket.create_connection(
            tab["webSocketDebuggerUrl"], timeout=8
        )

        if "open.spotify.com" in tab.get("url", ""):
            method = "Page.reload"
            params = {"ignoreCache": True}
            print("Refreshing Spotify...")
        else:
            method = "Page.navigate"
            params = {"url": SPOTIFY_URL}
            print("Opening Spotify in the empty tab...")

        ws.send(json.dumps({
            "id": 1,
            "method": method,
            "params": params
        }))

        print("Browser recovery command sent.")
        ws.close()

    except Exception as error:
        print("Spotify recovery failed:", error)

print("Spotify recovery monitor started.", flush=True)

offline = False
first_check = True
failures = 0
successes = 0

while True:
    if internet_available():
        successes += 1
        failures = 0

        if successes >= 2:
            if offline:
                print("Internet restored.", flush=True)
                time.sleep(5)
                recover_spotify()
                offline = False

            elif first_check:
                print("Internet available. Checking Spotify page.", flush=True)
                recover_spotify()
                first_check = False

    else:
        failures += 1
        successes = 0

        if failures >= 2 and not offline:
            print("Internet connection lost.", flush=True)
            offline = True

    time.sleep(20)
