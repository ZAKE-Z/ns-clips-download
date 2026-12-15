"""Nintendo Switch 2 media adapter. Requires a separately installed nxapi CLI."""

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import subprocess
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

STATE = Path(os.getenv("CONFIG_DIR", "/var/lib/nintendo-album"))
RUNTIME = Path(os.getenv("NINTENDO_RUNTIME", str(STATE / "runtime")))
NX = [os.getenv("NINTENDO_NODE") or shutil.which("node") or "/usr/local/bin/node",
      os.getenv("NINTENDO_NXAPI_JS") or str(
          Path(__file__).resolve().with_name("node_modules") / "nxapi/bin/nxapi.js")]
PROXY = os.getenv("PROXY", "").strip()
LOGIN = {}


class TestError(Exception):
    __test__ = False


class NeedLogin(TestError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


class HttpsRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not media_address(newurl):
            raise TestError("CDN returned a non-HTTPS redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def opener(*, media=False):
    return build_opener(ProxyHandler({"http": PROXY, "https": PROXY} if PROXY else {}),
                        HttpsRedirect() if media else NoRedirect())


def media_address(url):
    if not isinstance(url, str):
        return None
    try:
        p = urlsplit(url)
        return url if p.scheme == "https" and p.hostname and not p.username and not p.password else None
    except ValueError:
        return None


def signed_url(url, _headers):
    return media_address(url)


def media_extension(head, kind):
    if kind == 2 and len(head) >= 16 and head[4:8] == b"ftyp":
        return "mp4"
    if kind == 2 and head.startswith(b"\x1a\x45\xdf\xa3") and b"webm" in head:
        return "webm"
    if kind == 1:
        if head.startswith(b"\xff\xd8\xff"):
            return "jpg"
        if head.startswith(b"\x89PNG\r\n\x1a\n"):
            return "png"
        if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
            return "webp"
    raise TestError("Unexpected Nintendo media format")


def env():
    try:
        RUNTIME.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    env = dict(HOME=str(RUNTIME), XDG_STATE_HOME=str(RUNTIME),
               PATH="/usr/local/bin:/usr/bin:/bin",
               LANG="C.UTF-8", NXAPI_SKIP_UPDATE_CHECK="1", NXAPI_DEBUG_FILE="0",
               NXAPI_USER_AGENT="NintendoAlbumNAS/0.1")
    if PROXY:
        env.update(HTTP_PROXY=PROXY, HTTPS_PROXY=PROXY)
    return env


def session():
    path = STATE / "nxapi"
    if not path.is_dir():
        raise NeedLogin("未登录")
    return path


def stamp(value):
    return dt.datetime.fromtimestamp(int(value), dt.timezone.utc)


def safe_game(value):
    result = re.sub(r'[\x00-\x1f\x7f/\\]', "_", str(value or "")).strip(". ")
    result = result.encode()[:160].decode(errors="ignore").strip(". ")
    return result or "Nintendo Switch 2"


def rows(items):
    for item in items[:100]:
        if not isinstance(item, dict) or item.get("type") not in ("image", "video"):
            continue
        ident = item.get("id")
        if not isinstance(ident, (str, int)) or not str(ident):
            continue
        content = media_address(item.get("contentUri"))
        thumb = media_address(item.get("thumbnailUri"))
        game = safe_game(item.get("appName"))
        try:
            when = stamp(item["capturedAt"])
            uploaded = stamp(item.get("uploadedAt") or item["capturedAt"]).isoformat()
            captured = when.strftime("%Y%m%d%H%M%S")
        except (ValueError, TypeError, KeyError, OSError, OverflowError):
            uploaded, captured = None, None
        # Nintendo's media rows do not expose the console's original filename.
        # Preserve a game + UTC capture time label; use a stable suffix for uniqueness.
        suffix = hashlib.sha256(str(ident).encode()).hexdigest()[:12]
        label = f"{game}_{suffix}_{captured}" if captured else f"{game}_{suffix}"
        yield ({
            "id": "nintendo:" + str(ident), "title": label, "sceTitleName": game,
            "ugcType": 1 if item["type"] == "image" else 2,
            "downloadUrl": content, "smallPreviewImage": thumb, "largePreviewImage": thumb,
            "screenshotUrl": content if item["type"] == "image" else None,
            "uploadDate": uploaded, "cloudStatus": "active" if content else "error",
            "fileType": None,
        }, None)


def gallery(path):
    try:
        out = subprocess.run(NX + ["nso", "album", "--json", "--data-path", str(path)],
                             stdin=subprocess.DEVNULL, capture_output=True, env=env(), timeout=85)
    except subprocess.TimeoutExpired:
        raise TestError("Nintendo cloud album request timed out") from None
    except OSError:
        raise TestError("nxapi is not installed or could not be started") from None
    if out.returncode:
        raise TestError("Nintendo album request failed. Check connectivity or authorize again.")
    try:
        items = json.loads(out.stdout)["media"]
        if not isinstance(items, list):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise TestError("Unexpected Nintendo album response") from None
    yield from rows(items)


def terminate(process):
    if process.poll() is None:
        process.kill()
    process.communicate()


def cancel():
    if LOGIN:
        terminate(LOGIN["process"])
        shutil.rmtree(LOGIN["dir"], ignore_errors=True)
        LOGIN.clear()


def pending(owner):
    if LOGIN and time.monotonic() > LOGIN["deadline"]:
        cancel()
    return LOGIN.get("url") if LOGIN.get("owner") == owner else None


def start(owner):
    cancel()
    path = Path(tempfile.mkdtemp(prefix=".login-", dir=STATE))
    process = None
    try:
        process = subprocess.Popen(NX + ["nso", "auth", "--select", "--data-path", str(path)],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, env=env())
        limit = time.monotonic() + 12
        buf = b""
        while len(buf) < 8192 and time.monotonic() < limit:
            if not select.select([process.stdout], [], [], max(0, limit - time.monotonic()))[0]:
                break
            block = os.read(process.stdout.fileno(), 4096)
            if not block:
                break
            buf += block
            for line in buf.splitlines(keepends=True):
                if not line.endswith(b"\n"):
                    continue
                url = line.strip().decode(errors="replace")
                p = urlsplit(url)
                if p.scheme == "https" and p.netloc == "accounts.nintendo.com":
                    LOGIN.update(url=url, process=process, dir=path, deadline=time.monotonic() + 600, owner=owner)
                    return
    except (OSError, ValueError):
        pass
    if process:
        terminate(process)
    shutil.rmtree(path, ignore_errors=True)
    raise TestError("Could not generate the Nintendo login link")


def complete(owner, value):
    if not pending(owner):
        raise TestError("Login link expired or belongs to another browser")
    try:
        p = urlsplit(value)
        valid = (p.scheme, p.netloc) == ("npf71b963c1b7b6d119", "auth") and p.fragment
    except ValueError:
        valid = False
    if not valid or any(not 33 <= ord(c) <= 126 for c in value):
        raise TestError("Paste the complete Nintendo callback link")
    data = dict(LOGIN)
    LOGIN.clear()
    try:
        proc = data["process"]
        proc.communicate((value + "\n").encode(), timeout=70)
        if proc.returncode:
            raise TestError("Nintendo sign-in failed. Start a new authorization.")
        list(gallery(data["dir"]))
        current, old = STATE / "nxapi", STATE / ".nxapi-old"
        if old.exists():
            shutil.rmtree(old)
        if current.exists():
            current.rename(old)
        try:
            data["dir"].rename(current)
        except OSError:
            if old.exists():
                old.rename(current)
            raise
        shutil.rmtree(old, ignore_errors=True)
    except subprocess.TimeoutExpired:
        terminate(data["process"])
        raise TestError("Nintendo login timed out") from None
    finally:
        shutil.rmtree(data["dir"], ignore_errors=True)
