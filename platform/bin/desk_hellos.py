"""Root's own record of every first sign-in the desk has told it about.

When somebody signs in to the desk for the first time, the desk gives them
a reader's account and tells the host ("hello"), so that their page is cut
at once.  The desk's list of accounts is the desk's: a desk that has been
broken into can add a line to it.  So the host also writes each hello down
as it arrives, in a file of its own, with its own clock:

    {"heard": "2026-12-15T09:00:02Z", "by": "pat@example.edu", "said": "2026-12-15T09:00:00Z"}

"heard" is when root read it; "said" is the desk's word for when it
happened, kept as that and trusted for nothing.  A hello that names nobody
is written down too, with an empty "by".

Nothing else of the desk's goes in, and neither of its two can be long: the
address is one of at most 254 characters or it is left empty, and the time
is kept only if it reads as a time, and is otherwise the words "not a
time".  So the file grows by a known amount for each hello, however the
desk words them.  A run that took as many requests as a run takes leaves a
line of its own, with how many of them were hellos:

    {"heard": "2026-12-15T09:00:02Z", "full": 20, "hellos": 17}

The morning report says so: a desk reporting new people by the run is a
sign, not noise.

The file is rotated monthly and kept (host-prepare writes the rule), never
emptied: a record an intruder can fill until it rolls over has stopped
being one.  The older months are read back with the newest.

It is only ever added to.  "Has this person signed in?" is then "did root
hear a hello for them, and when?".  A forged account still costs a forged
hello, and that is here with its time; after a break-in, everyone first
heard of since the day it began can be listed for a person to look at.

This is not proof that anyone signed in.  The desk said so, and the host
believes the desk about who is asking.  It is a record of what the desk
said and when, which the desk cannot afterwards change.

Root's alone: it names people, with the day each first came.
"""

import datetime
import gzip
import json
import os
import stat
from pathlib import Path

import site_access

LOG = Path("/var/log/research-web-hosting/hellos.log")
MOMENT_LENGTH = 20
MOMENT = "%Y-%m-%dT%H:%M:%SZ"
NOT_A_TIME = "not a time"
# The current file and the months logrotate kept: more files than this are not all read.
FILES_READ = 40
# Read back at most this much: the record is small, and a file that is not is not read as if it were.
LARGEST = 16 * 1024 * 1024


def _moment(now):
    return now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _a_time(said):
    """The desk's word for when, if it reads as a time; otherwise the same few words whatever it sent."""
    if isinstance(said, str) and len(said) == MOMENT_LENGTH and said.isascii():
        try:
            datetime.datetime.strptime(said, MOMENT)
            return said
        except ValueError:
            pass
    return NOT_A_TIME


def _add(line, path):
    path.parent.mkdir(mode=0o750, exist_ok=True)
    # Opened for adding to and nothing else, never following a link, and root's alone from the first byte.
    descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(descriptor, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def hear(by, said, now, path=None):
    """Write down one hello, with root's own time.  Returns the address it was for, or "" if it named nobody."""
    path = Path(path) if path else LOG
    address = site_access.person(by) or ""
    _add(json.dumps({"heard": _moment(now), "by": address, "said": _a_time(said)}, sort_keys=True), path)
    return address


def full(taken, hellos, now, path=None):
    """Write down that a run took as many requests as a run takes, and how many of them were hellos."""
    _add(json.dumps({"heard": _moment(now), "full": int(taken), "hellos": int(hellos)}, sort_keys=True), Path(path) if path else LOG)


def _lines(path):
    """Every line of the record: the file itself and the months kept beside it, compressed or not."""
    found = []
    try:
        beside = sorted(one for one in os.listdir(path.parent) if one == path.name or one.startswith(path.name + ".") or one.startswith(path.name + "-"))
    except OSError:
        return found
    for name in beside[:FILES_READ]:
        whole = path.parent / name
        try:
            if not stat.S_ISREG(os.lstat(whole).st_mode):
                continue
            opener = gzip.open if name.endswith(".gz") else open
            with opener(whole, "rt", encoding="utf-8", errors="replace") as handle:
                found += handle.read(LARGEST).splitlines()
        except (OSError, EOFError):
            continue
    return found


def heard(path=None):
    """{address: when root first heard a hello for them}.  No file is nobody.  A line that cannot be read is passed over."""
    path = Path(path) if path else LOG
    first = {}
    for line in _lines(path):
        try:
            one = json.loads(line)
        except ValueError:
            continue
        if not isinstance(one, dict):
            continue
        address, when = site_access.person(one.get("by")), one.get("heard")
        if address and isinstance(when, str) and len(when) == MOMENT_LENGTH and (address not in first or when < first[address]):
            first[address] = when
    return first


def crowded(now, path=None, hours=24):
    """(runs that were full, hellos root heard) in the hours before now.  For the morning report."""
    path = Path(path) if path else LOG
    earliest = _moment(now - datetime.timedelta(hours=hours))
    runs = hellos = 0
    for line in _lines(path):
        try:
            one = json.loads(line)
        except ValueError:
            continue
        if not isinstance(one, dict) or not isinstance(one.get("heard"), str) or len(one["heard"]) != MOMENT_LENGTH or one["heard"] < earliest:
            continue
        if "full" in one:
            runs += 1
        elif "by" in one:
            hellos += 1
    return runs, hellos


def since(day, path=None):
    """Everyone root first heard of on or after a day: [(address, when)], the earliest first.  For after a break-in."""
    return sorted(((address, when) for address, when in heard(path).items() if when[:10] >= day), key=lambda one: (one[1], one[0]))
