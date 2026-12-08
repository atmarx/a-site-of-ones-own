"""Who stands where on each site: the hosting team's own record.

One root-only file holds, for every site, the people who may work on it and
at which of three levels:

    owner       the person the site belongs to: a faculty member, a group's
                lead.  Full say over the site's content, and the only one who
                may invite anyone else.
    approver    invited by the owner.  May decide: publishes, as the owner does.
    proposer    invited by the owner.  May draft and suggest; cannot publish.

    {
      "sites": {
        "lab.example.edu": {
          "pat@example.edu": "owner",
          "sam@example.edu": "approver",
          "lee@example.edu": "proposer"
        }
      }
    }

A person is an email address, lower case, as everywhere else on the platform.

Why a record at all, when each site already has a list of its own users?
Because that list is the site's, and a site that has been broken into can
write anything in it.  A page that showed each person "your sites" from the
sites' own lists would let any site put itself in front of anyone.  This is
written only by root's tools, when a site is made and when someone is let in
or taken out, and every change is logged.  The site's own list follows this
record; it is never read back into it.

Nothing here touches a site or decides what WordPress allows.  This is the
list and its rules.  site-access changes it and carries each change out on
the site; desk-refresh reads it to cut what each person is shown.
"""

import contextlib
import fcntl
import json
import os
import re

ACCESS_FILE = "/etc/research-web-hosting-access.json"
OWNER, APPROVER, PROPOSER = "owner", "approver", "proposer"
LEVELS = (OWNER, APPROVER, PROPOSER)
INVITED = (APPROVER, PROPOSER)
# What each level is on the site itself.  An approver and an owner are the same
# to WordPress; the difference between them is kept here, where a site cannot
# change it: only the owner invites.
WORDPRESS_ROLE = {OWNER: "editor", APPROVER: "editor", PROPOSER: "proposer"}
# One owner to a site.  Whether a site may have two is the institution's to
# decide; the file can hold it, and this is the only line that says no.
OWNERS_PER_SITE = 1
PEOPLE_PER_SITE = 50
# What an address may be.  An invited person's address is the owner's words:
# it is shown to other people and handed to the command that makes the
# account.  So it is refused here unless it is plain, and no page or tool
# after this has to be careful with it.  \Z, not $: $ also matches before a
# final newline.
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_HOST = r"%s(?:\.%s)+" % (_LABEL, _LABEL)
DOMAIN = re.compile(r"\A%s\Z" % _HOST)
EMAIL = re.compile(r"\A[a-z0-9](?:[a-z0-9._+-]{0,62}[a-z0-9_+-])?@(%s)\Z" % _HOST)


class Refused(Exception):
    """A change the rules do not allow.  The message is a sentence for a person."""


class Unreadable(Exception):
    """The file is there and cannot be trusted whole.  Never the same thing as an empty record."""


def empty():
    return {"sites": {}}


def person(address):
    """An address as the record keeps it, or None if it is not one."""
    if not isinstance(address, str):
        return None
    address = address.strip(" \t\r\n").lower()
    return address if len(address) <= 254 and EMAIL.match(address) else None


def ending(address):
    """The part of an address after the @, or None."""
    who = person(address)
    return who.split("@", 1)[1] if who else None


def tidy(raw):
    """A record from whatever was read, keeping only what has the right shape.

    Returns (record, [what was left out]).  A file edited by hand and got
    wrong must not give anyone a standing they were not given.
    """
    record, dropped = empty(), []
    if not isinstance(raw, dict) or not isinstance(raw.get("sites", {}), dict):
        return record, ["the file does not hold a record of access"]
    for domain, people in raw.get("sites", {}).items():
        if not isinstance(domain, str) or len(domain) > 253 or not DOMAIN.match(domain) or not isinstance(people, dict):
            dropped.append("the entry for %r could not be read" % (domain,))
            continue
        kept, owners = {}, 0
        for address, level in sorted(people.items(), key=lambda item: str(item[0])):
            who = person(address)
            if who is None or level not in LEVELS:
                dropped.append("on %s, %r as %r could not be read" % (domain, address, level))
                continue
            if who in kept:
                dropped.append("on %s, %s is written twice; the second, as %s, was left out" % (domain, who, level))
                continue
            if level == OWNER:
                owners += 1
                if owners > OWNERS_PER_SITE:
                    dropped.append("%s named more than one owner; %s was left out" % (domain, who))
                    continue
            kept[who] = level
        if kept:
            record["sites"][domain] = kept
    return record, dropped


def load(path=ACCESS_FILE):
    """The record on this host, and anything in the file that had to be left out.

    No file at all is an empty record: a new host.  A file that is there and
    cannot be read is not: it raises Unreadable, so that no caller can take
    "I could not read who is on your sites" for "nobody is".
    """
    try:
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
    except FileNotFoundError:
        return empty(), []
    except (OSError, ValueError, RecursionError) as problem:
        raise Unreadable("The record of who stands where (%s) is there and cannot be read (%s).  Nothing was changed.  "
                         "Repair it by hand, keeping a copy of it as it is first." % (path, type(problem).__name__)) from None
    return tidy(raw)


@contextlib.contextmanager
def changing(path=ACCESS_FILE):
    """Change the record: `with changing() as record:` and alter it; it is saved when the block ends.

    Every change goes through here, for two reasons.  One lock is held from
    the reading to the writing, so two changes at once cannot each save over
    the other.  And the file must have been read whole: if it cannot be read,
    or if any line of it had to be left out, this raises Unreadable and
    writes nothing.  Saving a record that was only partly read would quietly
    take people off sites, and a tool that then made the sites follow the
    record would finish the job.

    Nothing is saved if the block raises, or if it changed nothing.
    """
    descriptor = os.open("%s.lock" % path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        record, dropped = load(path)
        if dropped:
            raise Unreadable("The record of who stands where (%s) has %d line(s) that could not be read: %s.  Nothing was "
                             "changed.  Repair it by hand, keeping a copy of it as it is first."
                             % (path, len(dropped), "; ".join(dropped[:5])))
        before = json.dumps(record, sort_keys=True)
        yield record
        if json.dumps(record, sort_keys=True) != before:
            save(record, path)
    finally:
        # Unlocked by name, not only by closing: a lock outlives a close for
        # as long as any copy of the descriptor is open somewhere.
        with contextlib.suppress(OSError):
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)


def save(record, path=ACCESS_FILE):
    """Write the record whole, readable by root alone: it names people."""
    temporary = "%s.new" % path
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


def standing(record, domain, address):
    """The level a person holds on a site, or None."""
    who = person(address)
    return record["sites"].get(domain, {}).get(who) if who else None


def owner_of(record, domain):
    """The site's owner, or None if nobody has been named."""
    for who, level in sorted(record["sites"].get(domain, {}).items()):
        if level == OWNER:
            return who
    return None


def people_of(record, domain):
    """Everyone on a site, by level: {"owner": [...], "approver": [...], "proposer": [...]}."""
    found = {level: [] for level in LEVELS}
    for who, level in sorted(record["sites"].get(domain, {}).items()):
        found[level].append(who)
    return found


def sites_of(record, address):
    """Every site a person stands on, and at which level: {domain: level}."""
    who = person(address)
    if who is None:
        return {}
    return {domain: people[who] for domain, people in sorted(record["sites"].items()) if who in people}


def everyone(record):
    """Every person named anywhere in the record."""
    return sorted({who for people in record["sites"].values() for who in people})


def _site(domain):
    if not isinstance(domain, str) or len(domain) > 253 or not DOMAIN.match(domain):
        raise Refused("Not a site's address: %r" % (domain,))
    return domain


def _who(address):
    who = person(address)
    if who is None:
        raise Refused("Not an email address this record will take: %r.  Plain letters, digits and . _ + - before the @, "
                      "and a host name after it." % (address,))
    return who


def name_owner(record, domain, address):
    """Make a person the site's owner.  Only the hosting team does this, at the host.

    Whoever was the owner before becomes an approver: they keep what they
    could do and lose the right to invite.  Taking them off the site is a
    separate, deliberate step.  Returns what changed, as sentences.
    """
    domain, who = _site(domain), _who(address)
    people = record["sites"].setdefault(domain, {})
    changes = []
    before = owner_of(record, domain)
    if before == who:
        return changes
    if before:
        people[before] = APPROVER
        changes.append("%s was the owner of %s and is now an approver" % (before, domain))
    was = people.get(who)
    people[who] = OWNER
    changes.append("%s is now the owner of %s%s" % (who, domain, " (was %s)" % was if was else ""))
    return changes


def may_invite(record, domain, by):
    """None if this person may invite to this site, else why not, as a sentence."""
    if standing(record, domain, by) == OWNER:
        return None
    if owner_of(record, domain) is None:
        return "%s has no owner on record, so nobody can invite anyone to it yet.  The hosting team names one." % domain
    return "Only the owner of %s may invite someone to it or take someone off it." % domain


def invite(record, domain, address, level, by=None, endings=None):
    """Let a person in as an approver or a proposer.

    by is the address of whoever asked.  None means the hosting team, at the
    host, who may let in anyone.  Anyone else must be the site's owner, and
    an owner may invite only addresses at the institution: those whose part
    after the @ is one of `endings`, or, where the institution has named
    none, the same as the owner's own.  Until this existed only the hosting
    team decided who had an account; an owner inviting any address at all
    would be an account for someone the institution has never heard of.
    Returns what changed.
    """
    domain, who = _site(domain), _who(address)
    if level not in INVITED:
        raise Refused("A person is invited as an approver or a proposer, not as %s." % (level,))
    if by is not None:
        reason = may_invite(record, domain, by)
        if reason:
            raise Refused(reason)
        allowed = sorted({str(one).strip().lower().lstrip("@") for one in (endings or []) if str(one).strip()}) or [ending(by)]
        if ending(who) not in allowed:
            raise Refused("%s is not an address an owner can invite here: only addresses ending in %s.  For someone "
                          "elsewhere, ask the hosting team." % (who, " or ".join("@" + one for one in allowed)))
    people = record["sites"].setdefault(domain, {})
    was = people.get(who)
    if was == OWNER:
        raise Refused("%s is the owner of %s.  An owner is not invited to their own site." % (who, domain))
    if was == level:
        return []
    if was is None and len(people) >= PEOPLE_PER_SITE:
        raise Refused("%s already has %d people on it, which is as many as one site takes." % (domain, PEOPLE_PER_SITE))
    people[who] = level
    if was:
        return ["%s was %s on %s and is now %s" % (who, _a(was), domain, _a(level))]
    return ["%s is now %s on %s" % (who, _a(level), domain)]


def take_off(record, domain, address, by=None):
    """Take an approver or a proposer off a site.  The owner is not taken off; a new one is named instead."""
    domain, who = _site(domain), _who(address)
    if by is not None:
        reason = may_invite(record, domain, by)
        if reason:
            raise Refused(reason)
    people = record["sites"].get(domain, {})
    was = people.get(who)
    if was is None:
        return []
    if was == OWNER:
        raise Refused("%s is the owner of %s.  The hosting team names a new owner; an owner is not simply removed." % (who, domain))
    del people[who]
    if not people:
        record["sites"].pop(domain, None)
    return ["%s is no longer %s on %s" % (who, _a(was), domain)]


def forget(record, domain):
    """A site that has been removed leaves the record.  Returns whether anything was there."""
    return record["sites"].pop(domain, None) is not None


def renamed(record, old, new):
    """A site that changed its address keeps its people."""
    old, new = _site(old), _site(new)
    if old not in record["sites"]:
        return False
    if new in record["sites"]:
        raise Refused("%s already has people on record; it cannot take %s's as well." % (new, old))
    record["sites"][new] = record["sites"].pop(old)
    return True


def _a(level):
    return "an %s" % level if level[0] in "aeiou" else "a %s" % level
