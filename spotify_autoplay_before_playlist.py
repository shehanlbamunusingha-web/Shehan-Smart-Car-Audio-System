import json
import time
import urllib.request
import websocket

DEBUG_URL = "http://127.0.0.1:9222/json/list"

JAVASCRIPT = """
(() => {
    const button = document.querySelector(
        '[data-testid="control-button-playpause"]'
    );

    if (!button || button.disabled) return 'NOT_READY';

    const label = (button.getAttribute('aria-label') || '').toLowerCase();

    if (label === 'play') {
        button.click();
        return 'PLAY_CLICKED';
    }

    if (label === 'pause') {
        return 'ALREADY_PLAYING';
    }

    return 'NOT_READY';
})()
"""


def find_spotify_tab():
    with urllib.request.urlopen(DEBUG_URL, timeout=3) as response:
        tabs = json.load(response)

    return next(
        (
            tab for tab in tabs
            if tab.get("type") == "page"
            and "open.spotify.com" in tab.get("url", "")
        ),
        None
    )


def execute_javascript(ws, expression):
    ws.send(json.dumps({
        "id": 1,
        "method": "Runtime.evaluate",
        "params": {
            "expression": expression,
            "returnByValue": True
        }
    }))

    while True:
        response = json.loads(ws.recv())

        if response.get("id") != 1:
            continue

        if "error" in response:
            raise RuntimeError(response["error"])

        result = response.get("result", {})

        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"])

        return result.get("result", {}).get("value")


print("Waiting for Spotify playback controls...", flush=True)

for attempt in range(60):
    ws = None

    try:
        tab = find_spotify_tab()

        if tab:
            ws = websocket.create_connection(
                tab["webSocketDebuggerUrl"],
                timeout=5,
                suppress_origin=True
            )

            result = execute_javascript(ws, JAVASCRIPT)

            if result == "PLAY_CLICKED":
                print("Spotify playback started automatically.", flush=True)
                raise SystemExit(0)

            if result == "ALREADY_PLAYING":
                print("Spotify is already playing.", flush=True)
                raise SystemExit(0)

            print(
                f"Spotify is not ready yet ({attempt + 1}/60).",
                flush=True
            )

    except SystemExit:
        raise

    except Exception as error:
        print(f"Attempt {attempt + 1}: {error}", flush=True)

    finally:
        if ws is not None:
            try:
                ws.close()
            except Exception:
                pass

    time.sleep(3)

print("ERROR: Spotify did not become ready for autoplay.", flush=True)
raise SystemExit(1)
