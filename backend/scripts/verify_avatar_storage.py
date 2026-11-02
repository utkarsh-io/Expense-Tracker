from urllib.request import urlopen
from uuid import uuid4

from app.storage.avatars import get_avatar_storage

content = b"\x89PNG\r\n\x1a\nExpense Tracker avatar storage verification"
key = f"verification/avatar-storage-{uuid4().hex}.png"
storage = get_avatar_storage()

try:
    storage.upload(key, content, "image/png")
    with urlopen(storage.signed_url(key), timeout=30) as response:  # noqa: S310
        downloaded = response.read()
    if downloaded != content:
        raise RuntimeError("Downloaded avatar verification bytes did not match.")
    print("Avatar storage upload, signed download, and byte comparison passed.")
finally:
    storage.delete(key)
    print("Avatar storage verification object was deleted.")
