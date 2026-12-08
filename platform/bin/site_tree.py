"""The tree of units on this host: where each site sits, and who looks after each part.

Three things are kept, in one root-only file:

    nodes   a short code, a name, and the node it sits under
    sites   a site's address and the node it has been placed under
    staff   for a node, the addresses of the people who look after everything under it

    {
      "nodes": {"eng": {"name": "College of Engineering", "parent": ""},
                "ece": {"name": "Electrical and Computer Engineering", "parent": "eng"}},
      "sites": {"lab.example.edu": "ece"},
      "staff": {"eng": ["pat@example.edu"], "top": ["webteam@example.edu"]}
    }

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


def empty():
    return {"nodes": {}, "sites": {}, "staff": {}}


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
            raise ValueError("A node needs a name people will recognise.")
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


def add_staff(tree, address, on):
    address = (address or "").strip().lower()
    if not EMAIL.match(address):
        raise ValueError("%r is not an address." % address)
    code = _code(on, None, allow_top=True)
    if code != TOP and code not in tree["nodes"]:
        raise ValueError("There is no node %s.  Make it first: site-tree --node %s --name \"...\"." % (code, code))
    people = set(tree["staff"].get(code, []))
    if address in people:
        raise ValueError("%s is already named on %s." % (address, code))
    people.add(address)
    tree["staff"][code] = sorted(people)
    return "%s is now named on %s, and is shown every site under it." % (address, code)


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
    if not gone:
        raise ValueError("%s is not named on %s." % (address, on or "any node"))
    return "%s is no longer named on %s." % (address, ", ".join(gone))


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
        codes[ident] = code
        wanted[code] = {"name": name, "parent": ""}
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
    return changes, sorted(code for code in tree["nodes"] if code not in wanted)


def apply_definition(tree, wanted):
    """Make the tree's nodes say what the list says.  Nodes the list does not have, staff and placed sites are left alone.

    The list has no loop in it and names no parent outside itself, and a
    node it does not have keeps the parent it had, so no loop can come of
    this whatever order the nodes were in before.
    """
    for code, node in wanted.items():
        tree["nodes"][code] = {"name": node["name"], "parent": node["parent"]}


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
