"""Sites this host lists and does not hold: a group's site that lives somewhere else, in the directory beside ours.

A research group whose site is hosted elsewhere belongs in the institution's
directory as much as one hosted here.  A listing is that and no more: an
address, a name, one line, the unit it sits under, and the person at the
institution whose it is.

    {
      "next": 3,
      "listings": [
        {"id": "L1", "address": "https://sediments.example.org/", "name": "Coastal Sediments Group",
         "line": "How estuaries move sand.", "unit": "geo", "owner": "pat@example.edu",
         "at": "2026-12-12T09:00:00Z", "by": "webteam@example.edu", "ref": "HELP-20417"}
      ]
    }

A listing is the one place where a person types something that the
institution's own directory then prints as a link.  So:

  - A person on the hosting team puts it there (site-listings), having read
    what was asked for and looked at the address.  Nothing here adds one on
    anybody's say-so but theirs.
  - The address is https, at a name, and nothing else: no address in
    numbers, no port, no name-and-password, no question mark and nothing
    after one.  What is refused is refused with a sentence.
  - It is never a site on this host.  Those list themselves, from their own
    settings, and are not typed in by anyone.
  - The name and the line are kept as plain words of a bounded length, and
    the directory prints them as that person's words about their own site.

This host does not fetch the address, now or later.  Whether the site is
still there, and still what it was when it was listed, is for a person to
look at, until something outside this host does the looking.

Kept where only root can read it: it names people.
"""

import contextlib
import fcntl
import json
import os
import re

import site_access
import site_tree

LISTINGS_FILE = "/etc/research-web-hosting-listings.json"
NAME_LIMIT, LINE_LIMIT, REF_LIMIT = 120, 160, 40
ADDRESS_LIMIT = 300
PER_OWNER = 5
KEPT = 2000
ID = re.compile(r"\AL[1-9][0-9]{0,8}\Z")
MOMENT = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
# The whole address, and nothing a browser would read differently from a person: https, a name, and a plain path.
ADDRESS = re.compile(r"\Ahttps://(%s(?:\.%s)+)((?:/[A-Za-z0-9._~-]+)*)/?\Z" % (_LABEL, _LABEL))
# Names that are nobody's on the internet: a link to one goes nowhere, or somewhere inside the reader's own network.
NOWHERE = ("localhost", "local", "internal", "intranet", "lan", "home", "corp", "invalid", "test", "example", "onion", "arpa")


class Refused(Exception):
    """A listing the rules do not allow.  The message is a sentence for a person."""


class Unreadable(Exception):
    """The file is there and cannot be trusted whole.  Never the same thing as no listings."""


def plain(text, limit):
    """Words as one plain paragraph: no control characters, runs of space made one, cut to length."""
    if not isinstance(text, str):
        return ""
    return " ".join("".join(character if character.isprintable() or character.isspace() else " " for character in text).split())[:limit]


def empty():
    return {"next": 1, "listings": []}


def address(text):
    """An address as a listing keeps it: (address, the name it is at).  Raises Refused with why not."""
    if not isinstance(text, str):
        raise Refused("That is not an address.")
    text = text.strip(" \t\r\n")
    if len(text) > ADDRESS_LIMIT:
        raise Refused("That address is longer than %d characters." % ADDRESS_LIMIT)
    scheme, _, rest = text.partition("://")
    if scheme.lower() != "https" or not rest:
        raise Refused("A listing's address starts with https:// .  A site that answers only on http is not listed.")
    name, slash, path = rest.partition("/")
    found = ADDRESS.match("https://%s%s%s" % (name.lower(), slash, path))
    if not found:
        raise Refused("That address has something in it a listing does not take: a port, a name and password, a question mark, "
                      "a #, or a character that is not a letter, a number, or one of . _ ~ - /.  "
                      "List the site's front page: https://group.example.org/")
    host, path = found.group(1), found.group(2)
    if len(host) > 253:
        raise Refused("That address's name is too long to be one.")
    last = host.rsplit(".", 1)[1]
    if last.isdigit():
        raise Refused("A listing's address is a name, not numbers.")
    if last in NOWHERE:
        raise Refused("Nothing public ends in .%s, so a link to it would go nowhere for a visitor." % last)
    if any(part in (".", "..") for part in path.split("/")):
        raise Refused("That address has a . or .. step in its path.")
    return "https://%s%s/" % (host, path), host


def _one(raw):
    """A listing as it is kept, or None if what was read is not one."""
    if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not ID.match(raw["id"]):
        return None
    try:
        where, _ = address(raw.get("address"))
    except Refused:
        return None
    owner, by = site_access.person(raw.get("owner")), site_access.person(raw.get("by")) if raw.get("by") else ""
    name = plain(raw.get("name"), NAME_LIMIT)
    unit = raw.get("unit")
    if owner is None or by is None or not name or raw.get("name") != name:
        return None
    if not isinstance(unit, str) or not (unit == site_tree.TOP or site_tree.CODE.match(unit)):
        return None
    if not isinstance(raw.get("at"), str) or not MOMENT.match(raw["at"]):
        return None
    return {"id": raw["id"], "address": where, "name": name, "line": plain(raw.get("line"), LINE_LIMIT), "unit": unit,
            "owner": owner, "at": raw["at"], "by": by, "ref": plain(raw.get("ref"), REF_LIMIT)}


def tidy(raw):
    """Listings from whatever was read, keeping only what has the right shape.  Returns (record, [what was left out])."""
    record, dropped = empty(), []
    if not isinstance(raw, dict) or not isinstance(raw.get("listings", []), list):
        return record, ["the file does not hold listings"]
    seen, places = set(), set()
    for entry in raw.get("listings", [])[:KEPT * 2]:
        kept = _one(entry)
        if kept is None or kept["id"] in seen or kept["address"] in places:
            dropped.append("a listing could not be read, or is written twice")
            continue
        seen.add(kept["id"])
        places.add(kept["address"])
        record["listings"].append(kept)
    highest = max([int(one["id"][1:]) for one in record["listings"]] or [0])
    following = raw.get("next")
    record["next"] = max(highest + 1, following if isinstance(following, int) and not isinstance(following, bool) and 0 < following < 10 ** 9 else 1)
    return record, dropped


def load(path=LISTINGS_FILE):
    """The listings, and anything that had to be left out.  No file is none; a file that cannot be read raises."""
    try:
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
    except FileNotFoundError:
        return empty(), []
    except (OSError, ValueError, RecursionError) as problem:
        raise Unreadable("The listings (%s) are there and cannot be read (%s).  Nothing was changed.  "
                         "Repair the file by hand, keeping a copy of it as it is first." % (path, type(problem).__name__)) from None
    return tidy(raw)


@contextlib.contextmanager
def changing(path=LISTINGS_FILE):
    """Change the listings: `with changing() as record:`; saved when the block ends, if it changed anything.

    One lock from the reading to the writing; and nothing is written over a
    file that could only be partly read, which would quietly take listings
    out of the directory.
    """
    descriptor = os.open("%s.lock" % path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        record, dropped = load(path)
        if dropped:
            raise Unreadable("The listings (%s) have %d entr%s that could not be read.  Nothing was changed.  "
                             "Repair the file by hand, keeping a copy of it as it is first."
                             % (path, len(dropped), "y" if len(dropped) == 1 else "ies"))
        before = json.dumps(record, sort_keys=True)
        yield record
        if json.dumps(record, sort_keys=True) != before:
            site_access.save(record, path)
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def find(record, identifier):
    """The listing with this id.  Raises Refused if there is none."""
    for one in record["listings"]:
        if one["id"] == identifier:
            return one
    raise Refused("There is no listing %s." % plain(str(identifier), 12))


def of(record, owner):
    """The listings that are one person's."""
    who = site_access.person(owner)
    return [one for one in record["listings"] if one["owner"] == who]


def _words(name, line):
    said, about = plain(name, NAME_LIMIT), plain(line, LINE_LIMIT)
    if not said:
        raise Refused("A listing needs the site's name, as its group would say it.")
    if isinstance(name, str) and len(" ".join(name.split())) > NAME_LIMIT:
        raise Refused("That name is longer than %d characters." % NAME_LIMIT)
    if isinstance(line, str) and len(" ".join(line.split())) > LINE_LIMIT:
        raise Refused("That line is longer than %d characters.  It is one line under the name, not a paragraph." % LINE_LIMIT)
    return said, about


def _unit(tree, unit):
    code = unit.strip().lower() if isinstance(unit, str) else ""
    if code == site_tree.TOP:
        raise Refused("A listing sits under a unit, so the directory has a heading to print it under.")
    if not site_tree.CODE.match(code) or code not in tree["nodes"]:
        raise Refused("There is no unit %r in this host's tree.  site-tree shows the ones there are." % plain(code, 40))
    return code


def _elsewhere(host, hosted):
    names = {str(name).strip().lower() for name in hosted}
    if host in names:
        raise Refused("%s is a site on this host.  It lists itself, from its own settings, once it is launched." % host)


def _owner(record, owner, apart=None):
    who = site_access.person(owner)
    if who is None:
        raise Refused("A listing belongs to a person at the institution: give their address.")
    theirs = [one for one in record["listings"] if one["owner"] == who and one is not apart]
    if len(theirs) >= PER_OWNER:
        raise Refused("%s has %d listings already, which is as many as one person has." % (who, PER_OWNER))
    return who


def add(record, where, name, line, unit, owner, by, at, tree, hosted=(), ref=""):
    """List a site that lives elsewhere.  Returns the listing.  Raises Refused, changing nothing, if the rules say no."""
    place, host = address(where)
    _elsewhere(host, hosted)
    said, about = _words(name, line)
    code = _unit(tree, unit)
    who = _owner(record, owner)
    asker = site_access.person(by) if by else ""
    if asker is None:
        raise Refused("Who is listing it is not an address.")
    if not isinstance(at, str) or not MOMENT.match(at):
        raise Refused("When it was listed is not a time.")
    if any(one["address"] == place for one in record["listings"]):
        raise Refused("%s is listed already." % place)
    if len(record["listings"]) >= KEPT:
        raise Refused("This host keeps %d listings and has that many." % KEPT)
    listing = {"id": "L%d" % record["next"], "address": place, "name": said, "line": about, "unit": code,
               "owner": who, "at": at, "by": asker, "ref": plain(ref, REF_LIMIT)}
    record["next"] += 1
    record["listings"].append(listing)
    return listing


def change(record, identifier, tree, hosted=(), where=None, name=None, line=None, unit=None, owner=None):
    """Change what was given, and leave the rest.  Returns what changed, as sentences.  All of it, or none."""
    listing = find(record, identifier)
    new = dict(listing)
    if where is not None:
        new["address"], host = address(where)
        _elsewhere(host, hosted)
        if any(one["address"] == new["address"] and one is not listing for one in record["listings"]):
            raise Refused("%s is listed already." % new["address"])
    if name is not None or line is not None:
        new["name"], new["line"] = _words(listing["name"] if name is None else name, listing["line"] if line is None else line)
    if unit is not None:
        new["unit"] = _unit(tree, unit)
    if owner is not None:
        new["owner"] = _owner(record, owner, apart=listing)
    said = {"address": "its address is now %s", "name": "it is now called %s", "line": "its line now reads: %s",
            "unit": "it now sits under %s", "owner": "it is now %s's"}
    changes = [said[key] % (new[key] or "(nothing)") for key in ("address", "name", "line", "unit", "owner") if new[key] != listing[key]]
    listing.update(new)
    return changes


def remove(record, identifier):
    """Take a listing out.  Returns it."""
    listing = find(record, identifier)
    record["listings"] = [one for one in record["listings"] if one is not listing]
    return listing


def for_the_directory(record, tree):
    """What the directory prints: [{address, name, description, unit}], and the listings whose unit is no longer in the tree."""
    printed, adrift = [], []
    for one in record["listings"]:
        if one["unit"] not in tree["nodes"]:
            adrift.append(one)
            continue
        printed.append({"address": one["address"], "name": one["name"], "description": one["line"], "unit": one["unit"]})
    return printed, adrift
