"""Root's count of the letters the host writes after something asked at the desk.

When a lead asks at the desk for someone to be named on a unit, the host
writes to the person named, to the lead who asked, and to every lead over
that unit.  When someone asks to help look after a unit's sites, it writes
to that unit's leads.  It sends these on its own, under its own name, to
any address at the institution.  A desk that had been broken into could
ask as fast as it liked, and one ask is a letter to the person and one
more for every lead over the unit.  So the letters are counted, and not
only the asks:

  - at most PER_HOUR in an hour, across the whole host;
  - one of a kind to one person in a day, so nobody is written to again
    and again by asking, taking back and asking again.

A letter over either is not sent.  It is written down here as held back,
and the morning report says so.  Nothing it was about is undone: the ask
is still on record, and a naming asked from the desk waits a day before
it counts whatever happens to its letters.

Only letters that follow something asked at the desk are counted.  What
the hosting team does at the host is theirs, and is said to them as they
do it.

The file keeps a day and no more.  It is root's alone: it names people.
"""

import datetime
import json
import os
from pathlib import Path

import site_access

FILE = Path("/var/lib/research-web-hosting/letters.json")
PER_HOUR = 40
# What a letter can be about.  A letter of any other kind is not counted, and is sent.
ASKED, TAKEN_BACK, TAKEN_OFF, HELP, ANSWERED = "asked", "taken-back", "taken-off", "help", "answered"
KINDS = (ASKED, TAKEN_BACK, TAKEN_OFF, HELP, ANSWERED)
MOMENT = "%Y-%m-%dT%H:%M:%SZ"
HOUR, DAY = "hour", "day"
WHY = {HOUR: "the host had sent its %d letters for the hour" % PER_HOUR,
       DAY: "they were sent one of the same kind within a day"}
# More lines than this in a day is not a count any more.  The newest are kept.
KEPT = 5000


def _moment(now):
    return now.astimezone(datetime.timezone.utc).strftime(MOMENT)


def _age(one, now):
    """Seconds since a line was written, or None if its time cannot be read."""
    try:
        at = datetime.datetime.strptime(one.get("at", ""), MOMENT).replace(tzinfo=datetime.timezone.utc)
    except (ValueError, TypeError, AttributeError):
        return None
    return (now - at).total_seconds()


def load(now, path=None):
    """The letters sent and held back in the day before now.  No file is none; a line that cannot be read is passed over."""
    try:
        with open(str(path or FILE), encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError):
        return []
    lines = []
    for one in raw.get("letters", []) if isinstance(raw, dict) and isinstance(raw.get("letters"), list) else []:
        if not isinstance(one, dict) or one.get("kind") not in KINDS or one.get("held", "") not in ("", HOUR, DAY):
            continue
        to, age = site_access.person(one.get("to")), _age(one, now)
        if to and age is not None and 0 <= age < 86400:
            lines.append({"at": one["at"], "to": to, "kind": one["kind"], "held": one.get("held", "")})
    return lines[-KEPT:]


def save(lines, path=None):
    """Write the day's letters where only root reads them, whole or not at all."""
    target = str(path or FILE)
    os.makedirs(os.path.dirname(target), mode=0o700, exist_ok=True)
    beside = "%s.%d.new" % (target, os.getpid())
    descriptor = os.open(beside, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump({"letters": lines[-KEPT:]}, handle, indent=0, sort_keys=True)
        handle.write("\n")
    os.replace(beside, target)


def may(lines, to, kind, now):
    """"" if this letter may be sent now, or why it may not: DAY or HOUR."""
    who = site_access.person(to)
    sent = [one for one in lines if not one["held"]]
    if any(one["to"] == who and one["kind"] == kind for one in sent):
        return DAY
    if len([one for one in sent if (_age(one, now) or 0) < 3600]) >= PER_HOUR:
        return HOUR
    return ""


def told(to, kind, now, path=None):
    """Whether this person was sent a letter of this kind in the day before now."""
    who = site_access.person(to)
    return any(one["to"] == who and one["kind"] == kind and not one["held"] for one in load(now, path))


def held_back(now, path=None):
    """The letters not sent in the day before now: [(to, kind, why)], the oldest first.  For the morning report."""
    return [(one["to"], one["kind"], one["held"]) for one in load(now, path) if one["held"]]


def deliver(letters, send, kind="", now=None, path=None):
    """Hand each letter to send, one person at a time: [what to say about it].

    send takes (to, subject, words) and returns something with a
    returncode as send-mail gives it: 0 sent, 3 this host has no relay,
    anything else not sent, with the reason last in stderr.

    With a kind from KINDS and a time, the letters are counted, and one
    over a limit is held back and said.  A letter that could not be sent
    never undoes the change it is about; it is said, so whoever made the
    change can tell the person themselves.  A host with no mail relay
    tells nobody, and counts nothing.
    """
    counted = kind in KINDS and now is not None
    lines = load(now, path) if counted else []
    told_now, failed, kept = [], [], []
    for to, subject, words in letters:
        why = may(lines, to, kind, now) if counted else ""
        if why:
            lines.append({"at": _moment(now), "to": site_access.person(to) or "", "kind": kind, "held": why})
            kept.append("%s (%s)" % (to, WHY[why]))
            continue
        sent = send(to, subject, words)
        if sent.returncode == 0:
            told_now.append(to)
            if counted:
                lines.append({"at": _moment(now), "to": site_access.person(to) or "", "kind": kind, "held": ""})
        elif sent.returncode == 3:
            return ["Nobody was told by mail: this host has no mail relay.  Tell them yourself."]
        else:
            failed.append("%s (%s)" % (to, ((sent.stderr or "").strip().splitlines() or ["no reason given"])[-1]))
    said = []
    if told_now:
        said.append("Told by mail: %s." % ", ".join(told_now))
    if failed:
        said.append("NOT told by mail, so tell them yourself: %s." % "; ".join(failed))
    if kept:
        said.append("Held back and not sent: %s.  Nothing it was about is undone, and the morning report will say so." % "; ".join(kept))
    if counted and (told_now or kept):
        try:
            save([one for one in lines if one["to"]], path)
        except OSError as problem:
            said.append("The count of letters could not be written (%s), so the limits on them are not being kept.  "
                        "Look at %s." % (type(problem).__name__, path or FILE))
    return said
