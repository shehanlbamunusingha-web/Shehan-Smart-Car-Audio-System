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

    if (label.includes('play') && !label.includes('pause')) {
        button.click();
        return 'PLAY_CLICKED';
    }

    if (label.includes('pause')) return 'ALREADY_PLAYING';

    return 'NOT_READY';
})()
"""

print("Waiting for Spotify to load...")

for attempt in range(60):
    try:
        tabs = json.load(urllib.request.urlopen(DEBUG_URL, timeout=3))
        spotify = next(
            (t for t in tabs if t.get("type") == "page"
             and "open.spotify.com" in t.get("url", "")),
            None
        )

        if spotify:
            ws = websocket.create_connection(
                spotify["webSocketDebuggerUrl"], timeout=5
            )
            ws.send(json.dumps({
                "id": 1,
                "method": "Runtime.evaluate",
                "params": {
                    "expression": JAVASCRIPT,
                    "returnByValue": True
                }
            }))

            response = json.loads(ws.recv())
            ws.close()

            result = response.get("result", {}).get("result", {}).get("value")

            if result == "PLAY_CLICKED":
                print("Spotify playback started automatically.")
                break

            if result == "ALREADY_PLAYING":
                print("Spotify is already playing.")
                break

    except Exception:
        pass

    time.sleep(3)
else:
    print("Spotify was not ready for automatic playback.")
    raise SystemExit(1)
