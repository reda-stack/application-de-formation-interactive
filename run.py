import sys
import threading
import time
import webbrowser
from urllib.request import urlopen
from app import create_app

app = create_app()
HOME = "http://127.0.0.1:5000/"


def available():
    try:
        with urlopen(HOME, timeout=1) as response:
            return b"PyForma" in response.read(1024)
    except OSError:
        return False


def open_when_ready():
    for _ in range(40):
        if available():
            webbrowser.open(HOME)
            return
        time.sleep(.3)


if __name__ == "__main__":
    from waitress import serve
    if "--ouvrir" in sys.argv:
        if available():
            webbrowser.open(HOME)
            sys.exit(0)
        threading.Thread(target=open_when_ready, daemon=True).start()
    print("PyForma - http://127.0.0.1:5000/ (Ctrl+C pour arrêter)", flush=True)
    serve(app, host="127.0.0.1", port=5000, threads=4)
