"""Digest the complete local CT2 directory without loading its weights."""

from hashlib import sha256


def digest(path):
    hashed = sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):
        hashed.update(file.relative_to(path).as_posix().encode() + b"\0")
        with file.open("rb") as stream:
            hashed.update(sha256_stream(stream))
    return hashed.hexdigest()


def sha256_stream(file):
    h = sha256()
    for chunk in iter(lambda: file.read(1024 * 1024), b""):
        h.update(chunk)
    return h.digest()
