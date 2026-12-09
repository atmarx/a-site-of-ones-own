"""The packages a host keeps plugins in, read the one way every tool reads them.

A host says which plugins it keeps outside the catalog in
/etc/research-web-hosting-kept.json.  For one it installs from a file, the
file is /etc/research-web-hosting-kept/SLUG.zip (see kept-plugins).

Three tools need the same answer about such a package and must never
differ on it, so the reading lives here:

  kept-plugins   whether a package can be used, and its print;
  fleet-update   which plugins come from a file, so that the night never
                 asks WordPress.org for a newer copy of one;
  house-check    what the package holds, file by file, so that a site's copy
                 can be compared with it.

A plugin that comes from a file has no connection with whatever
WordPress.org lists under the same name.  The name may be free there, and
anyone may take it.  So from the moment a file for a kept plugin is in the
folder, usable or not, the host treats that name as its own: nothing is
fetched for it by name, and nothing published under it is compared with it.

Root reads a package and never unpacks one.  Reading here means the list of
names, and, for the comparison, each entry's bytes into memory to be hashed
and dropped, inside the limits below.
"""

import hashlib
import json
import os
import re
import stat
import zipfile
from pathlib import Path

KEPT_FILE = Path("/etc/research-web-hosting-kept.json")
KEPT_FOLDER = Path("/etc/research-web-hosting-kept")
PLAIN_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}\Z")
PACKAGE_LIMIT = 20 * 1024 * 1024
UNPACKED_LIMIT = 100 * 1024 * 1024
ENTRY_LIMIT = 5000
# A plugin's header, read as WordPress and house-check read it: the first 8 KB of a file directly inside its folder.
PLUGIN_HEADER = re.compile(rb"^[ \t/*#@]*Plugin Name:[ \t]*\S", re.MULTILINE | re.IGNORECASE)
VERSION_HEADER = re.compile(rb"^[ \t/*#@]*Version:[ \t]*([^\r\n]*)", re.MULTILINE | re.IGNORECASE)
PLAIN_VERSION = re.compile(r"^[0-9A-Za-z][0-9A-Za-z.+_-]{0,40}\Z")


def kept(path=None):
    """{slug: reason} from the kept list, read as fleet-update reads it: a line that is not plain is left out."""
    try:
        data = json.loads(Path(path or KEPT_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    listed = data.get("plugins") if isinstance(data, dict) else None
    found = {}
    for slug, why in (listed.items() if isinstance(listed, dict) else ()):
        if isinstance(slug, str) and PLAIN_NAME.match(slug) and isinstance(why, str) and why.strip() \
                and len(why) <= 200 and not re.search(r"[\x00-\x1f<>]", why):
            found[slug] = why.strip()
    return found


def only_roots(status, owner=0):
    """Owned by root (or whoever `owner` is, for the tests) and changeable by nobody else."""
    return status.st_uid == owner and not status.st_mode & 0o022


def from_a_file(kept_file=None, folder=None):
    """The kept plugins that have something at SLUG.zip in the folder, whether or not it can be used.

    This is the list of names the host treats as its own.  A package that is
    refused still counts: the host meant the plugin to come from a file, and
    a mistake in the file's mode must not send the night to WordPress.org
    for a plugin of the same name.
    """
    folder = Path(folder or KEPT_FOLDER)
    return sorted(slug for slug in kept(kept_file) if os.path.lexists(folder / ("%s.zip" % slug)))


def _wrong(entries, slug):
    """Why these entries are not one plugin's folder, or None."""
    if not entries or len(entries) > ENTRY_LIMIT:
        return "it is empty, or holds more than %d entries" % ENTRY_LIMIT
    if sum(entry.file_size for entry in entries) > UNPACKED_LIMIT:
        return "it unpacks to more than %d MB" % (UNPACKED_LIMIT // 1024 // 1024)
    for entry in entries:
        parts = entry.filename.split("/")
        if entry.filename.startswith("/") or "\\" in entry.filename or ".." in parts or parts[0] != slug:
            return "not everything in it is inside one folder named %s" % slug
        if stat.S_ISLNK(entry.external_attr >> 16):
            return "it holds a link"
    if not any(re.match(r"^%s/[^/]+\.php\Z" % re.escape(slug), entry.filename) for entry in entries):
        return "there is no plugin file directly inside its %s folder" % slug
    return None


def _held(archive, entries, slug):
    """({path inside the plugin's folder: sha256}, the version its header states or None), or (None, why).

    What an entry says its size is is not believed: the bytes are counted as
    they are read, and the reading stops at the limit.
    """
    files, version, room = {}, None, UNPACKED_LIMIT
    for entry in sorted(entries, key=lambda entry: entry.filename):
        if entry.is_dir():
            continue
        relative = entry.filename[len(slug) + 1:]
        digest, head = hashlib.sha256(), b""
        try:
            with archive.open(entry) as content:
                for block in iter(lambda: content.read(1024 * 1024), b""):
                    room -= len(block)
                    if room < 0:
                        return None, "it unpacks to more than %d MB" % (UNPACKED_LIMIT // 1024 // 1024)
                    if len(head) < 8192:
                        head += block[:8192 - len(head)]
                    digest.update(block)
        except (zipfile.BadZipFile, OSError, ValueError, RuntimeError, NotImplementedError, EOFError):
            return None, "an entry in it could not be read"
        files[relative] = digest.hexdigest()
        if version is None and "/" not in relative and relative.endswith(".php") and PLUGIN_HEADER.search(head):
            stated = VERSION_HEADER.search(head)
            version = stated.group(1).decode("utf-8", "replace").strip() if stated else ""
    return files, (version if version and PLAIN_VERSION.match(version) else None)


def _read(slug, folder, owner, whole):
    """(path, print, files, version) of a package that can be used; (None, why not, None, None); no package is all None."""
    folder = Path(folder or KEPT_FOLDER)
    path = folder / ("%s.zip" % slug)
    nothing = (None, None, None, None)
    try:
        around = os.lstat(folder)
    except OSError:
        return nothing
    if not stat.S_ISDIR(around.st_mode) or not only_roots(around, owner):
        return None, "the folder %s is not an ordinary folder that only root can change" % folder, None, None
    try:
        handle = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return nothing
    except OSError:
        return None, "it is a link, or cannot be opened", None, None
    files = version = None
    try:
        status = os.fstat(handle)
        if not stat.S_ISREG(status.st_mode):
            return None, "it is not an ordinary file", None, None
        if not only_roots(status, owner):
            return None, "it is not root's, or someone other than root can change it", None, None
        if not status.st_mode & 0o004 or not around.st_mode & 0o005 == 0o005:
            return None, "a site's account could not read it (the file wants mode 0644 and the folder 0755)", None, None
        if status.st_size > PACKAGE_LIMIT:
            return None, "it is larger than %d MB" % (PACKAGE_LIMIT // 1024 // 1024), None, None
        with os.fdopen(os.dup(handle), "rb") as package:
            digest = hashlib.sha256()
            for block in iter(lambda: package.read(1024 * 1024), b""):
                digest.update(block)
            package.seek(0)
            try:
                with zipfile.ZipFile(package) as archive:
                    entries = archive.infolist()
                    why = _wrong(entries, slug)
                    if why:
                        return None, why, None, None
                    if whole:
                        files, version = _held(archive, entries, slug)
                        if files is None:
                            return None, version, None, None
            except (zipfile.BadZipFile, OSError, ValueError):
                return None, "it is not a zip", None, None
    finally:
        os.close(handle)
    return str(path), digest.hexdigest(), files, version


def judged(slug, folder=None, owner=0):
    """(path, print) of a package that can be used, or (None, why not).  No package at all is (None, None)."""
    return _read(slug, folder, owner, False)[:2]


def release(slug, folder=None, owner=0):
    """What a usable package holds: {"print", "version", "files": {path: sha256}}.  Otherwise {"why": ...}, or None for no package.

    The version is the one the plugin's own header states, or None if it
    states none that is plain.  The paths are as they will lie inside the
    plugin's folder on a site.
    """
    path, said, files, version = _read(slug, folder, owner, True)
    if path is None:
        return {"why": said} if said else None
    return {"print": said, "version": version, "files": files}
