import json
import urllib.request
import websocket
import threading
import dbus
import dbus.service
import dbus.mainloop.glib
from gi.repository import GLib

BLUEZ = "org.bluez"
ADAPTER = "/org/bluez/hci0"
PLAYER_PATH = "/org/mpris/MediaPlayer2"

PLAYER_IFACE = "org.mpris.MediaPlayer2.Player"
ROOT_IFACE = "org.mpris.MediaPlayer2"
PROPERTIES_IFACE = "org.freedesktop.DBus.Properties"

DOUBLE_PRESS_MS = 450
pending = {"Next": None, "Previous": None}

# Persistent Chromium debugging connection
cdp_ws = None
cdp_lock = threading.Lock()
cdp_request_id = 0


def close_cdp_connection():
    global cdp_ws

    if cdp_ws is not None:
        try:
            cdp_ws.close()
        except Exception:
            pass
        cdp_ws = None


def execute_cdp(expression):
    global cdp_ws, cdp_request_id

    with cdp_lock:
        try:
            if cdp_ws is None:
                tabs = json.load(
                    urllib.request.urlopen(
                        "http://127.0.0.1:9222/json/list",
                        timeout=3
                    )
                )

                tab = next(
                    (t for t in tabs
                     if t.get("type") == "page"
                     and "open.spotify.com" in t.get("url", "")),
                    None
                )

                if not tab:
                    raise RuntimeError("Spotify browser tab not found")

                cdp_ws = websocket.create_connection(
                    tab["webSocketDebuggerUrl"],
                    timeout=3
                )
                cdp_ws.settimeout(5)
                print("Chromium WebSocket connected.", flush=True)

            cdp_request_id += 1
            request_id = cdp_request_id

            cdp_ws.send(json.dumps({
                "id": request_id,
                "method": "Runtime.evaluate",
                "params": {
                    "expression": expression,
                    "returnByValue": True
                }
            }))

            while True:
                response = json.loads(cdp_ws.recv())

                if response.get("id") != request_id:
                    continue

                if "error" in response:
                    raise RuntimeError(response["error"])

                result = response.get("result", {})

                if "exceptionDetails" in result:
                    raise RuntimeError(result["exceptionDetails"])

                return result.get("result", {}).get("value")

        except Exception:
            close_cdp_connection()
            raise


def spotify_command(action):
    tabs = json.load(
        urllib.request.urlopen(
            "http://127.0.0.1:9222/json/list", timeout=5
        )
    )

    tab = next(
        (t for t in tabs
         if t.get("type") == "page"
         and "open.spotify.com" in t.get("url", "")),
        None
    )

    if not tab:
        raise RuntimeError("Spotify browser tab not found")

    playlist_next = r"""
    (() => {
        const root = document.querySelector('[data-testid="rootlist"]')
            || document.querySelector('nav')
            || document;

        const anchors = [...root.querySelectorAll('a[href*="/playlist/"]')]
            .filter(a => a.getClientRects().length > 0);

        const items = [];
        const seen = new Set();

        for (const a of anchors) {
            const match = new URL(a.href).pathname.match(/\/playlist\/([^/]+)/);
            if (match && !seen.has(match[1])) {
                seen.add(match[1]);
                items.push({id: match[1], element: a,
                            name: (a.innerText || a.getAttribute('aria-label') || 'Playlist').trim()});
            }
        }

        if (!items.length) return 'NO_PLAYLISTS_FOUND';

        const current = location.pathname.match(/\/playlist\/([^/]+)/);
        let index = current
            ? items.findIndex(item => item.id === current[1])
            : -1;

        const nextIndex = index < 0 ? 0 : (index + 1) % items.length;
        items[nextIndex].element.click();

        return 'PLAYLIST: ' + items[nextIndex].name;
    })()
    """

    playlist_previous = r"""
    (() => {
        const root = document.querySelector('[data-testid="rootlist"]')
            || document.querySelector('nav')
            || document;

        const anchors = [...root.querySelectorAll('a[href*="/playlist/"]')]
            .filter(a => a.getClientRects().length > 0);

        const items = [];
        const seen = new Set();

        for (const a of anchors) {
            const match = new URL(a.href).pathname.match(/\/playlist\/([^/]+)/);
            if (match && !seen.has(match[1])) {
                seen.add(match[1]);
                items.push({id: match[1], element: a,
                            name: (a.innerText || a.getAttribute('aria-label') || 'Playlist').trim()});
            }
        }

        if (!items.length) return 'NO_PLAYLISTS_FOUND';

        const current = location.pathname.match(/\/playlist\/([^/]+)/);
        let index = current
            ? items.findIndex(item => item.id === current[1])
            : -1;

        const previousIndex = index < 0
            ? items.length - 1
            : (index - 1 + items.length) % items.length;

        items[previousIndex].element.click();

        return 'PLAYLIST: ' + items[previousIndex].name;
    })()
    """

    scripts = {
        "Next": """
            document.querySelector(
                '[data-testid="control-button-skip-forward"]'
            )?.click();
        """,
        "Previous": """
            document.querySelector(
                '[data-testid="control-button-skip-back"]'
            )?.click();
        """,
        "PlayPause": """
            document.querySelector(
                '[data-testid="control-button-playpause"]'
            )?.click();
        """,
        "Play": """
            (() => {
                const b = document.querySelector(
                    '[data-testid="control-button-playpause"]'
                );
                if (b && b.getAttribute('aria-label') === 'Play') b.click();
            })();
        """,
        "Pause": """
            (() => {
                const b = document.querySelector(
                    '[data-testid="control-button-playpause"]'
                );
                if (b && b.getAttribute('aria-label') === 'Pause') b.click();
            })();
        """,
        "NextPlaylist": playlist_next,
        "PreviousPlaylist": playlist_previous
    }

    value = execute_cdp(scripts[action])

    if value:
        print(value, flush=True)

    print("Spotify command:", action, flush=True)


def run_command(action):
    try:
        spotify_command(action)
    except Exception as error:
        print("Spotify command failed:", error, flush=True)


def delayed_single(action):
    pending[action] = None
    run_command(action)
    return False


def handle_track_button(action):
    if pending[action] is not None:
        GLib.source_remove(pending[action])
        pending[action] = None

        playlist_action = action + "Playlist"
        print("Double press detected:", playlist_action, flush=True)
        run_command(playlist_action)
    else:
        print("Waiting for possible second press:", action, flush=True)
        pending[action] = GLib.timeout_add(
            DOUBLE_PRESS_MS, delayed_single, action
        )


class SpotifyPlayer(dbus.service.Object):

    def __init__(self, bus):
        super().__init__(bus, PLAYER_PATH)

    def player_properties(self):
        return dbus.Dictionary({
            "PlaybackStatus": dbus.String("Paused"),
            "LoopStatus": dbus.String("None"),
            "Rate": dbus.Double(1.0),
            "Shuffle": dbus.Boolean(False),
            "Metadata": dbus.Dictionary({}, signature="sv"),
            "Volume": dbus.Double(1.0),
            "Position": dbus.Int64(0),
            "MinimumRate": dbus.Double(1.0),
            "MaximumRate": dbus.Double(1.0),
            "CanGoNext": dbus.Boolean(True),
            "CanGoPrevious": dbus.Boolean(True),
            "CanPlay": dbus.Boolean(True),
            "CanPause": dbus.Boolean(True),
            "CanSeek": dbus.Boolean(False),
            "CanControl": dbus.Boolean(True)
        }, signature="sv")

    def root_properties(self):
        return dbus.Dictionary({
            "Identity": dbus.String("Spotify Web Player"),
            "CanQuit": dbus.Boolean(False),
            "CanRaise": dbus.Boolean(False),
            "HasTrackList": dbus.Boolean(False),
            "SupportedUriSchemes": dbus.Array([], signature="s"),
            "SupportedMimeTypes": dbus.Array([], signature="s")
        }, signature="sv")

    @dbus.service.method(PLAYER_IFACE)
    def Next(self):
        handle_track_button("Next")

    @dbus.service.method(PLAYER_IFACE)
    def Previous(self):
        handle_track_button("Previous")

    @dbus.service.method(PLAYER_IFACE)
    def Play(self):
        run_command("Play")

    @dbus.service.method(PLAYER_IFACE)
    def Pause(self):
        run_command("Pause")

    @dbus.service.method(PLAYER_IFACE)
    def PlayPause(self):
        run_command("PlayPause")

    @dbus.service.method(PLAYER_IFACE)
    def Stop(self):
        run_command("Pause")

    @dbus.service.method(PLAYER_IFACE, in_signature="x")
    def Seek(self, offset):
        pass

    @dbus.service.method(PLAYER_IFACE, in_signature="ox")
    def SetPosition(self, track_id, position):
        pass

    @dbus.service.method(PLAYER_IFACE, in_signature="s")
    def OpenUri(self, uri):
        pass

    @dbus.service.method(PROPERTIES_IFACE, in_signature="ss",
                         out_signature="v")
    def Get(self, interface, name):
        properties = (
            self.root_properties()
            if interface == ROOT_IFACE
            else self.player_properties()
        )
        if name not in properties:
            raise dbus.exceptions.DBusException(
                "Unknown property: " + name
            )
        return properties[name]

    @dbus.service.method(PROPERTIES_IFACE, in_signature="s",
                         out_signature="a{sv}")
    def GetAll(self, interface):
        if interface == ROOT_IFACE:
            return self.root_properties()
        if interface == PLAYER_IFACE:
            return self.player_properties()
        return dbus.Dictionary({}, signature="sv")


def main():
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)

    bus = dbus.SystemBus()
    player = SpotifyPlayer(bus)

    media = dbus.Interface(
        bus.get_object(BLUEZ, ADAPTER),
        "org.bluez.Media1"
    )

    media.RegisterPlayer(
        dbus.ObjectPath(PLAYER_PATH),
        player.player_properties()
    )

    print("Spotify AVRCP bridge registered with BlueZ.")
    print("Single press: track control.")
    print("Double press: playlist control.")
    print("Waiting for car stereo button commands...", flush=True)

    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
