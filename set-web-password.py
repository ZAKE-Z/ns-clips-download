"""Initialize or replace the dashboard password from the server console."""
import getpass
import hashlib
import json
import os
from pathlib import Path
import pwd
import tempfile

state = Path("/var/lib/nintendo-album")
account = pwd.getpwnam("nintendo-album")
password = getpass.getpass("New Nintendo dashboard password: ")
if (os.geteuid() != 0 or len(password) < 12 or len(password.encode()) > 256
        or any(ord(c) < 32 or ord(c) == 127 for c in password)
        or password != getpass.getpass("Confirm password: ")):
    raise SystemExit("Run as root; enter matching passwords of 12 characters or more.")
salt = os.urandom(32)
key = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)
with tempfile.NamedTemporaryFile(dir=state, delete=False) as f:
    f.write(json.dumps(dict(user="admin", salt=salt.hex(), key=key.hex())).encode())
    f.flush()
    os.fsync(f.fileno())
    os.fchown(f.fileno(), account.pw_uid, account.pw_gid)
    os.replace(f.name, state / "admin-verifier.json")
print("Password saved. Restart the service if this is the first LAN setup.")
