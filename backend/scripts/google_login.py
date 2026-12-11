"""One-time Google sign-in for Dory's calendar. Run from backend/: python scripts/google_login.py

Opens Google's own sign-in page in your browser; you log in there yourself. Dory never sees your
password. It asks only for permission to create calendar entries, and prints a refresh token to
paste into .env as GOOGLE_REFRESH_TOKEN. Needs GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET (an OAuth
client of type "Desktop app" from Google Cloud Console) in .env first.
"""

import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import config  # noqa: E402

SCOPE = "https://www.googleapis.com/auth/calendar.events"
PORT = 8765


class Catch(BaseHTTPRequestHandler):
    code = None

    def do_GET(self):
        Catch.code = parse_qs(urlsplit(self.path).query).get("code", [None])[0]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Done. You can close this tab and go back to the terminal.")

    def log_message(self, *args):
        pass


def main():
    client_id, secret = config.get("GOOGLE_CLIENT_ID"), config.get("GOOGLE_CLIENT_SECRET")
    if not client_id or not secret:
        raise SystemExit("Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env first.")
    redirect = f"http://localhost:{PORT}"
    webbrowser.open("https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
        "client_id": client_id, "redirect_uri": redirect, "response_type": "code",
        "scope": SCOPE, "access_type": "offline", "prompt": "consent"}))
    HTTPServer(("127.0.0.1", PORT), Catch).handle_request()
    if not Catch.code:
        raise SystemExit("No code came back.")
    response = httpx.post("https://oauth2.googleapis.com/token", data={
        "code": Catch.code, "client_id": client_id, "client_secret": secret,
        "redirect_uri": redirect, "grant_type": "authorization_code"})
    response.raise_for_status()
    print("Put this in .env:\nGOOGLE_REFRESH_TOKEN=" + response.json()["refresh_token"])


if __name__ == "__main__":
    main()
