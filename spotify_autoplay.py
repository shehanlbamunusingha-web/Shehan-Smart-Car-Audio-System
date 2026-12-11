import json
import time
import urllib.request
import websocket

DEBUG_URL = "http://127.0.0.1:9222/json/list"

JAVASCRIPT = """
(() => {
    const buttons = Array.from(document.querySelectorAll('button'))
        .filter(b => !b.disabled);

    const playlistButton = buttons.find(b =>
        (b.getAttribute('aria-label') || '').trim() ===
        'Play My playlist #1'
    );

    if (!playlistButton) return 'NOT_READY';

    playlistButton.click();
    return 'PLAYLIST_CLICKED';
})()
"""


def find_spotify_tab():
    with urllib.request.urlopen(DEBUG_URL, timeout=5) as response:
        tabs = json.load(response)

    return next(
        (
            tab for tab in tabs
            if tab.get("type") == "page"
            and "open.spotify.com" in tab.get("url", "")
        ),
        None
    )


def execute_javascript(ws):
    ws.send(json.dumps({
        "id": 1,
        "method": "Runtime.evaluate",
        "params": {
            "expression": JAVASCRIPT,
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


print("Waiting for My playlist #1...", flush=True)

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

            result = execute_javascript(ws)

            if result == "PLAYLIST_CLICKED":
                print("My playlist #1 playback started.", flush=True)
                raise SystemExit(0)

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

    print(f"Playlist not ready ({attempt + 1}/60).", flush=True)
    time.sleep(3)

print("ERROR: Could not start My playlist #1.", flush=True)
raise SystemExit(1)
