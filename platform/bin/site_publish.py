"""A site built from files, published by the host fetching it.

A group builds its site somewhere of its own (a pipeline, a laptop) and
leaves the finished site as one zip archive at an https address.  The host
fetches that archive and puts its files in the site's folder.  Nothing has
to be let in to the host for this: no key, no account to sign in to, no
port.  The host asks; the group's server answers.

This file holds the rules, with nothing in it that touches the network or a
site.  The command beside it (site-publish) does those.

Three things are not trusted, and each is held separately:

  - The address.  It is typed by a person, and a redirect can change it.
    Only https, only a name, only port 443, and only where every address
    the name resolves to is a public one: the host must not be made to
    fetch from itself, from the campus network behind it, or from a cloud's
    own metadata service.  The connection is then made to the address that
    was checked, not to whatever the name says a moment later.

  - The archive.  It is read before anything is written: how many files,
    how large they say they are, what they are called.  A link, a name
    that climbs out of its folder, an absolute name or an encrypted entry
    refuses the whole archive.  Nothing is unpacked by a general-purpose
    tool that would follow such things.

  - The site's own folder.  The site's account owns it and can make any
    part of it a link to somewhere else.  So root never writes there.  The
    unpacking is done by a process running as the site's own account,
    which can reach nothing that account could not reach already, and
    which the site's disk limit applies to.

    {
      "sites": {
        "handbook.chem.example.edu": {
          "from": "https://builds.example.edu/handbook/site.zip",
          "etag": "\"5f2c\"", "sha256": "...", "published": "2026-12-08T11:00:00Z",
          "tried": "2026-12-08T11:15:00Z", "said": "nothing new"
        }
      }
    }
"""

import contextlib
import fcntl
import ipaddress
import json
import os
import re
import stat
import zipfile
from urllib.parse import urlsplit

import site_access

PUBLISH_FILE = "/etc/research-web-hosting-publish.json"
ARCHIVE_LIMIT = 200 * 1024 * 1024
UNPACKED_LIMIT = 1024 * 1024 * 1024
ENTRY_LIMIT = 20000
URL_LIMIT = 500
HOPS = 4
SITES_LIMIT = 2000
_HOST = re.compile(r"\A(?=.{1,253}\Z)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}\Z")
_PATH = re.compile(r"\A/[A-Za-z0-9._~!$&'()*+,;=:@%/-]*\Z")
_QUERY = re.compile(r"\A[A-Za-z0-9._~!$&'()*+,;=:@%/?-]*\Z")
_ETAG = re.compile(r'\A(W/)?"[\x21\x23-\x7e]{0,200}"\Z')
_SHA = re.compile(r"\A[0-9a-f]{64}\Z")
_MOMENT = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")


class Refused(Exception):
    """An address or an archive the rules do not allow.  The message is a sentence for a person."""


class Unreadable(Exception):
    """The record is there and cannot be trusted whole."""


def address(url):
    """(host, path and query) of an address the host will fetch from; raises Refused saying why not."""
    if not isinstance(url, str) or not url or len(url) > URL_LIMIT or url != url.strip() or any(ord(c) < 33 or ord(c) > 126 for c in url):
        raise Refused("An address is one line of plain characters, up to %d of them." % URL_LIMIT)
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise Refused("That is not an address the host can read.") from None
    if parts.scheme != "https":
        raise Refused("Only an https address: the files are checked as coming from the server they were asked of.")
    if parts.username is not None or parts.password is not None:
        raise Refused("An address with a name or a password in it is not taken: it would be kept, and shown, as written.")
    if port not in (None, 443):
        raise Refused("Only the ordinary https port.")
    host = (parts.hostname or "").lower()
    if not _HOST.match(host):
        raise Refused("The address names its server by name, not by number: %s is not a name the host will ask." % (host or "that"))
    if parts.fragment:
        raise Refused("An address with a # part is not taken.")
    path = parts.path or "/"
    if not _PATH.match(path) or not _QUERY.match(parts.query):
        raise Refused("The address has characters in it the host will not send.")
    return host, path + ("?" + parts.query if parts.query else "")


def public(addresses):
    """The addresses a name resolved to, IPv4 first, if every one is a public address; raises Refused otherwise.

    Every one, not any one: a name that answers with a public address and a
    private one could be asked twice and give the other the second time.
    """
    checked = []
    for text in addresses:
        try:
            one = ipaddress.ip_address(text)
        except ValueError:
            raise Refused("The server's name resolved to something that is not an address.") from None
        mapped = getattr(one, "ipv4_mapped", None)
        if mapped is not None:
            one = mapped
        if not one.is_global or one.is_multicast:
            raise Refused("The server's name resolves to %s, which is not a public address.  The host fetches only from "
                          "the public internet, never from itself or from the network behind it." % one)
        checked.append(one)
    if not checked:
        raise Refused("The server's name did not resolve to any address.")
    return [str(one) for one in sorted(set(checked), key=lambda one: (one.version, int(one)))]


def etag(value):
    """A stored or received entity tag if it is one the host will send back, else ""."""
    return value if isinstance(value, str) and _ETAG.match(value) else ""


def inspect(handle, archive_limit=ARCHIVE_LIMIT, unpacked_limit=UNPACKED_LIMIT, entry_limit=ENTRY_LIMIT):
    """Read a zip archive's list of contents and decide what would be written.  Nothing is unpacked.

    Returns {"files": [[name in the archive, place in the site, declared size], ...], "bytes": n, "left_out": n}.
    Raises Refused, saying why, if any entry is one the host will not unpack.
    """
    try:
        archive = zipfile.ZipFile(handle)
        entries = archive.infolist()
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, ValueError, NotImplementedError):
        raise Refused("What came back is not a zip archive.  Publish the built site as one .zip file.") from None
    if len(entries) > entry_limit:
        raise Refused("The archive has more than %d entries." % entry_limit)
    files, total = [], 0
    for entry in entries:
        name = entry.filename
        mode = entry.external_attr >> 16
        if entry.flag_bits & 0x1:
            raise Refused("The archive has an encrypted entry.  The host unpacks only what it can read.")
        if stat.S_ISLNK(mode):
            raise Refused("The archive contains a link (%s).  A published site is files and folders only." % _shown(name))
        if entry.is_dir():
            continue
        if not name or name.startswith("/") or "\\" in name or any(ord(c) < 32 or ord(c) == 127 for c in name):
            raise Refused("The archive has an entry with a name the host will not write: %s." % _shown(name))
        parts = name.split("/")
        if any(part in ("", ".", "..") for part in parts) or re.match(r"\A[A-Za-z]:", parts[0]):
            raise Refused("The archive has an entry that points outside its own folder: %s." % _shown(name))
        try:
            too_long = len(name.encode("utf-8")) > 1000 or any(len(part.encode("utf-8")) > 255 for part in parts)
        except UnicodeEncodeError:
            raise Refused("The archive has an entry with a name that is not text.") from None
        if too_long:
            raise Refused("The archive has an entry with a name too long to write.")
        if mode and not (stat.S_ISREG(mode) or stat.S_IFMT(mode) == 0):
            raise Refused("The archive has an entry that is not a file or a folder: %s." % _shown(name))
        total += entry.file_size
        if total > unpacked_limit:
            raise Refused("Unpacked, the archive is larger than %d MB." % (unpacked_limit // (1024 * 1024)))
        files.append((name, parts, entry.file_size))
    # What a Mac adds to every archive it makes is nobody's site.
    files = [one for one in files if one[1][0] != "__MACOSX"]
    # A build is usually zipped as one folder (site/, public/, _site/).  Its contents are the site.
    tops = {one[1][0] for one in files}
    if files and len(tops) == 1 and all(len(one[1]) > 1 for one in files):
        files = [(name, parts[1:], size) for name, parts, size in files]
    kept, left_out, seen = [], 0, set()
    for name, parts, size in files:
        # Nothing whose name begins with a dot is ever served here, so none is written.
        if any(part.startswith(".") for part in parts):
            left_out += 1
            continue
        place = "/".join(parts)
        if place.lower() in seen:
            raise Refused("The archive has two entries for the same place: %s." % _shown(place))
        seen.add(place.lower())
        kept.append([name, place, size])
    for name, place, size in kept:
        above = place.lower().rsplit("/", 1)[0] if "/" in place else None
        while above is not None:
            if above in seen:
                raise Refused("The archive has a file where it also has a folder: %s." % _shown(above))
            above = above.rsplit("/", 1)[0] if "/" in above else None
    if "index.html" not in {place for _, place, _ in kept}:
        raise Refused("The archive has no index.html at its top.  Publish the folder your generator builds "
                      "(often called site, public or _site), with its front page in it.")
    return {"files": kept, "bytes": sum(size for _, _, size in kept), "left_out": left_out}


def _shown(name):
    """A name from an archive, safe to put in a sentence."""
    return "".join(c if 32 < ord(c) < 127 else "?" for c in str(name))[:80] or "(no name)"


# Run as the site's own account, with the archive open on a descriptor it was handed and the plan on its
# standard input.  It enters the site's folder itself, as that account, and works only inside it.  The new files are unpacked beside
# the old ones under a name the web server never serves, and only then put in their place, so a visitor
# sees the old site or the new one.  The site before this one is kept once, in a folder nothing serves.
UNPACK = r'''
import json, os, shutil, sys, zipfile
plan = json.load(sys.stdin)
try:
    os.chdir(plan["root"])
except OSError:
    print("the site's folder could not be entered", file=sys.stderr)
    sys.exit(1)
stamp = plan["stamp"]
incoming, previous = ".incoming-" + stamp, ".previous-" + stamp
os.umask(0o022)
def fail(why):
    shutil.rmtree(incoming, ignore_errors=True)
    print(why, file=sys.stderr)
    sys.exit(1)
try:
    os.mkdir(incoming, 0o755)
except OSError as problem:
    print("the site's folder would not take a new folder (%s)" % type(problem).__name__, file=sys.stderr)
    sys.exit(1)
written = 0
try:
    with zipfile.ZipFile(os.fdopen(int(plan["descriptor"]), "rb")) as archive:
        for name, place, size in plan["files"]:
            target = os.path.join(incoming, *place.split("/"))
            os.makedirs(os.path.dirname(target), mode=0o755, exist_ok=True)
            left = size
            with archive.open(name) as source, open(target, "xb") as out:
                while True:
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    left -= len(block)
                    if left < 0:
                        fail("an entry was larger than the archive said it was")
                    out.write(block)
            written += size
except OSError as problem:
    fail("the site's folder would not take the files (%s): is the site at its disk limit?" % (problem.strerror or type(problem).__name__))
except (zipfile.BadZipFile, RuntimeError, ValueError, KeyError, EOFError) as problem:
    fail("the archive could not be unpacked (%s)" % type(problem).__name__)
try:
    os.mkdir(previous, 0o700)
    for name in sorted(os.listdir(".")):
        if not name.startswith("."):
            os.rename(name, os.path.join(previous, name))
    for name in sorted(os.listdir(incoming)):
        os.rename(os.path.join(incoming, name), name)
    os.rmdir(incoming)
except OSError as problem:
    print("the new files could not all be put in place (%s); the site may be part old and part new" % type(problem).__name__, file=sys.stderr)
    sys.exit(2)
for name in os.listdir("."):
    if (name.startswith(".previous-") or name.startswith(".incoming-")) and name != previous and not os.path.islink(name):
        shutil.rmtree(name, ignore_errors=True)
print(json.dumps({"files": len(plan["files"]), "bytes": written}))
'''


def empty():
    return {"sites": {}}


def _moment(value):
    return value if isinstance(value, str) and _MOMENT.match(value) else ""


def tidy(raw):
    data, dropped = empty(), []
    if not isinstance(raw, dict) or not isinstance(raw.get("sites", {}), dict):
        return data, ["the file does not hold sites"]
    for domain, entry in raw.get("sites", {}).items():
        try:
            if not isinstance(domain, str) or not site_access.DOMAIN.match(domain) or not isinstance(entry, dict):
                raise Refused("")
            address(entry.get("from"))
        except Refused:
            dropped.append("an entry could not be read")
            continue
        said = entry.get("said")
        data["sites"][domain] = {
            "from": entry["from"], "etag": etag(entry.get("etag")),
            "sha256": entry.get("sha256") if isinstance(entry.get("sha256"), str) and _SHA.match(entry.get("sha256")) else "",
            "published": _moment(entry.get("published")), "tried": _moment(entry.get("tried")),
            "said": " ".join(said.split())[:300] if isinstance(said, str) else "",
        }
    return data, dropped


def load(path=PUBLISH_FILE):
    try:
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
    except FileNotFoundError:
        return empty(), []
    except (OSError, ValueError, RecursionError) as problem:
        raise Unreadable("The record of where sites publish from (%s) is there and cannot be read (%s).  Nothing was changed."
                         % (path, type(problem).__name__)) from None
    return tidy(raw)


def save(data, path=PUBLISH_FILE):
    temporary = "%s.new" % path
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


@contextlib.contextmanager
def changing(path=PUBLISH_FILE):
    """Change the record under one lock, from reading to writing.  A record not read whole is never written over."""
    descriptor = os.open("%s.lock" % path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        data, dropped = load(path)
        if dropped:
            raise Unreadable("The record of where sites publish from (%s) has %d entr(ies) that could not be read.  Nothing "
                             "was changed.  Repair the file by hand, keeping a copy of it as it is first." % (path, len(dropped)))
        before = json.dumps(data, sort_keys=True)
        yield data
        if json.dumps(data, sort_keys=True) != before:
            save(data, path)
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def name_address(data, domain, url):
    """Say where a site publishes from.  Returns a sentence."""
    if not isinstance(domain, str) or not site_access.DOMAIN.match(domain):
        raise Refused("That is not a site's address.")
    address(url)
    if domain not in data["sites"] and len(data["sites"]) >= SITES_LIMIT:
        raise Refused("%d sites publish this way already, which is the limit." % SITES_LIMIT)
    was = data["sites"].get(domain, {}).get("from")
    # A new address starts afresh: what the old one last sent says nothing about this one.
    data["sites"][domain] = {"from": url, "etag": "", "sha256": "", "published": "", "tried": "", "said": ""} \
        if was != url else data["sites"][domain]
    return "%s publishes from %s." % (domain, url) if was != url else "%s already publishes from that address." % domain


def forget(data, domain):
    return bool(data["sites"].pop(domain, None))


def renamed(data, old, new):
    if old in data["sites"] and new not in data["sites"] and site_access.DOMAIN.match(new or ""):
        data["sites"][new] = data["sites"].pop(old)
        return True
    return False
