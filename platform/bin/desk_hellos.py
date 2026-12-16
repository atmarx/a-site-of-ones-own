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
import json
import os
from pathlib import Path

import site_access

LOG = Path("/var/log/research-web-hosting/hellos.log")
MOMENT_LENGTH = 20
# Read back at most this much: the record is small, and a file that is not is not read as if it were.
LARGEST = 16 * 1024 * 1024


def _moment(now):
    return now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hear(by, said, now, path=None):
    """Write down one hello, with root's own time.  Returns the address it was for, or "" if it named nobody."""
    path = Path(path) if path else LOG
    address = site_access.person(by) or ""
    said = said if isinstance(said, str) and len(said) == MOMENT_LENGTH and said.isascii() and said.isprintable() else ""
    line = json.dumps({"heard": _moment(now), "by": address, "said": said}, sort_keys=True)
    path.parent.mkdir(mode=0o750, exist_ok=True)
    # Opened for adding to and nothing else, never following a link, and root's alone from the first byte.
    descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(descriptor, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    return address


def heard(path=None):
    """{address: when root first heard a hello for them}.  No file is nobody.  A line that cannot be read is passed over."""
    path = Path(path) if path else LOG
    first = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle.read(LARGEST).splitlines():
                try:
                    one = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(one, dict):
                    continue
                address, when = site_access.person(one.get("by")), one.get("heard")
                if address and isinstance(when, str) and len(when) == MOMENT_LENGTH and (address not in first or when < first[address]):
                    first[address] = when
    except FileNotFoundError:
        return {}
    return first


def since(day, path=None):
    """Everyone root first heard of on or after a day: [(address, when)], the earliest first.  For after a break-in."""
    return sorted(((address, when) for address, when in heard(path).items() if when[:10] >= day), key=lambda one: (one[1], one[0]))
