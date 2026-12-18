"""The tree of units on this host: where each site sits, and who looks after each part.

Six things are kept, in one root-only file:

    nodes   a short code, a name, and the node it sits under
    sites   a site's address and the node it has been placed under
    staff   for a node, the addresses of the people who look after everything under it
    about   for a person named on a node, what else is known: whether they
            lead there, what they are there for, who named them and when
    pending people a lead has asked, from the desk, to have named: each waits
            a day before it counts, and can be canceled meanwhile
    taken   what a lead took off or took back from the desk: who, where,
            by whom and when, so a team can be put back by hand

    {
      "nodes": {"eng": {"name": "College of Engineering", "parent": "", "id": "college-of-engineering"},
                "ece": {"name": "Electrical and Computer Engineering", "parent": "eng"}},
      "sites": {"lab.example.edu": "ece"},
      "staff": {"eng": ["pat@example.edu"], "top": ["webteam@example.edu"]},
      "about": {"eng": {"pat@example.edu": {"lead": true, "label": "web", "by": "root",
                                            "on": "2026-12-14", "affirmed": "2026-12-14"}}}
    }

"staff" says who.  "about" only ever describes someone "staff" names, and a
file that describes anyone else is a file that was not read whole.  A person
with nothing in "about" is named and nothing more, which is what everyone
was before "about" existed.

Two things are kept so that a later change of name need not be a loss.  A
node keeps the id its institution's own list gave it, beside its code, so a
unit whose code changes can be told from a new unit.  And what is known
about a person has room for the sign-in service's own name for them
("id"), so an address that changes need not orphan them.  Nothing here
renames anything yet; these are what a rename would need to find.

"top" is the whole host.  Every node without a parent hangs from it, and so
does every site that belongs nowhere else.

A site nobody has placed sits in the unit its account name starts with (the
account "chem_alpha" is in "chem"), which is the rule the public directory
has always used.  So a host with no file has a tree already: one level of
units, and nobody named on any of them.

Nothing here decides what anyone may do.  This is the list; desk-refresh
reads it and decides.  It is used by site-tree, which changes it, and by
desk-refresh, which cuts the list of sites each person is shown.
"""

import json
import os
import re

TREE_FILE = "/etc/research-web-hosting-tree.json"
TOP = "top"
TOP_NAME = "Every site on this host"
CODE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}\Z")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+\Z")
DOMAIN = re.compile(r"^[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?\Z")
NAME_LIMIT = 120
WELCOME_LIMIT = 600
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")
LABEL = re.compile(r"^[a-z][a-z0-9-]{0,19}\Z")
IDENT_LIMIT = 200
AFFIRM_EVERY_DAYS = 365
MOMENT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")
MOMENT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
WAIT_HOURS = 24
PENDING_LIMIT = 500
TAKEN_LIMIT = 500


def empty():
    return {"nodes": {}, "sites": {}, "staff": {}, "about": {}, "pending": [], "taken": []}


def tidy(raw):
    """A tree from whatever was read, keeping only what has the right shape.

    A file someone edited by hand and got wrong must not put a site under a
    node that does not exist, or name staff on one.  What does not fit is
    left out, and said: returns (tree, [what was left out]).
    """
    tree, dropped = empty(), []
    if not isinstance(raw, dict):
        return tree, ["the file does not hold a tree"]
    nodes = raw.get("nodes") if isinstance(raw.get("nodes"), dict) else {}
    for code, node in nodes.items():
        if not isinstance(code, str) or not CODE.match(code) or code == TOP or not isinstance(node, dict):
            dropped.append("node %r is not a usable code" % (code,))
            continue
        name = node.get("name")
        parent = node.get("parent") or ""
        tree["nodes"][code] = {
            "name": " ".join(str(name).split())[:NAME_LIMIT] if isinstance(name, str) and name.strip() else "",
            "parent": parent if isinstance(parent, str) else "",
        }
        ident = node.get("id")
        if ident is not None:
            if isinstance(ident, str) and ident.strip() and plain(ident, IDENT_LIMIT) == ident:
                tree["nodes"][code]["id"] = ident
            else:
                dropped.append("the id of %s could not be read" % code)
        welcome = node.get("welcome")
        if welcome is not None:
            kept = _welcome(welcome)
            if kept:
                tree["nodes"][code]["welcome"] = kept
            else:
                dropped.append("the welcome of %s could not be read" % code)
    for code, node in tree["nodes"].items():
        parent = node["parent"]
        if parent and (parent == TOP or parent not in tree["nodes"] or _climbs_to(tree, parent, code)):
            if parent != TOP:
                dropped.append("node %s named a parent that cannot be one (%s); it now sits at the top" % (code, parent))
            node["parent"] = ""
    sites = raw.get("sites") if isinstance(raw.get("sites"), dict) else {}
    for domain, code in sites.items():
        if isinstance(domain, str) and DOMAIN.match(domain) and isinstance(code, str) and (code == TOP or CODE.match(code)):
            tree["sites"][domain] = code
        else:
            dropped.append("the placing of %r could not be read" % (domain,))
    staff = raw.get("staff") if isinstance(raw.get("staff"), dict) else {}
    for code, people in staff.items():
        if not isinstance(code, str) or not (code == TOP or CODE.match(code)) or not isinstance(people, list):
            dropped.append("the staff of %r could not be read" % (code,))
            continue
        kept = sorted({person.strip().lower() for person in people if isinstance(person, str) and EMAIL.match(person.strip())})
        if len(kept) != len(people):
            dropped.append("some of the staff of %s were not addresses" % code)
        if kept:
            tree["staff"][code] = kept
    about = raw.get("about")
    if about is not None and not isinstance(about, dict):
        dropped.append("what is kept about the people named could not be read")
    for code, people in (about if isinstance(about, dict) else {}).items():
        if not isinstance(people, dict):
            dropped.append("what is kept about the people on %r could not be read" % (code,))
            continue
        for address, said in people.items():
            address = address.strip().lower() if isinstance(address, str) else address
            kept = _about(said)
            if kept is None:
                dropped.append("what is kept about %r on %r could not be read" % (address, code))
            elif address not in tree["staff"].get(code, []):
                dropped.append("something is kept about %r on %r, and nobody of that address is named there" % (address, code))
            elif kept:
                tree["about"].setdefault(code, {})[address] = kept
    pending = raw.get("pending")
    if pending is not None and not isinstance(pending, list):
        dropped.append("the people waiting to be named could not be read")
    seen = set()
    for one in (pending if isinstance(pending, list) else [])[:PENDING_LIMIT]:
        kept = _pending(one)
        if kept is None or (kept["node"] != TOP and kept["node"] not in tree["nodes"]) or (kept["address"], kept["node"]) in seen:
            dropped.append("someone waiting to be named could not be read")
            continue
        seen.add((kept["address"], kept["node"]))
        tree["pending"].append(kept)
    if isinstance(pending, list) and len(pending) > PENDING_LIMIT:
        dropped.append("more than %d people are waiting to be named" % PENDING_LIMIT)
    taken = raw.get("taken")
    if taken is not None and not isinstance(taken, list):
        dropped.append("what was taken off from the desk could not be read")
    for one in (taken if isinstance(taken, list) else [])[-TAKEN_LIMIT:]:
        kept = _taken(one)
        if kept is None:
            dropped.append("something taken off from the desk could not be read")
            continue
        tree["taken"].append(kept)
    return tree, dropped


def load(path=TREE_FILE):
    """The tree on this host, and anything in the file that had to be left out.  No file is an empty tree."""
    try:
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
    except FileNotFoundError:
        return empty(), []
    except (OSError, ValueError) as problem:
        return empty(), ["the tree could not be read (%s)" % problem]
    return tidy(raw)


def save(tree, path=TREE_FILE):
    """Write the tree whole, readable by root alone: it names people."""
    temporary = "%s.new" % path
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(tree, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


def plain(text, limit=WELCOME_LIMIT):
    """Words as one plain paragraph: no control characters, runs of space made one, cut to length."""
    if not isinstance(text, str):
        return ""
    return " ".join("".join(character if character.isprintable() or character.isspace() else " " for character in text).split())[:limit]


def _about(raw):
    """What is kept about one named person, or None if what was read is not that.

    Only what is known is kept, so someone named and nothing more has no
    entry at all.  A field this does not know is left unread, so a file a
    later version wrote can still be read by this one.
    """
    if not isinstance(raw, dict):
        return None
    kept = {}
    lead = raw.get("lead")
    if lead is not None:
        if not isinstance(lead, bool):
            return None
        if lead:
            kept["lead"] = True
    label = raw.get("label")
    if label is not None:
        if not isinstance(label, str) or not LABEL.match(label):
            return None
        kept["label"] = label
    for field in ("on", "affirmed"):
        day = raw.get(field)
        if day is not None:
            if not isinstance(day, str) or not DAY.match(day):
                return None
            kept[field] = day
    for field, limit in (("by", NAME_LIMIT), ("id", IDENT_LIMIT)):
        words = raw.get(field)
        if words is not None:
            if not isinstance(words, str) or not words.strip() or plain(words, limit) != words:
                return None
            kept[field] = words
    via = raw.get("via")
    if via is not None:
        if via != "desk":
            return None
        kept["via"] = via
    return kept


def _pending(raw):
    """One person waiting to be named, as kept, or None if what was read is not one."""
    if not isinstance(raw, dict):
        return None
    address, node, by, asked, label = (raw.get(field) for field in ("address", "node", "by", "asked", "label"))
    if not all(isinstance(value, str) for value in (address, node, by, asked)):
        return None
    if not EMAIL.match(address) or address != address.lower() or not EMAIL.match(by) or by != by.lower():
        return None
    if not (node == TOP or CODE.match(node)) or not MOMENT.match(asked):
        return None
    kept = {"address": address, "node": node, "by": by, "asked": asked}
    if label is not None:
        if not isinstance(label, str) or not LABEL.match(label):
            return None
        kept["label"] = label
    return kept


def _taken(raw):
    """One thing taken off or taken back from the desk, as kept, or None if what was read is not one."""
    if not isinstance(raw, dict):
        return None
    address, node, by, when, what, label = (raw.get(field) for field in ("address", "node", "by", "when", "what", "label"))
    if not all(isinstance(value, str) for value in (address, node, by, when, what)):
        return None
    if not EMAIL.match(address) or address != address.lower() or not EMAIL.match(by) or by != by.lower():
        return None
    if not (node == TOP or CODE.match(node)) or not MOMENT.match(when) or what not in ("off", "back"):
        return None
    kept = {"address": address, "node": node, "by": by, "when": when, "what": what}
    if label is not None:
        if not isinstance(label, str) or not LABEL.match(label):
            return None
        kept["label"] = label
    return kept


def about(tree, address, code):
    """What is kept about this person on this node, as a copy.  Empty for someone named and nothing more, or not named."""
    return dict(tree.get("about", {}).get(code, {}).get((address or "").strip().lower(), {}))


def is_lead(tree, address, code):
    """Whether this person leads on this very node.  Being a lead above it is the caller's to work out, with path_to."""
    return bool(about(tree, address, code).get("lead"))


def leads(tree, code):
    """The leads on this node, in order."""
    return sorted(address for address in tree["staff"].get(code, []) if is_lead(tree, address, code))


def labels(tree):
    """Every label in use on this host."""
    return sorted({said["label"] for people in tree.get("about", {}).values() for said in people.values() if said.get("label")})


def leads_to_affirm(tree, today, every=AFFIRM_EVERY_DAYS):
    """Leads nobody has affirmed for a year, or ever: [(code, address, the day they last were, or "")]."""
    import datetime
    found = []
    for code in sorted(tree["staff"]):
        for address in leads(tree, code):
            day = about(tree, address, code).get("affirmed", "")
            try:
                stale = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(day)).days > every
            except ValueError:
                stale = True
            if stale:
                found.append((code, address, day))
    return found


def _welcome(raw):
    """A welcome as it is kept: {"text", "by", "on"}, or None if what was read is not one."""
    if not isinstance(raw, dict):
        return None
    text, by, on = plain(raw.get("text")), raw.get("by"), raw.get("on")
    if not text or text != raw.get("text") or not isinstance(by, str) or not EMAIL.match(by) or not isinstance(on, str) or not DAY.match(on):
        return None
    return {"text": text, "by": by.strip().lower(), "on": on}


def set_welcome(tree, code, text, by, on):
    """Write a unit's welcome, or with no words take it away.

    The welcome is the unit's own words, shown above its list of sites to
    the people named on it, with who wrote it and the day.  It is kept as
    one plain paragraph.  Who may write one is decided by whoever calls
    this: at the host, the hosting team; from the desk, only someone named
    on that very node.
    """
    code = _code(code, tree["nodes"])
    words = plain(text)
    if isinstance(text, str) and len(" ".join(text.split())) > WELCOME_LIMIT:
        raise ValueError("A welcome is up to %d characters; that one is longer." % WELCOME_LIMIT)
    if not words:
        had = tree["nodes"][code].pop("welcome", None)
        return "The welcome of %s was taken away." % code if had else "%s had no welcome." % code
    by = (by or "").strip().lower()
    if not EMAIL.match(by):
        raise ValueError("A welcome carries the address of whoever wrote it.")
    if not isinstance(on, str) or not DAY.match(on):
        raise ValueError("A welcome carries the day it was written.")
    tree["nodes"][code]["welcome"] = {"text": words, "by": by, "on": on}
    return "The welcome of %s was written, %d characters." % (code, len(words))


def _climbs_to(tree, start, target):
    """Whether walking up from start reaches target.  A loop in a bad file ends the walk."""
    seen, code = set(), start
    while code and code not in seen:
        if code == target:
            return True
        seen.add(code)
        code = tree["nodes"].get(code, {}).get("parent", "")
    return False


def unit_of(account):
    """The unit an account name starts with, as the public directory reads it."""
    return account.split("_", 1)[0] if isinstance(account, str) and "_" in account else None


def node_of(tree, domain, account=None):
    """The node a site sits under: where it was placed, or its account's unit, or the top."""
    placed = tree["sites"].get(domain)
    if placed and (placed == TOP or placed in tree["nodes"]):
        return placed
    unit = unit_of(account)
    return unit if unit and CODE.match(unit) and unit != TOP else TOP


def parent_of(tree, code):
    """The node above this one.  The top has none."""
    if code == TOP:
        return None
    return tree["nodes"].get(code, {}).get("parent") or TOP


def path_to(tree, code):
    """Every node from the top down to this one, both included."""
    path, seen = [], set()
    while code is not None and code not in seen:
        path.append(code)
        seen.add(code)
        code = parent_of(tree, code)
    if path[-1] != TOP:
        path.append(TOP)
    return list(reversed(path))


def covers(tree, above, code):
    """Whether `code` is `above` or sits somewhere under it."""
    return above in path_to(tree, code)


def name_of(tree, code, other_names=None):
    """What to call a node: its own name, or the directory's name for the unit, or its code in capitals."""
    if code == TOP:
        return TOP_NAME
    named = tree["nodes"].get(code, {}).get("name")
    if named:
        return named
    other = (other_names or {}).get(code)
    return other if isinstance(other, str) and other.strip() else code.replace("-", " ").upper()


def cut_in_force(tree):
    """Whether anyone is named anywhere.  Until someone is, there is nothing to cut by."""
    return any(tree["staff"].values())


def nodes_naming(tree, address):
    """The nodes that name this person."""
    address = (address or "").strip().lower()
    return sorted(code for code, people in tree["staff"].items() if address in people)


def highest(tree, codes):
    """Of these nodes, the ones not already under another of them."""
    codes = list(dict.fromkeys(codes))
    return [code for code in codes if not any(other != code and covers(tree, other, code) for other in codes)]


def oversees(tree, address, domain, account=None):
    """Whether this person is named on the site's node or on any node above it."""
    where = path_to(tree, node_of(tree, domain, account))
    return any(code in where for code in nodes_naming(tree, address))


def reach(tree, entries):
    """{address: the sites that person may ask about}, or None when nobody is named and the cut is not in force.

    entries is the host's list of sites, each with a domain and an account.
    """
    if not cut_in_force(tree):
        return None
    people = {address: set() for addresses in tree["staff"].values() for address in addresses}
    for entry in entries:
        for code in path_to(tree, node_of(tree, entry.get("domain"), entry.get("account"))):
            for address in tree["staff"].get(code, []):
                people[address].add(entry.get("domain"))
    return people


def view(tree, entries, address=None, other_names=None):
    """What one person is shown: the parts of the tree that name them, and the sites under those parts.

    With no address, or when nobody is named anywhere, it is the whole tree
    from the top.  Returns {"roots": [...], "nodes": [...], "sites": [...]}:

      roots   where this person's trees start.  Each has the names of the
              nodes above it, and nothing else about them.
      nodes   every node at or under a root that has a site somewhere
              beneath it, or that was made on purpose.  "parent" is empty
              for a root.
      sites   the entries, each with "node" added.
    """
    whole = address is None or not cut_in_force(tree)
    starts = [TOP] if whole else highest(tree, nodes_naming(tree, address))
    sites = []
    used = set()
    for entry in entries:
        code = node_of(tree, entry.get("domain"), entry.get("account"))
        where = path_to(tree, code)
        if not any(start in where for start in starts):
            continue
        shown = dict(entry)
        shown["node"] = code
        sites.append(shown)
        used.add(code)
    wanted = set(used)
    wanted.update(code for code in tree["nodes"] if any(covers(tree, start, code) for start in starts))
    wanted.update(starts)
    # Every node between a root and something shown is shown too, so the outline has no gaps.
    for code in list(wanted):
        for step in path_to(tree, code):
            if any(covers(tree, start, step) for start in starts):
                wanted.add(step)
    nodes = []
    for code in sorted(wanted, key=lambda code: (len(path_to(tree, code)), name_of(tree, code, other_names).lower())):
        parent = "" if code in starts else (parent_of(tree, code) or "")
        shown = {"code": code, "name": name_of(tree, code, other_names), "parent": parent,
                 "staff": len(tree["staff"].get(code, []))}
        if tree["nodes"].get(code, {}).get("welcome"):
            shown["welcome"] = dict(tree["nodes"][code]["welcome"])
        nodes.append(shown)
    roots = [{"code": start, "name": name_of(tree, start, other_names),
              "above": [name_of(tree, step, other_names) for step in path_to(tree, start)[:-1] if step != TOP]}
             for start in starts]
    return {"roots": roots, "nodes": nodes, "sites": sites}


# Changes.  Each returns a sentence saying what was done, and raises ValueError
# with a sentence when it will not do it.

def _code(code, known=None, allow_top=False):
    code = (code or "").strip().lower()
    if code == TOP:
        if allow_top:
            return code
        raise ValueError('"top" is the whole host.  It is always there and cannot be made, renamed, moved or removed.')
    if not CODE.match(code):
        raise ValueError("A node's code is lower-case letters, digits and hyphens, up to 40, starting with a letter or digit.  %r is not." % code)
    if known is not None and code not in known:
        raise ValueError("There is no node %s.  `site-tree` shows the tree." % code)
    return code


def set_node(tree, code, name=None, under=None):
    """Make a node, or rename or move one."""
    code = _code(code)
    fresh = code not in tree["nodes"]
    node = tree["nodes"].get(code, {"name": "", "parent": ""})
    if name is not None:
        name = " ".join(name.split())[:NAME_LIMIT]
        if not name:
            raise ValueError("A node needs a name people will recognize.")
        node["name"] = name
    if under is not None:
        parent = _code(under, tree["nodes"], allow_top=True)
        if parent != TOP and (parent == code or _climbs_to(tree, parent, code)):
            raise ValueError("%s is under %s already, so %s cannot go under it." % (parent, code, code))
        node["parent"] = "" if parent == TOP else parent
    if fresh and not node["name"]:
        raise ValueError("A new node needs a name: --name \"College of Engineering\".")
    tree["nodes"][code] = node
    where = node["parent"] or TOP
    return "%s node %s (%s), under %s." % ("Made" if fresh else "Changed", code, node["name"] or code, where)


def remove_node(tree, code):
    code = _code(code, tree["nodes"])
    below = sorted(other for other, node in tree["nodes"].items() if node["parent"] == code)
    if below:
        raise ValueError("%s has nodes under it (%s).  Move or remove those first." % (code, ", ".join(below)))
    placed = sorted(domain for domain, where in tree["sites"].items() if where == code)
    if placed:
        raise ValueError("%s has sites placed under it (%s).  Place those elsewhere first." % (code, ", ".join(placed)))
    del tree["nodes"][code]
    had = tree["staff"].pop(code, [])
    tree.setdefault("about", {}).pop(code, None)
    tree["pending"] = [one for one in tree.get("pending", []) if one["node"] != code]
    return "Removed node %s%s." % (code, ", and with it the %d staff named on it" % len(had) if had else "")


def place(tree, domain, under, known_sites=None):
    domain = (domain or "").strip().lower()
    if not DOMAIN.match(domain) or (known_sites is not None and domain not in known_sites):
        raise ValueError("There is no site at %s on this host.  `list-sites` shows them all." % domain)
    code = _code(under, tree["nodes"], allow_top=True)
    tree["sites"][domain] = code
    return "%s is now under %s." % (domain, code)


def unplace(tree, domain):
    domain = (domain or "").strip().lower()
    if domain not in tree["sites"]:
        raise ValueError("%s was not placed anywhere, so there is nothing to undo." % domain)
    del tree["sites"][domain]
    return "%s is back where its account name puts it." % domain


def renamed(tree, old, new):
    """Carry a placed site's place over to its new address.  Says nothing when there was none."""
    old, new = (old or "").strip().lower(), (new or "").strip().lower()
    if old not in tree["sites"] or not DOMAIN.match(new):
        return ""
    tree["sites"][new] = tree["sites"].pop(old)
    return "%s keeps its place under %s." % (new, tree["sites"][new])


def _person(tree, address, on):
    address = (address or "").strip().lower()
    if not EMAIL.match(address):
        raise ValueError("%r is not an address." % address)
    code = _code(on, None, allow_top=True)
    if code != TOP and code not in tree["nodes"]:
        raise ValueError("There is no node %s.  Make it first: site-tree --node %s --name \"...\"." % (code, code))
    return address, code


def _label(label):
    label = (label or "").strip().lower()
    if label and not LABEL.match(label):
        raise ValueError("%r cannot be a label.  A label is one short word for what someone is there for, such as web or "
                         "it: lower-case letters, digits and hyphens, up to 20, starting with a letter." % label)
    return label


def _note(tree, address, code, **fields):
    """Keep these things about a named person.  An empty value forgets the field."""
    said = tree.setdefault("about", {}).setdefault(code, {}).setdefault(address, {})
    for field, value in fields.items():
        if value:
            said[field] = value
        else:
            said.pop(field, None)
    if not said:
        del tree["about"][code][address]
    if not tree["about"][code]:
        del tree["about"][code]


def add_staff(tree, address, on, label=None, by="", day=""):
    """Name someone on a node, or change what a person already named there is for.

    label is one short word for what they are there for; "" takes a label
    away, and None leaves it alone.  by and day are who named them and
    when, kept beside the name.
    """
    address, code = _person(tree, address, on)
    wanted = None if label is None else _label(label)
    people = set(tree["staff"].get(code, []))
    if address in people:
        if wanted is None:
            raise ValueError("%s is already named on %s." % (address, code))
        had = about(tree, address, code).get("label", "")
        if wanted == had:
            raise ValueError("%s on %s %s." % (address, code, "is marked %s already" % had if had else "carries no label already"))
        _note(tree, address, code, label=wanted)
        return "%s on %s %s." % (address, code, "is now marked %s" % wanted if wanted else "no longer carries a label")
    people.add(address)
    tree["staff"][code] = sorted(people)
    _note(tree, address, code, label=wanted or "", by=plain(by, NAME_LIMIT), on=day if DAY.match(day or "") else "")
    return "%s is now named on %s%s, and is shown every site under it." % (address, code, " (%s)" % wanted if wanted else "")


def set_lead(tree, address, on, by="", day="", label=None):
    """Make someone the lead on a node, or affirm again that they are.

    A lead is named from above.  Saying it again is how the people above
    affirm, on a day, that this is still the person; the day is kept.
    Someone not yet named there is named by this.
    """
    address, code = _person(tree, address, on)
    if not DAY.match(day or ""):
        raise ValueError("A lead is affirmed on a day, as YYYY-MM-DD.")
    wanted = None if label is None else _label(label)
    fresh = address not in tree["staff"].get(code, [])
    if fresh:
        tree["staff"][code] = sorted(set(tree["staff"].get(code, [])) | {address})
        _note(tree, address, code, by=plain(by, NAME_LIMIT), on=day)
    was = is_lead(tree, address, code)
    # Whoever the hosting team makes or affirms a lead is theirs from then on,
    # however the name first arrived: the undo for the desk's namings leaves them.
    _note(tree, address, code, lead=True, affirmed=day, via="")
    if wanted is not None:
        _note(tree, address, code, label=wanted)
    marked = about(tree, address, code).get("label", "")
    if fresh:
        return "%s is now named on %s%s and leads there, affirmed %s." % (address, code, " (%s)" % marked if marked else "", day)
    if was:
        return "%s is affirmed again as a lead on %s, %s." % (address, code, day)
    return "%s is now a lead on %s, affirmed %s." % (address, code, day)


def unset_lead(tree, address, on):
    """A lead no more.  They stay named."""
    address, code = _person(tree, address, on)
    if not is_lead(tree, address, code):
        raise ValueError("%s is not a lead on %s." % (address, code))
    _note(tree, address, code, lead=False, affirmed="")
    return "%s is no longer a lead on %s, and is still named there." % (address, code)


def remove_staff(tree, address, on=None):
    address = (address or "").strip().lower()
    codes = [_code(on, None, allow_top=True)] if on else nodes_naming(tree, address)
    gone = []
    for code in codes:
        people = [person for person in tree["staff"].get(code, []) if person != address]
        if len(people) != len(tree["staff"].get(code, [])):
            gone.append(code)
            if people:
                tree["staff"][code] = people
            else:
                tree["staff"].pop(code, None)
            if address in tree.get("about", {}).get(code, {}):
                del tree["about"][code][address]
                if not tree["about"][code]:
                    del tree["about"][code]
    if not gone:
        raise ValueError("%s is not named on %s." % (address, on or "any node"))
    return "%s is no longer named on %s." % (address, ", ".join(gone))


# A lead naming people, asked from the desk.
#
# Nothing here knows who is asking except by an address someone else vouches
# for.  From the desk that someone is the desk, and a desk that has been
# taken over can say it is any lead on the tree.  So what is asked from there
# is bounded in other ways: it never makes a lead; the person must have an
# address the institution's own sign-in gives out; and a naming waits a day,
# in view of the other leads and the hosting team, before it counts.  How
# many may be asked in an hour is the caller's to count.

def own_domains(settings):
    """The domains this institution's own sign-in gives addresses in, from the host's settings as written.

    settings is the text of the platform's settings file.  SIGN_IN_DOMAINS
    says so outright.  Left unset, the address endings the desk's door is
    open to (DESK_OPEN_TO) are the institution's own, since the host has
    said those may come in; a door open to "any" names no domain, and
    neither does a door open to nobody.  None is none: nobody is then
    named through the desk.

    Each is matched whole by whoever uses the list, so a subdomain or a
    look-alike ending is another name.
    """
    said = {}
    for line in settings.splitlines() if isinstance(settings, str) else []:
        name, found, value = line.partition("=")
        if found and name in ("SIGN_IN_DOMAINS", "DESK_OPEN_TO"):
            said[name] = value.strip().strip("'\"").lower().replace(",", " ").split()

    def a_domain(word):
        return "." in word and bool(DOMAIN.match(word))
    if said.get("SIGN_IN_DOMAINS"):
        # Said outright, so it alone speaks: a word in it that is no domain is left out, and the door is not asked.
        return [word for word in said["SIGN_IN_DOMAINS"] if a_domain(word)]
    door = said.get("DESK_OPEN_TO", [])
    return door if door and all(a_domain(word) for word in door) else []


def may_name(tree, lead, code):
    """Whether this person leads on this node or on any node above it."""
    lead = (lead or "").strip().lower()
    return any(is_lead(tree, lead, step) for step in path_to(tree, code))


def _moment(text):
    import datetime
    return datetime.datetime.strptime(text, MOMENT_FORMAT).replace(tzinfo=datetime.timezone.utc)


def counts_from(one, wait_hours=WAIT_HOURS):
    """The moment a waiting naming counts, as text."""
    import datetime
    return (_moment(one["asked"]) + datetime.timedelta(hours=wait_hours)).strftime(MOMENT_FORMAT)


def ask_to_name(tree, lead, address, on, now, domains, label=None):
    """A lead asks for someone to be named on their node or one beneath it.  Nobody is named yet.

    domains is the host's list of the domains its institution's sign-in
    gives addresses in.  With none set nobody can be named this way: the
    host has not said whose addresses are its own.
    """
    lead = (lead or "").strip().lower()
    address, code = _person(tree, address, on)
    if not EMAIL.match(lead) or not may_name(tree, lead, code):
        raise ValueError("Only a lead of %s, or of a unit over it, names people on it." % code)
    if not MOMENT.match(now or ""):
        raise ValueError("The time of asking could not be read.")
    domains = {domain.strip().lower() for domain in (domains or []) if isinstance(domain, str) and domain.strip()}
    if not domains:
        raise ValueError("This host has not been told which addresses are its institution's own, so nobody can be named "
                         "from the desk.  The hosting team names people at the host.")
    if address.rpartition("@")[2] not in domains:
        raise ValueError("%s is not an address your institution's sign-in gives out, so that person could not sign in "
                         "to see anything.  The hosting team can name someone else's address at the host." % address)
    if address in tree["staff"].get(code, []):
        raise ValueError("%s is already named on %s." % (address, code))
    if any(one["address"] == address and one["node"] == code for one in tree["pending"]):
        raise ValueError("%s is already waiting to be named on %s." % (address, code))
    if len(tree["pending"]) >= PENDING_LIMIT:
        raise ValueError("Too many people are waiting to be named on this host.  The hosting team has to look.")
    one = {"address": address, "node": code, "by": lead, "asked": now}
    wanted = None if label is None else _label(label)
    if wanted:
        one["label"] = wanted
    tree["pending"].append(one)
    return "%s asked for %s to be named on %s%s.  It counts from %s unless a lead over %s or the hosting team cancels it." % (
        lead, address, code, " (%s)" % wanted if wanted else "", counts_from(one), code)


def _took(tree, address, code, by, now, what, label=""):
    """Keep one line about something a lead took off or took back from the desk."""
    one = {"address": address, "node": code, "by": by, "when": now, "what": what}
    if label:
        one["label"] = label
    tree["taken"] = (tree.setdefault("taken", []) + [one])[-TAKEN_LIMIT:]


def cancel_naming(tree, address, on, by=None, now=None):
    """Take back a naming that is still waiting.  by is a lead asking from the desk; None is the hosting team.

    What a lead takes back from the desk leaves a line, with the moment:
    after a desk was broken into, that is how the hosting team sees whose
    honest asking was undone.
    """
    address, code = _person(tree, address, on)
    waiting = [one for one in tree["pending"] if one["address"] == address and one["node"] == code]
    if not waiting:
        raise ValueError("%s is not waiting to be named on %s." % (address, code))
    if by is not None:
        by = (by or "").strip().lower()
        if not EMAIL.match(by) or not may_name(tree, by, code):
            raise ValueError("Only a lead of %s, or of a unit over it, cancels a naming there." % code)
        if not MOMENT.match(now or ""):
            raise ValueError("The time of asking could not be read.")
        _took(tree, address, code, by, now, "back", waiting[0].get("label", ""))
    tree["pending"] = [one for one in tree["pending"] if one is not waiting[0]]
    return "The naming of %s on %s, asked for by %s, was canceled." % (address, code, waiting[0]["by"])


def name_those_due(tree, now, wait_hours=WAIT_HOURS):
    """Name everyone whose day of waiting is over: [a sentence for each one named or let go].

    Whoever asked has to be a lead over that node still.  A lead who was
    taken off, or is a lead no more, while their naming waited has named
    nobody.
    """
    said, still = [], []
    for one in tree["pending"]:
        if counts_from(one, wait_hours) > now:
            still.append(one)
            continue
        address, code, lead = one["address"], one["node"], one["by"]
        if code != TOP and code not in tree["nodes"]:
            said.append("%s was not named on %s: there is no such unit any more." % (address, code))
        elif not may_name(tree, lead, code):
            said.append("%s was not named on %s: %s, who asked, no longer leads it or a unit over it." % (address, code, lead))
        elif address in tree["staff"].get(code, []):
            said.append("%s was named on %s by someone else while a naming by %s waited." % (address, code, lead))
        else:
            tree["staff"][code] = sorted(set(tree["staff"].get(code, [])) | {address})
            _note(tree, address, code, label=one.get("label", ""), by=lead, on=now[:10], via="desk")
            said.append("%s is now named on %s%s, asked for by %s from the desk on %s." % (
                address, code, " (%s)" % one["label"] if one.get("label") else "", lead, one["asked"][:10]))
    tree["pending"] = still
    return said


def unname_from_desk(tree, lead, address, on, now):
    """A lead takes someone off their node or one beneath it.  At once: taking away is the cautious direction.

    A lead is made by the hosting team and is taken off only by it, so one
    lead cannot remove another, or themselves, from the desk.  Who was
    taken off, by whom and when is kept, so the hosting team can put a
    team back after a desk was broken into.
    """
    lead = (lead or "").strip().lower()
    address, code = _person(tree, address, on)
    if not MOMENT.match(now or ""):
        raise ValueError("The time of asking could not be read.")
    if not EMAIL.match(lead) or not may_name(tree, lead, code):
        raise ValueError("Only a lead of %s, or of a unit over it, takes people off it." % code)
    if address not in tree["staff"].get(code, []):
        raise ValueError("%s is not named on %s." % (address, code))
    if is_lead(tree, address, code):
        raise ValueError("%s leads %s.  A lead is taken off by the hosting team." % (address, code))
    _took(tree, address, code, lead, now, "off", about(tree, address, code).get("label", ""))
    remove_staff(tree, address, code)
    return "%s is no longer named on %s, taken off by %s from the desk." % (address, code, lead)


def named_from_desk(tree, since):
    """What came from the desk on or after a day: [(code, address, who asked, the day, what)].

    what is "named", "waiting", "taken off" or "taken back".  Someone the
    hosting team has since made or affirmed a lead is not here: they are
    the hosting team's.
    """
    if not isinstance(since, str) or not DAY.match(since):
        raise ValueError("Since which day, as YYYY-MM-DD?")
    found = []
    for code, people in sorted(tree.get("about", {}).items()):
        for address, said in sorted(people.items()):
            if said.get("via") == "desk" and said.get("on", "") >= since:
                found.append((code, address, said.get("by", ""), said.get("on", ""), "named"))
    for one in tree["pending"]:
        if one["asked"][:10] >= since:
            found.append((one["node"], one["address"], one["by"], one["asked"][:10], "waiting"))
    for one in tree.get("taken", []):
        if one["when"][:10] >= since:
            found.append((one["node"], one["address"], one["by"], one["when"][:10],
                          "taken off" if one["what"] == "off" else "taken back"))
    return found


def undo_from_desk(tree, since):
    """Take off everyone named from the desk on or after a day, and let go everyone still waiting.  For after a break-in.

    It never takes off a lead, and it puts nobody back: whoever was taken
    off from the desk in that time is said, with the line that names them
    again, for a person to read and run.
    """
    said = []
    for code, address, lead, day, state in named_from_desk(tree, since):
        if state == "named" and is_lead(tree, address, code):
            said.append("LOOK: %s on %s was named from the desk on %s by %s and leads there now.  Left as they are." % (
                address, code, day, lead))
        elif state == "named":
            remove_staff(tree, address, code)
            said.append("%s is no longer named on %s: named from the desk on %s by %s, undone." % (address, code, day, lead))
        elif state == "waiting":
            tree["pending"] = [one for one in tree["pending"] if not (one["address"] == address and one["node"] == code)]
            said.append("The naming of %s on %s, asked for from the desk on %s by %s, was let go." % (address, code, day, lead))
    for one in tree.get("taken", []):
        if one["when"][:10] < since:
            continue
        address, code, mark = one["address"], one["node"], one.get("label", "")
        if one["what"] == "back":
            said.append("LOOK: a naming of %s on %s was taken back from the desk on %s by %s.  Nothing is put back; "
                        "a lead can ask again." % (address, code, one["when"][:10], one["by"]))
        elif address not in tree["staff"].get(code, []):
            said.append("LOOK: %s was taken off %s from the desk on %s by %s.  Nothing is put back.  To name them again: "
                        "site-tree --staff %s --on %s%s" % (address, code, one["when"][:10], one["by"], address, code,
                                                           " --label %s" % mark if mark else ""))
    return said


# An institution's own list of its units, read into the tree.

DEFINITION_LIMIT = 5000
# What an account name may start with: a code like this can be the first half of one.
ACCOUNT_START = re.compile(r"^[a-z][a-z0-9]*$")


def read_definition(raw):
    """Nodes from an institution's own list of its units: ({code: {"name", "parent"}}, [what is wrong with it]).

    The list is {"nodes": [...]}, or the list itself.  Each unit says:

        id      what other units call it when they name it as their parent
        abbr    its short code on this host, when that is not its id
        name    what people call it
        parent  the id of the unit it sits under; nothing, for a unit under no other

    Anything else a unit says is left unread, so a file kept for another
    purpose can be read as it stands.  Nothing is taken from a list with
    anything wrong in it: half a hierarchy is worse than none.
    """
    units = raw.get("nodes") if isinstance(raw, dict) else raw
    if not isinstance(units, list) or not units:
        return {}, ['the file does not hold a list of units: "nodes", each with an id, a name and a parent']
    if len(units) > DEFINITION_LIMIT:
        return {}, ["the file lists %d units; this reads up to %d" % (len(units), DEFINITION_LIMIT)]
    wanted, problems, codes, parents = {}, [], {}, {}
    for place, unit in enumerate(units, 1):
        if not isinstance(unit, dict):
            problems.append("unit %d is not a set of fields" % place)
            continue
        ident = unit.get("id") if unit.get("id") is not None else unit.get("abbr")
        code = unit.get("abbr") if unit.get("abbr") is not None else unit.get("id")
        if ident is None:
            problems.append("unit %d has no id" % place)
            continue
        if not isinstance(ident, str) or not isinstance(code, str):
            problems.append("unit %d: an id and an abbr are text.  Put quotes round a value like 101, yes or no" % place)
            continue
        ident, code = ident.strip(), code.strip().lower()
        if code == TOP:
            problems.append('unit %d (%s): "top" is the whole host and cannot be a unit\'s code; give it an abbr' % (place, ident))
            continue
        if not CODE.match(code):
            problems.append("unit %d (%s): %r cannot be a code.  A code is lower-case letters, digits and hyphens, up to 40, "
                            "starting with a letter or digit; give the unit an abbr that is" % (place, ident, code))
            continue
        name = unit.get("name")
        name = " ".join(name.split())[:NAME_LIMIT] if isinstance(name, str) else ""
        if not name:
            problems.append("unit %d (%s) has no name" % (place, ident))
            continue
        if ident in codes:
            problems.append("two units have the id %s" % ident)
            continue
        if code in wanted:
            problems.append("two units have the code %s" % code)
            continue
        if plain(ident, IDENT_LIMIT) != ident:
            problems.append("unit %d: its id is plain text of up to %d characters" % (place, IDENT_LIMIT))
            continue
        codes[ident] = code
        wanted[code] = {"name": name, "parent": "", "id": ident}
        parents[code] = unit.get("parent")
    for code, parent in parents.items():
        if parent is None or parent == "":
            continue
        if not isinstance(parent, str):
            problems.append("unit %s: a parent is another unit's id, as text" % code)
        elif parent.strip() in codes:
            wanted[code]["parent"] = codes[parent.strip()]
        elif parent.strip().lower() != TOP:
            problems.append("unit %s names a parent, %s, that is not in the file" % (code, parent.strip()))
    for code in sorted(wanted):
        if _climbs_to({"nodes": wanted}, wanted[code]["parent"], code):
            problems.append("unit %s sits under itself, by way of %s" % (code, wanted[code]["parent"]))
    return ({} if problems else wanted), problems


def plan_definition(tree, wanted):
    """What reading the list in would change: ([a sentence for each change], [nodes here that the list does not have])."""
    changes = []
    for code in sorted(wanted, key=lambda code: (len(path_to({"nodes": wanted}, code)), code)):
        new, old = wanted[code], tree["nodes"].get(code)
        where = new["parent"] or TOP
        if old is None:
            changes.append("Made node %s (%s), under %s." % (code, new["name"], where))
            continue
        if old["name"] != new["name"]:
            changes.append("Renamed node %s: %s is now %s." % (code, old["name"] or "a node with no name", new["name"]))
        if (old["parent"] or TOP) != where:
            changes.append("Moved node %s from under %s to under %s." % (code, old["parent"] or TOP, where))
    noted = sum(1 for code, new in wanted.items() if code in tree["nodes"] and new.get("id") and tree["nodes"][code].get("id") != new["id"])
    if noted:
        changes.append("Noted the list's own id for %d unit%s already here, so that one whose code changes later can be told "
                       "from a new one." % (noted, "" if noted == 1 else "s"))
    return changes, sorted(code for code in tree["nodes"] if code not in wanted)


def recoded(tree, wanted):
    """Units the list now gives another code: [(id, the code here, the code in the list)].

    Nothing renames them.  Reading the list in makes the new code a node
    beside the old one, which keeps its sites and the people named on it,
    and this is how a person is told that the two are one unit.
    """
    here = {node["id"]: code for code, node in tree["nodes"].items() if node.get("id")}
    return sorted((new["id"], here[new["id"]], code) for code, new in wanted.items()
                  if new.get("id") in here and here[new["id"]] != code and here[new["id"]] not in wanted)


def apply_definition(tree, wanted):
    """Make the tree's nodes say what the list says.  Nodes the list does not have, staff, placed sites and a unit's welcome are left alone.

    The list has no loop in it and names no parent outside itself, and a
    node it does not have keeps the parent it had, so no loop can come of
    this whatever order the nodes were in before.
    """
    for code, node in wanted.items():
        # In place: a node keeps whatever else it holds, such as its unit's welcome.
        kept = tree["nodes"].setdefault(code, {})
        kept["name"], kept["parent"] = node["name"], node["parent"]
        if node.get("id"):
            kept["id"] = node["id"]


def strays(tree, entries):
    """Sites sitting in a unit nobody made a node for, on a host whose tree has nodes: [(domain, unit)].

    On a host with no nodes every unit is whatever an account name says, as
    before there was a tree, and nothing is a stray.
    """
    if not tree["nodes"]:
        return []
    found = []
    for entry in entries:
        code = node_of(tree, entry.get("domain"), entry.get("account"))
        if code != TOP and code not in tree["nodes"]:
            found.append((entry.get("domain"), code))
    return sorted(found)


def account_fits(tree, account):
    """Why a new site with this account name would not land on a node, as a sentence; None when it would.

    A host whose tree has no nodes takes any account, as before there was a
    tree.  Once it has them, a mistyped unit would otherwise make a unit of
    its own that nobody looks after.
    """
    if not tree["nodes"]:
        return None
    unit = unit_of(account)
    if unit is None:
        return ("The account %s has no unit in its name (the unit, an underscore, the group), so the site would sit at the "
                "top of the tree, beside the hosting team's own.  If that is where it belongs, say so: --under top." % account)
    if unit in tree["nodes"]:
        return None
    return ("The account %s puts the site in the unit %s, and this host's tree of units has no %s.  `site-tree` shows the "
            "units there are.  If the site belongs under one its account name does not say, add --under CODE.  If %s is a "
            "new unit, make it first: site-tree --node %s --name \"...\"." % (account, unit, unit, unit, unit))


def codes_no_account_starts_with(wanted):
    """Codes that cannot be the first half of an account name, so a site reaches them only by being placed."""
    return sorted(code for code in wanted if not ACCOUNT_START.match(code))
