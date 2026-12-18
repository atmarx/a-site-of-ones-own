"""The letters the host writes when someone is named on a unit, or stops being.

A person is named by a sign-in address alone, and nothing here can ask a
directory whether an address is the person meant.  So the person named is
told, and so are the leads over that unit, and a naming asked from the
desk waits a day before it counts: long enough for a wrong address to be
noticed by the one it reached or by someone who knows the unit.

Every word is the host's own.  What varies is an address, a unit's name
as the hosting team wrote it, a label of one short word, and a moment.
Nothing a page sent is carried into a letter as written, so asking from
the desk cannot be used to say something to a stranger.

No line of a letter begins with the word "From": mail in transit marks such
a line with a ">", as the first of these did on its way to a test inbox.

Each function returns [(the one address it goes to, a subject, the words)].
Nothing here sends anything: site-tree hands each to send-mail, which
sends only through the host's one relay and only to the domains the host
may write to.  A host with no relay tells nobody, and site-tree says so.
Letters that follow something asked at the desk are counted on their way
out, and one over a limit is held back (see letter_count).
"""

import site_tree

SUBJECT_LIMIT = 200


def _unit(tree, code):
    name = site_tree.name_of(tree, code)
    return name if name == code or code == site_tree.TOP else "%s (%s)" % (name, code)


def _short(tree, code):
    return site_tree.name_of(tree, code)


def _when(moment):
    """2026-12-15T21:13:00Z as people read it."""
    return "%s at %s UTC" % (moment[:10], moment[11:16])


def _desk(settings):
    desk = settings.get("DESK_SITE", "")
    return "https://%s/" % desk if desk else ""


def _service(settings):
    return settings.get("SERVICE_NAME", "") or "the web hosting service"


def _for(label):
    return ", for %s" % label if label else ""


def _say_so(settings, who):
    """Whom to tell when something is wrong.  A reply is promised only where the host has an address that reads one."""
    if settings.get("SUPPORT_EMAIL", ""):
        return "to %s, or by replying to this message, which reaches the hosting team" % who
    return "to %s or to the hosting team" % who


MEANS = "Someone named on a unit is one of the people who look after its sites."


def _subject(text):
    return text if len(text) <= SUBJECT_LIMIT else text[:SUBJECT_LIMIT - 1] + "…"


def others_over(tree, code, *apart):
    """The leads of this unit and of every unit over it, apart from these people."""
    apart = {(one or "").strip().lower() for one in apart}
    found = []
    for step in site_tree.path_to(tree, code):
        for lead in site_tree.leads(tree, step):
            if lead not in apart and lead not in found:
                found.append(lead)
    return found


def asked(tree, settings, lead, address, code, label, counts, they_asked=False):
    """A lead asked from the desk for someone to be named.  It counts in a day.

    they_asked is for someone who signed in and asked to help, and was
    told yes by a lead: the same three letters, saying so.  The person's
    own is then the one that turns a forged ask into an alarm, since the
    account that asked is the one a forgery would have to borrow.
    """
    desk = _desk(settings)
    if they_asked:
        return _said_yes(tree, settings, lead, address, code, label, counts)
    letters = [(address, _subject("You are to be named on %s" % _short(tree, code)), "\n".join([
        "%s has asked for you to be named on %s%s, on %s.  %s" % (
            lead, _unit(tree, code), _for(label), _service(settings), MEANS),
        "",
        "You will be shown every site under it from %s, when you sign in%s." % (_when(counts), " at " + desk if desk else ""),
        "",
        "It waits a day on purpose.  A person is named by their sign-in address alone, and nothing checks an "
        "address against a directory, so the day is there for a wrong address to be noticed.  If this was not "
        "meant for you, or you would rather not be named, say so before then: %s.  Either can take it back."
        % _say_so(settings, lead),
        "",
        "If it is right, nothing is asked of you.",
        ""]))]
    # The one person sure to know whether they asked.  A desk that had been broken into can ask in a lead's name;
    # this letter is what turns that into an alarm.
    letters.append((lead, _subject("You asked for %s to be named on %s" % (address, _short(tree, code))), "\n".join([
        "You asked, at the desk, for %s to be named on %s%s.  It counts from %s." % (
            address, _unit(tree, code), _for(label), _when(counts)),
        "",
        "If you did, nothing is asked of you.",
        "",
        "If you did not, somebody has asked in your name.  Take it back%s, and tell the hosting team at once%s: "
        "the desk may not be safe." % (
            " at " + desk if desk else "",
            " by replying to this message" if settings.get("SUPPORT_EMAIL", "") else ""),
        ""])))
    for other in others_over(tree, code, lead, address):
        letters.append((other, _subject("%s is to be named on %s" % (address, _short(tree, code))), "\n".join([
            "%s has asked for %s to be named on %s%s.  It counts from %s." % (
                lead, address, _unit(tree, code), _for(label), _when(counts)),
            "",
            "You lead that unit or one over it, so you can take it back before then%s, and so can the hosting team.  "
            "The day's wait is there for a wrong address to be noticed." % (" at " + desk if desk else ""),
            "",
            "If it is right, nothing is asked of you.",
            ""])))
    return letters


def _said_yes(tree, settings, lead, address, code, label, counts):
    """Someone asked at the desk to help look after a unit's sites, and a lead said yes from the desk."""
    desk = _desk(settings)
    reply = " by replying to this message" if settings.get("SUPPORT_EMAIL", "") else ""
    letters = [(address, _subject("You asked to help look after %s, and the answer is yes" % _short(tree, code)), "\n".join([
        "You signed in%s and asked to be named on %s, on %s.  %s has said yes%s.  %s" % (
            " at " + desk if desk else "", _unit(tree, code), _service(settings), lead, _for(label), MEANS),
        "",
        "You will be shown every site under it from %s, when you sign in." % _when(counts),
        "",
        "It waits a day on purpose, so that the other leads over that unit and the hosting team see it before it counts.",
        "",
        "If you did not ask, somebody has asked in your name.  Tell the hosting team at once%s: the desk may not be safe." % reply,
        "",
        "If you did, nothing is asked of you.",
        ""]))]
    letters.append((lead, _subject("You said yes to %s, who asked to be named on %s" % (address, _short(tree, code))), "\n".join([
        "You said yes, at the desk, to %s, who asked to be named on %s%s.  It counts from %s." % (
            address, _unit(tree, code), _for(label), _when(counts)),
        "",
        "If you did, nothing is asked of you.",
        "",
        "If you did not, somebody has answered in your name.  Take it back%s, and tell the hosting team at once%s: "
        "the desk may not be safe." % (" at " + desk if desk else "", reply),
        ""])))
    for other in others_over(tree, code, lead, address):
        letters.append((other, _subject("%s is to be named on %s" % (address, _short(tree, code))), "\n".join([
            "%s signed in and asked to be named on %s%s, and %s has said yes.  It counts from %s." % (
                address, _unit(tree, code), _for(label), lead, _when(counts)),
            "",
            "You lead that unit or one over it, so you can take it back before then%s, and so can the hosting team.  "
            "The day's wait is there for a wrong yes to be noticed." % (" at " + desk if desk else ""),
            "",
            "If it is right, nothing is asked of you.",
            ""])))
    return letters


def answered(tree, settings, address, code, answer):
    """Someone who asked to help was told no, or pointed to the form for a site, by a lead at the desk.

    answer is "no" or "other".  Who answered is not said: a lead is named
    to someone only once that person is to be on their unit.  Nothing the
    lead typed is here, because a lead types nothing.
    """
    desk = _desk(settings)
    reply = ", by replying to this message" if settings.get("SUPPORT_EMAIL", "") else ""
    if answer == "other":
        words = ["You asked to be named on %s, on %s.  Whoever answered thought you meant to ask for a site of your own, "
                 "so that request is closed." % (_unit(tree, code), _service(settings)),
                 "",
                 "The form for a site is there when you sign in%s." % (" at " + desk if desk else ""),
                 "",
                 "If looking after that unit's sites is your work, ask again and say so in the note."]
    else:
        words = ["You asked to be named on %s, on %s.  The answer is no." % (_unit(tree, code), _service(settings)),
                 "",
                 "Nothing has changed for you.  To ask why, write to the hosting team%s." % reply]
    words += ["", "If you never asked, somebody asked in your name: tell the hosting team.", ""]
    return [(address, _subject("About your asking to help look after %s" % _short(tree, code)), "\n".join(words))]


def wants_to_help(tree, settings, address, code):
    """Someone signed in at the desk and asked to help look after a unit's sites.  Its leads are told.

    What the person wrote on the page is not here: a note is shown on the
    desk to whoever answers, and never put in a letter.  A lead is sent one
    of these in a day at most, however many people ask.
    """
    desk = _desk(settings)
    return [(lead, _subject("Someone asks to help look after %s" % _short(tree, code)), "\n".join([
        "%s has signed in%s and asked to be named on %s, on %s.  %s" % (
            address, " at " + desk if desk else "", _unit(tree, code), _service(settings), MEANS),
        "",
        "You lead that unit or one over it.  Nothing changes until someone says yes.  You can answer%s: yes, no, "
        "or that they meant to ask for a site of their own.  Say yes only if you know that looking after those "
        "sites is their work.  A yes counts a day later, and until then you, another lead over that unit or the "
        "hosting team can take it back.  The hosting team has the request too, and can answer it." % (
            " at " + desk if desk else " at the desk"),
        "",
        "Someone helping a single group is invited onto that group's site by its owner, and is not named on a unit.",
        "",
        "You are sent one of these in a day at most.  Anyone else who asks today is on the hosting team's list too.",
        ""])) for lead in others_over(tree, code, address)]


def named(tree, settings, address, code, label, leads_too=False):
    """The hosting team named someone at the host.  It counts at once."""
    desk = _desk(settings)
    return [(address, _subject("You are named on %s" % _short(tree, code)), "\n".join([
        "The hosting team has named you on %s%s, on %s%s.  %s" % (
            _unit(tree, code), _for(label), _service(settings), ", and you lead there" if leads_too else "", MEANS),
        "",
        "You are shown every site under it from now, when you sign in%s." % (" at " + desk if desk else ""),
        "",
        "If this was not meant for you, %s." % (
            "reply to this message, which reaches the hosting team" if settings.get("SUPPORT_EMAIL", "") else "tell the hosting team"),
        ""]))]


def taken_back(tree, settings, address, code, asker, by):
    """A naming that was waiting was taken back.  by is a lead's address, or "" for the hosting team."""
    who = by or "the hosting team"
    letters = [(address, _subject("You will not be named on %s" % _short(tree, code)), "\n".join([
        "%s asked for you to be named on %s, and %shas taken that back before it counted." % (
            asker, _unit(tree, code), "" if by == asker else who + " "),
        "",
        "Nothing has changed for you, and nothing is asked of you.",
        ""]))]
    for other in others_over(tree, code, by, address):
        letters.append((other, _subject("%s will not be named on %s" % (address, _short(tree, code))), "\n".join([
            "%s asked for %s to be named on %s, and %shas taken that back before it counted." % (
                asker, address, _unit(tree, code), "" if by == asker else who + " "),
            "",
            "If that was not meant, a lead can ask again.",
            ""])))
    return letters


def taken_off(tree, settings, address, code, by):
    """A lead took someone off a unit from the desk.  It counted at once."""
    desk = _desk(settings)
    letters = [(address, _subject("You are no longer named on %s" % _short(tree, code)), "\n".join([
        "%s has taken you off %s, on %s." % (by, _unit(tree, code), _service(settings)),
        "",
        "You are no longer shown its sites, other than any you are on yourself.",
        "",
        "If that is a mistake, say so: %s." % _say_so(settings, by),
        ""]))]
    for other in others_over(tree, code, by, address):
        letters.append((other, _subject("%s is no longer named on %s" % (address, _short(tree, code))), "\n".join([
            "%s has taken %s off %s%s." % (by, address, _unit(tree, code), ", from the desk" if desk else ""),
            "",
            "You lead that unit or one over it.  If that is a mistake, the hosting team keeps who was taken off "
            "and can name them again.",
            ""])))
    return letters
