"""Requests for a new site: asked for from the desk, read by a person on the hosting team.

Nothing here makes a site.  A request is somebody's wish written down: which
kind of site, the group's name, where it sits, whose it will be.  It waits
until a person on the hosting team has read it, and that person makes the
site with new-site, or asks a question, or says no.  The asker sees where it
stands on their own page of the desk.

    {
      "next": 3,
      "requests": [
        {"id": "R1", "at": "2026-12-08T09:00:00Z", "by": "sam@example.edu",
         "kind": "static", "name": "Coastal Sediments Group", "unit": "geo",
         "owner": "pat@example.edu", "helper": "", "note": "",
         "status": "waiting", "answer": "", "answered": "", "site": "",
         "reply": "", "replied": "", "ref": "HELP-20417"}
      ]
    }

"ref" is whatever the institution's own service desk calls the request this
came from, where it came from one: a ticket's number, kept as the asker's
words.  Most requests have none.

One kind asks for no site at all.  "listed" is a group whose site is hosted
somewhere else and wants it in the directory.  Such a request also carries
"address" (the site's front page, read by the same rules a listing is),
"line" (one line to print under its name) and, once it is answered,
"listing" (the listing made for it).  The hosting team opens the address
and lists it with site-listings; nothing here fetches it, or lists it.

"move" is a group whose site is somewhere else and wants it carried here.
It is a request for a site like any other, answered by naming the site that
was made, and it carries what the hosting team needs to plan the carrying:
"address" (where it is now, read by a listing's rules and never opened
here), "built" (what it is built with, as the asker understands it),
"move_by" (a day it has to be done by, or ""), "access" (they say someone
in the group can sign in to the old one as an administrator) and "redirect"
(they want links to the old address to keep working).

One more kind asks for no site either.  "help" is a person who has signed in
and says they look after the sites of a unit: a department's web person, a
college's communications office.  It carries the unit's code in "unit",
one short word for what they are there for in "label", and, once a lead
or the hosting team has answered, who answered ("answered_by", empty for
the hosting team) and the moment a yes counts ("counts").  Nothing here
names anyone: a yes is carried to the tree by whoever called, and the
tree makes a lead's yes wait a day.  A no has no words, and "other" is
the answer "you want a site of your own": it closes the request and the
person is shown the other form again.

Kept where only root can read it: it names people.  Every word in it that a
person typed is kept as plain text of a bounded length, and is shown to
anyone else only as that person's words.
"""

import contextlib
import datetime
import fcntl
import json
import os
import re

import site_access
import site_listings
import site_tree

REQUESTS_FILE = "/var/lib/research-web-hosting/site-requests.json"
LISTED = "listed"
HELP = "help"
MOVE = "move"
KINDS = ("static", "wordpress", "unsure", LISTED, HELP, MOVE)
# What a site to be moved here is built with, in the asker's understanding.  It decides how it comes over.
BUILT = ("wordpress", "files", "other", "unsure")
BUILT_WORDS = {"wordpress": "WordPress", "files": "plain files or a site generator",
               "other": "something else (a site builder, another system)", "unsure": "they are not sure"}
KIND_WORDS = {"static": "a site built from files", "wordpress": "a site written in the browser", "unsure": "not sure which kind yet",
              LISTED: "a site hosted somewhere else, to be listed in the directory",
              HELP: "to look after the sites of a unit",
              MOVE: "a site to move here from somewhere else"}
WAITING, QUESTION, APPROVED, MADE, DECLINED = "waiting", "question", "approved", "made", "declined"
# Two more ways a request to help ends: sent to the other door, and replaced by the asker's own newer one.
OTHER, WITHDRAWN = "other", "withdrawn"
STATUSES = (WAITING, QUESTION, APPROVED, MADE, DECLINED, OTHER, WITHDRAWN)
OPEN = (WAITING, QUESTION, APPROVED)
STATUS_WORDS = {WAITING: "Waiting", QUESTION: "We have a question", APPROVED: "Approved", MADE: "Made", DECLINED: "Declined",
                OTHER: "A site instead", WITHDRAWN: "Replaced by a newer request"}
HELP_NOTE_LIMIT = 300
HELP_PER_PERSON_PER_DAY = 3
HELP_PER_DAY = 60
YES, NO = "yes", "no"
NAME_LIMIT, UNIT_LIMIT, NOTE_LIMIT, ANSWER_LIMIT = 120, 80, 600, 600
REPLY_LIMIT = 600
REF_LIMIT = 40
OPEN_PER_PERSON = 3
PER_DAY = 30
KEPT = 500
ID = re.compile(r"\AR[1-9][0-9]{0,8}\Z")
MOMENT = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")
DAY = re.compile(r"\A\d{4}-\d{2}-\d{2}\Z")


def day(text):
    """A day as YYYY-MM-DD if it is one that exists, or ""."""
    if not isinstance(text, str) or not DAY.match(text.strip()):
        return ""
    try:
        datetime.date.fromisoformat(text.strip())
    except ValueError:
        return ""
    return text.strip()


class Refused(Exception):
    """A request or an answer the rules do not allow.  The message is a sentence for a person."""


class Unreadable(Exception):
    """The file is there and cannot be trusted whole."""


def plain(text, limit):
    """Words as one plain paragraph: no control characters, runs of space made one, cut to length."""
    if not isinstance(text, str):
        return ""
    return " ".join("".join(character if character.isprintable() or character.isspace() else " " for character in text).split())[:limit]


def empty():
    return {"next": 1, "requests": []}


def _one(raw):
    """A request as it is kept, or None if what was read is not one."""
    if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not ID.match(raw["id"]):
        return None
    by, owner = site_access.person(raw.get("by")), site_access.person(raw.get("owner"))
    helper = site_access.person(raw.get("helper")) if raw.get("helper") else ""
    if by is None or owner is None or helper is None:
        return None
    if raw.get("kind") not in KINDS or raw.get("status") not in STATUSES:
        return None
    if raw["kind"] != HELP and raw["status"] in (OTHER, WITHDRAWN):
        return None
    if not isinstance(raw.get("at"), str) or not MOMENT.match(raw["at"]):
        return None
    name = plain(raw.get("name"), NAME_LIMIT)
    if not name:
        return None
    site = raw.get("site") if isinstance(raw.get("site"), str) and site_access.DOMAIN.match(raw.get("site")) else ""
    answered = raw.get("answered") if isinstance(raw.get("answered"), str) and MOMENT.match(raw.get("answered")) else ""
    replied = raw.get("replied") if isinstance(raw.get("replied"), str) and MOMENT.match(raw.get("replied")) else ""
    kept = {"id": raw["id"], "at": raw["at"], "by": by, "kind": raw["kind"], "name": name, "unit": plain(raw.get("unit"), UNIT_LIMIT),
            "owner": owner, "helper": helper, "note": plain(raw.get("note"), NOTE_LIMIT), "status": raw["status"],
            "answer": plain(raw.get("answer"), ANSWER_LIMIT), "answered": answered, "site": site,
            "reply": plain(raw.get("reply"), REPLY_LIMIT), "replied": replied, "ref": plain(raw.get("ref"), REF_LIMIT)}
    if raw["kind"] == LISTED:
        # A request to list a site is nothing without the address it is about.
        try:
            kept["address"] = site_listings.address(raw.get("address"))[0]
        except site_listings.Refused:
            return None
        kept["line"] = plain(raw.get("line"), site_listings.LINE_LIMIT)
        listing = raw.get("listing")
        kept["listing"] = listing if isinstance(listing, str) and site_listings.ID.match(listing) else ""
    if raw["kind"] == MOVE:
        # A request to move a site is nothing without where the site is now.
        try:
            kept["address"] = site_listings.address(raw.get("address"))[0]
        except site_listings.Refused:
            return None
        kept.update(built=raw.get("built") if raw.get("built") in BUILT else "unsure", move_by=day(raw.get("move_by")),
                    access=raw.get("access") is True, redirect=raw.get("redirect") is True)
    if raw["kind"] == HELP:
        # A request to help is nothing without the unit it is about, and it never has a question.
        unit = raw.get("unit")
        if not isinstance(unit, str) or not (unit == site_tree.TOP or site_tree.CODE.match(unit)) or raw["status"] == QUESTION:
            return None
        label, answered_by, counts = raw.get("label", ""), raw.get("answered_by", ""), raw.get("counts", "")
        if not isinstance(label, str) or (label and not site_tree.LABEL.match(label)):
            return None
        if answered_by and site_access.person(answered_by) != answered_by:
            return None
        if not isinstance(counts, str) or (counts and not MOMENT.match(counts)):
            return None
        kept.update(unit=unit, label=label, answered_by=answered_by, counts=counts, note=plain(raw.get("note"), HELP_NOTE_LIMIT))
    return kept


def tidy(raw):
    data, dropped = empty(), []
    if not isinstance(raw, dict) or not isinstance(raw.get("requests", []), list):
        return data, ["the file does not hold requests"]
    seen = set()
    for entry in raw.get("requests", []):
        kept = _one(entry)
        if kept is None or kept["id"] in seen:
            dropped.append("a request could not be read")
            continue
        seen.add(kept["id"])
        data["requests"].append(kept)
    highest = max([int(one["id"][1:]) for one in data["requests"]] or [0])
    following = raw.get("next")
    data["next"] = max(highest + 1, following if isinstance(following, int) and not isinstance(following, bool) and 0 < following < 10 ** 9 else 1)
    return data, dropped


def load(path=REQUESTS_FILE):
    """The requests, and anything that had to be left out.  No file is none; a file that cannot be read raises."""
    try:
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
    except FileNotFoundError:
        return empty(), []
    except (OSError, ValueError, RecursionError) as problem:
        raise Unreadable("The requests for sites (%s) are there and cannot be read (%s).  Nothing was changed."
                         % (path, type(problem).__name__)) from None
    return tidy(raw)


def save(data, path=REQUESTS_FILE):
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
def changing(path=REQUESTS_FILE):
    """Change the requests under one lock, from reading to writing.  A file not read whole is never written over."""
    descriptor = os.open("%s.lock" % path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        data, dropped = load(path)
        if dropped:
            raise Unreadable("The requests for sites (%s) have %d entr(ies) that could not be read.  Nothing was changed.  "
                             "Repair the file by hand, keeping a copy of it as it is first." % (path, len(dropped)))
        before = json.dumps(data, sort_keys=True)
        yield data
        if json.dumps(data, sort_keys=True) != before:
            save(data, path)
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def ask(data, by, kind, name, unit, owner, helper, note, now, ref="", for_others=False, address="", line="", hosted=(),
        built="", move_by="", access=False, redirect=False):
    """Write a request down.  now is "YYYY-MM-DDTHH:MM:SSZ".  Returns the request; raises Refused with why not.

    for_others is for someone whose work is asking on other people's behalf,
    as the host names them: they are not held to a few open requests of
    their own.  The count for the whole day holds for everyone.

    address and line are for the one kind that asks for no site: a site
    hosted somewhere else, to be listed.  The address is read by the rules a
    listing's is, here, so that what the hosting team is asked to open is
    already one a listing could have.  hosted is the names of the sites on
    this host, which list themselves.

    built, move_by, access and redirect are for a site to be moved here:
    what it is built with, a day it has to be done by, whether someone can
    sign in to the old one, and whether old links should keep working.
    Each is the asker's word, for the hosting team to check.
    """
    who = site_access.person(by)
    if who is None:
        raise Refused("A request comes from a person with an address.")
    if kind not in KINDS or kind == HELP:
        raise Refused("Say which kind of site: built from files, written in the browser, one to move here, or not sure yet.")
    name = plain(name, NAME_LIMIT)
    if len(name) < 3:
        raise Refused("A request needs the group's name, as it should appear on the site.")
    whose = site_access.person(owner) if owner else who
    if whose is None:
        raise Refused("The person who leads the group is given by their address: plain letters, digits and . _ + - before the @.")
    helping = ""
    if helper:
        helping = site_access.person(helper)
        if helping is None:
            raise Refused("Whoever will do the day-to-day work is given by their address, or left out.")
    if helping == whose:
        # The owner is already everything a second person could be.
        helping = ""
    where = about = ""
    if kind == LISTED:
        try:
            where, host = site_listings.address(address)
        except site_listings.Refused as refusal:
            raise Refused(str(refusal)) from None
        if host in {str(one).strip().lower() for one in hosted}:
            raise Refused("%s is a site on this host.  It lists itself, from its own settings, once it is launched." % host)
        if isinstance(line, str) and len(" ".join(line.split())) > site_listings.LINE_LIMIT:
            raise Refused("That line is longer than %d characters.  It is one line under the name, not a paragraph."
                          % site_listings.LINE_LIMIT)
        about = plain(line, site_listings.LINE_LIMIT)
        if any(one["kind"] in (LISTED, MOVE) and one["status"] in OPEN and one["address"] == where for one in data["requests"]):
            raise Refused("%s has been asked for already, and is waiting for the hosting team." % where)
        # Nobody manages a listing with its owner: there is nothing here to sign in to.
        helping = ""
    moving = {}
    if kind == MOVE:
        try:
            where, host = site_listings.address(address)
        except site_listings.Refused as refusal:
            raise Refused(str(refusal)) from None
        if host in {str(one).strip().lower() for one in hosted}:
            raise Refused("%s is a site on this host already.  There is nothing to move." % host)
        if built not in BUILT:
            raise Refused("Say what it is built with: WordPress, plain files, something else, or not sure.")
        if move_by and not day(move_by):
            raise Refused("The date it has to move by is a day: year, month and day.")
        if any(one["kind"] in (LISTED, MOVE) and one["status"] in OPEN and one["address"] == where for one in data["requests"]):
            raise Refused("%s has been asked about already, and is waiting for the hosting team." % where)
        moving = {"address": where, "built": built, "move_by": day(move_by), "access": access is True, "redirect": redirect is True}
    # Asking to help a unit is another door with its own counts; it takes nothing from these.
    if not for_others and len([one for one in data["requests"]
                               if one["by"] == who and one["status"] in OPEN and one["kind"] != HELP]) >= OPEN_PER_PERSON:
        raise Refused("You have %d requests waiting already.  The hosting team will answer those first." % OPEN_PER_PERSON)
    if len([one for one in data["requests"] if one["at"][:10] == now[:10] and one["kind"] != HELP]) >= PER_DAY:
        raise Refused("%d sites have been asked for today, which is as many as the hosting team reads in a day.  Ask again tomorrow." % PER_DAY)
    made = {"id": "R%d" % data["next"], "at": now, "by": who, "kind": kind, "name": name, "unit": plain(unit, UNIT_LIMIT),
            "owner": whose, "helper": helping, "note": plain(note, NOTE_LIMIT), "status": WAITING, "answer": "", "answered": "", "site": "",
            "reply": "", "replied": "", "ref": plain(ref, REF_LIMIT)}
    if kind == LISTED:
        made.update(address=where, line=about, listing="")
    made.update(moving)
    return _keep(data, made)


def _keep(data, made):
    data["next"] += 1
    data["requests"].append(made)
    # The oldest answered ones go first when the file is full; one still open is never dropped.
    while len(data["requests"]) > KEPT:
        closed = next((one for one in data["requests"] if one["status"] not in OPEN), None)
        if closed is None:
            break
        data["requests"].remove(closed)
    return made


# Asking to look after a unit's sites.
#
# Anyone the institution's sign-in lets through can ask, of any unit: what a
# person is shown for having asked is no more than the public directory
# prints, so the asking needs no policing, only counting.  What a yes adds
# is everything else, and that is why who may say it is checked here and a
# lead's yes waits a day in the tree.

def ask_help(data, by, unit, label, note, now, tree, sites=()):
    """A signed-in person says they look after a unit's sites.  Returns the request and the one it replaced, or None.

    One such request is open for a person at a time.  Asking again while
    the first still waits replaces it, quietly: nobody is told twice, so
    asking and asking again is no way to write to every lead on the tree.

    This door is for support staff who have nothing here yet.  `sites` is
    what the host knows this person to be on already; the caller reads it
    from the host's own record, never from the page.  Someone on a site
    helps another group by being added to that group's site by its owner,
    and a support person who also has a site is named by the hosting team.
    """
    who = site_access.person(by)
    if who is None or not isinstance(now, str) or not MOMENT.match(now):
        raise Refused("A request comes from a person with an address.")
    if sites:
        raise Refused("You are on a site here already.  To help with another group's site, ask its owner to add you to it.  "
                      "If looking after a unit's sites is your work, the hosting team can name you.")
    code = unit.strip().lower() if isinstance(unit, str) else ""
    if not (code == site_tree.TOP or code in tree["nodes"]):
        raise Refused("Say which unit, from the ones this host has.")
    if who in tree["staff"].get(code, []):
        raise Refused("You are named on %s already." % site_tree.name_of(tree, code))
    word = label.strip().lower() if isinstance(label, str) else ""
    if word and not site_tree.LABEL.match(word):
        raise Refused("What you are there for is one short word: letters, digits and hyphens, starting with a letter.")
    if isinstance(note, str) and len(" ".join(note.split())) > HELP_NOTE_LIMIT:
        raise Refused("A note is up to %d characters." % HELP_NOTE_LIMIT)
    mine = [one for one in data["requests"] if one["kind"] == HELP and one["by"] == who]
    if any(one["status"] == APPROVED for one in mine):
        raise Refused("Someone has already said yes to you, and it counts within a day.  Ask about another unit after that.")
    if len([one for one in mine if one["at"][:10] == now[:10]]) >= HELP_PER_PERSON_PER_DAY:
        raise Refused("You have asked %d times today.  Ask again tomorrow." % HELP_PER_PERSON_PER_DAY)
    if len([one for one in data["requests"] if one["kind"] == HELP and one["at"][:10] == now[:10]]) >= HELP_PER_DAY:
        raise Refused("As many people have asked today as are read in a day.  Ask again tomorrow.")
    replaced = next((one for one in mine if one["status"] == WAITING), None)
    if replaced is not None:
        replaced["status"], replaced["answered"] = WITHDRAWN, now
    made = {"id": "R%d" % data["next"], "at": now, "by": who, "kind": HELP, "name": plain(site_tree.name_of(tree, code), NAME_LIMIT) or code,
            "unit": code, "owner": who, "helper": "", "note": plain(note, HELP_NOTE_LIMIT), "status": WAITING, "answer": "",
            "answered": "", "site": "", "reply": "", "replied": "", "ref": "", "label": word, "answered_by": "", "counts": ""}
    return _keep(data, made), replaced


def answer_help(data, identifier, answer, now, tree, by=None, label=None):
    """Yes, no, or "you want a site of your own", to someone who asked to help.  Returns the request.

    by is a lead answering from the desk, and None is the hosting team at
    the host.  A lead has to lead that unit or one over it, and never
    answers their own request: otherwise one forged lead is both sides.
    A lead's yes is "approved", with the moment it counts; the caller
    hands it to the tree, which keeps it waiting.  The hosting team's yes
    is "made" at once, and the caller names the person.  A yes may change
    the label the person offered.
    """
    one = find(data, identifier if isinstance(identifier, str) and ID.match(identifier) else "")
    if one["kind"] != HELP:
        raise Refused("%s is not a request to help.  Answer it with --approve, --made, --question or --decline." % one["id"])
    if answer not in (YES, NO, OTHER):
        raise Refused("An answer is yes, no, or a site of their own instead.")
    if one["status"] != WAITING:
        raise Refused("%s was already answered: %s." % (one["id"], STATUS_WORDS[one["status"]].lower()))
    if not isinstance(now, str) or not MOMENT.match(now):
        raise Refused("The time of answering could not be read.")
    code = one["unit"]
    if not (code == site_tree.TOP or code in tree["nodes"]):
        raise Refused("%s asks about a unit this host no longer has.  Say no, and they can ask again." % one["id"])
    lead = ""
    if by is not None:
        lead = site_access.person(by)
        if lead is None or not site_tree.may_name(tree, lead, code):
            raise Refused("Only a lead of %s, or of a unit over it, or the hosting team, answers this." % site_tree.name_of(tree, code))
        if lead == one["by"]:
            raise Refused("Nobody answers their own request.  It waits for a lead over you, or for the hosting team.")
    if answer == YES:
        if label is not None:
            word = label.strip().lower() if isinstance(label, str) else None
            if word is None or (word and not site_tree.LABEL.match(word)):
                raise Refused("A label is one short word: letters, digits and hyphens, starting with a letter.")
            one["label"] = word
        if one["by"] in tree["staff"].get(code, []):
            raise Refused("%s is named on %s already.  Say no to close this." % (one["by"], site_tree.name_of(tree, code)))
        if lead:
            one["status"], one["counts"] = APPROVED, site_tree.counts_from({"asked": now})
        else:
            one["status"] = MADE
    else:
        one["status"] = DECLINED if answer == NO else OTHER
    one["answered"], one["answered_by"] = now, lead
    return one


def help_named(data, address, unit, now):
    """A yes that was waiting in the tree has counted: the request is done.  Returns it, or None if there was none."""
    return _close_approved(data, address, unit, MADE, now)


def help_let_go(data, address, unit, now):
    """A yes that was waiting in the tree was taken back, or lapsed: the request ends as a no.  Returns it, or None."""
    return _close_approved(data, address, unit, DECLINED, now)


def _close_approved(data, address, unit, status, now):
    who = site_access.person(address)
    for one in data["requests"]:
        if one["kind"] == HELP and one["status"] == APPROVED and one["by"] == who and one["unit"] == unit:
            one["status"], one["answered"] = status, now
            return one
    return None


def settle_help(data, tree, now):
    """Bring every yes that is waiting level with the tree: [(the request, "named" or "let go")].

    A lead's yes waits a day in the tree.  When the day is over the person
    is named there, and the request is done.  If the naming was taken back,
    or lapsed because whoever said yes no longer leads, it is in the tree
    no more and the request ends as a no.  The tree is what is true: this
    reads it, and the tree never reads this.
    """
    settled = []
    for one in data["requests"]:
        if one["kind"] != HELP or one["status"] != APPROVED:
            continue
        who, code = one["by"], one["unit"]
        if who in tree["staff"].get(code, []):
            one["status"], one["answered"] = MADE, now
            settled.append((one, "named"))
        elif not any(waiting["address"] == who and waiting["node"] == code for waiting in tree["pending"]):
            one["status"], one["answered"] = DECLINED, now
            settled.append((one, "let go"))
    return settled


def let_go_since(data, since, now):
    """Close every request to help asked on or after a day and still open: [the requests].  For after a desk was broken into.

    One that waits would otherwise stay on a lead's page for an honest
    lead to say yes to; one with a yes waiting is let go in the tree by
    the tree's own undo, and ends here the same way.  Nobody is written
    to.  Whoever really asked can ask again.
    """
    if not isinstance(since, str) or not DAY.match(since):
        raise Refused("Since which day, as YYYY-MM-DD?")
    closed = []
    for one in data["requests"]:
        if one["kind"] == HELP and one["status"] in (WAITING, APPROVED) and one["at"][:10] >= since:
            one["status"], one["answered"] = DECLINED, now
            closed.append(one)
    return closed


def asking(data, tree, lead):
    """The requests to help that this lead may answer, oldest first: those for a unit they lead or one beneath, not their own."""
    who = site_access.person(lead)
    return [one for one in data["requests"]
            if one["kind"] == HELP and one["status"] == WAITING and who and one["by"] != who
            and (one["unit"] == site_tree.TOP or one["unit"] in tree["nodes"]) and site_tree.may_name(tree, who, one["unit"])]


def asked_unit(data, address):
    """The unit a person has asked to help and not yet been answered about, or waits a day for: its code, or ""."""
    who = site_access.person(address)
    for one in data["requests"]:
        if one["kind"] == HELP and one["by"] == who and one["status"] in (WAITING, APPROVED):
            return one["unit"]
    return ""


def find(data, identifier):
    for one in data["requests"]:
        if one["id"] == identifier:
            return one
    raise Refused("There is no request %s." % (identifier,))


def answer(data, identifier, status, say, now, site="", listing=""):
    """The hosting team's answer.  Returns a sentence saying what changed.

    A request for a site is ended by naming the site that was made for it;
    a request to list one, by naming the listing.  Neither takes the other.
    """
    one = find(data, identifier)
    if one["kind"] == HELP:
        raise Refused("%s asks to help a unit, not for a site.  Its answer is yes, no, or a site of their own instead." % one["id"])
    if status not in (QUESTION, APPROVED, MADE, DECLINED):
        raise Refused("An answer is a question, an approval, a site that was made, or a no.")
    if one["status"] in (MADE, DECLINED):
        raise Refused("%s was already answered: %s." % (one["id"], STATUS_WORDS[one["status"]].lower()))
    say = plain(say, ANSWER_LIMIT)
    if status in (QUESTION, DECLINED) and not say:
        raise Refused("Say it in words the person can act on: --say \"...\".")
    if status == MADE and one["kind"] == LISTED:
        if site:
            raise Refused("%s asks for a listing, not a site: list it with site-listings, then say --listed with the listing's id." % one["id"])
        if not isinstance(listing, str) or not site_listings.ID.match(listing):
            raise Refused("Say which listing was made for it: its id, as site-listings printed it.")
        one["listing"] = listing
    elif status == MADE:
        if listing:
            raise Refused("%s asks for a site, not a listing: --made with the site's address." % one["id"])
        if not isinstance(site, str) or not site_access.DOMAIN.match(site):
            raise Refused("Say which site was made for it: its address.")
        one["site"] = site
    if status == QUESTION:
        # A new question; what was said to the last one is in the log, and no longer the answer to this.
        one["reply"], one["replied"] = "", ""
    one["status"], one["answer"], one["answered"] = status, say, now
    if status == MADE and one["kind"] == LISTED:
        return "%s (%s, asked for by %s) is now: listed, as %s" % (one["id"], one["name"], one["by"], listing)
    return "%s (%s, asked for by %s) is now: %s%s" % (one["id"], one["name"], one["by"], STATUS_WORDS[status].lower(),
                                                      ", at %s" % site if status == MADE else "")


def reply(data, identifier, by, say, now):
    """The asker's answer to a question from the hosting team.  The request goes back to waiting for a person.

    Only while a question is open, and only from whoever asked or whoever
    the site will belong to.  Returns a sentence saying what changed.
    """
    one = find(data, identifier if isinstance(identifier, str) and ID.match(identifier) else "")
    who = site_access.person(by)
    if who is None or who not in (one["by"], one["owner"]):
        raise Refused("Only whoever asked for %s, or whoever the site will belong to, answers a question about it." % one["id"])
    if one["status"] != QUESTION:
        raise Refused("%s has no question waiting for an answer." % one["id"])
    if isinstance(say, str) and len(" ".join(say.split())) > REPLY_LIMIT:
        raise Refused("An answer is up to %d characters." % REPLY_LIMIT)
    say = plain(say, REPLY_LIMIT)
    if not say:
        raise Refused("An answer is words.")
    one["reply"], one["replied"], one["status"] = say, now, WAITING
    return "%s (%s): %s answered the question; it is waiting for the hosting team again" % (one["id"], one["name"], who)


def of(data, address):
    """The requests one person asked for or is named as the owner of, newest first."""
    who = site_access.person(address)
    return [one for one in reversed(data["requests"]) if who and who in (one["by"], one["owner"])]


def unanswered(data):
    """What the hosting team still has to read or act on, oldest first."""
    return [one for one in data["requests"] if one["status"] in OPEN]
