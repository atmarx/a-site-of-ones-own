"""The page a program reads: what a copy is, of which site, made when, by what, for whom.

A take-away copy is an RO-Crate (https://w3id.org/ro/crate/1.2): a folder, or
a zip of one, with a file named ro-crate-metadata.json at its top that says
what the rest is.  Nothing has to read it.  READ-ME-FIRST.txt says the same
to a person.  It is there so that the copy can still say what it is to a
library, an archive or a program, years on and without this platform.

Who made it, and from what, is written the way the RO-Crate specification
does (a CreateAction, in schema.org's words).  Whose the site was is written
in two words of W3C PROV-O, because schema.org has no word for it that does
not also claim a right.

Three kinds of statement, and who may make each:

  What the platform saw.  Times, sizes, the tool and its version, the address
  of the site, who asked.  Worked out here and nowhere else.

  What the institution running the host has said.  One thing so far: an
  address where its copy of the platform can be read about.  Written as the
  tool's address if the host was given one, and left out if not.  The
  platform has no address of its own to fall back on, on purpose.

  What the site says of itself.  Its title.  Carried as the site's own word,
  as text and nothing more.

  What only an office may say.  A licence, who holds the rights, who
  published it.  NEVER written here, whatever anyone passes in: a copy must
  not carry a licence nobody with the standing to set one has set.  The
  specification says a crate SHOULD have one; this one does not until there
  is somebody to ask.

Whose the site was is taken from the hosting team's record of who stands
where, as it read when the copy was made, and is left out if that record
does not name an owner.  It is written down then and never worked out
later: a copy made in January keeps January's answer.

Nothing here opens a file or runs anything.  It turns what it is given into
a list and that is all, so it can be tested without a site.
"""

import json
import re

SPEC = "https://w3id.org/ro/crate/1.2"
METADATA_FILE = "ro-crate-metadata.json"
PROV = "http://www.w3.org/ns/prov#"
# The specification's own words, and the two of PROV-O's that it does not carry.
CONTEXT = [SPEC + "/context", {"wasAttributedTo": PROV + "wasAttributedTo", "actedOnBehalfOf": PROV + "actedOnBehalfOf"}]
HOSTING_TEAM = "#hosting-team"
MADE = "#copy-made"
DONE = "http://schema.org/CompletedActionStatus"
TOOL = "#tool"
# Words nobody but an office may put on a copy.  describe() has no way to be
# given them; this is what a test holds it to.
NEVER_WRITTEN = ("license", "copyrightHolder", "publisher", "author", "creator", "accountablePerson")
_ADDRESS = re.compile(r"\A[a-z0-9][a-z0-9._+-]{0,63}@[a-z0-9.-]{1,253}\Z")
_DOMAIN = re.compile(r"\A[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?\Z")
_WHERE = re.compile(r"\Ahttps://[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+(/[A-Za-z0-9._~/?&=%+-]*)?\Z")
_PART = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]{0,80}/?\Z")


def plain(text, most):
    """Text from somewhere else as one line of ordinary characters, cut to a length."""
    if not isinstance(text, str):
        return ""
    return " ".join(re.sub(r"[\x00-\x1f\x7f  ]", " ", text).split())[:most]


def _person(address):
    """How a person is named in a copy: by the address the host knows them at, and nothing else."""
    return {"@id": "mailto:" + address, "@type": "Person", "name": address, "email": address}


def describe(domain, kind, started, ended, parts, tool, version="", title="", asked_by=None, owner=None, tool_at=""):
    """The whole of ro-crate-metadata.json, as something json can write.

    domain     the site's address
    kind       "wordpress" or "static"
    started    when the copy was begun, ended when it was finished: datetimes, both in UTC
    parts      what the copy holds at its top, in order: (name, what it is,
               its media type or None, its size in bytes or None).  A name
               ending in / is a folder.
    tool       the name of the tool that made it, version which copy of the platform
    title      what the site calls itself
    asked_by   the address of the person the copy was made for, when one asked
    owner      the address the hosting team's record names as the site's owner
    tool_at    where the institution says its copy of the platform can be read
               about: an https address, or nothing

    Raises ValueError for anything not in the shape it expects, so that a
    copy is refused sooner than described wrongly.
    """
    if not isinstance(domain, str) or not _DOMAIN.match(domain):
        raise ValueError("not a site's address")
    if kind not in ("wordpress", "static"):
        raise ValueError("not a kind of site")
    for who in (asked_by, owner):
        if who is not None and (not isinstance(who, str) or not _ADDRESS.match(who)):
            raise ValueError("not a person's address")
    site = "https://%s/" % domain
    day = ended.strftime("%Y-%m-%d")

    listed, described = [], []
    for name, what, media, size in parts:
        if not isinstance(name, str) or not _PART.match(name) or name == METADATA_FILE:
            raise ValueError("not the name of a part of a copy")
        entry = {"@id": name, "@type": "Dataset" if name.endswith("/") else "File", "name": name.rstrip("/"),
                 "description": plain(what, 400)}
        if media and not name.endswith("/"):
            entry["encodingFormat"] = media
        if type(size) is int and size >= 0 and not name.endswith("/"):
            entry["contentSize"] = str(size)
        listed.append({"@id": name})
        described.append(entry)

    about = {"@id": site, "@type": "WebSite", "url": site,
             "description": "A site written in the browser, with WordPress." if kind == "wordpress"
             else "A site built from files."}
    # A site that gives itself no title is called by its address.
    about["name"] = plain(title, 200) or domain
    people = {}
    if owner:
        people[owner] = _person(owner)
        about["wasAttributedTo"] = {"@id": people[owner]["@id"]}

    team = {"@id": HOSTING_TEAM, "@type": "Organization",
            "name": "The hosting team of the service that held this site"}
    made = {"@id": MADE, "@type": "CreateAction", "name": "Take-away copy made",
            "startTime": started.strftime("%Y-%m-%dT%H:%M:%S+00:00"), "endTime": ended.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            "actionStatus": {"@id": DONE},
            "instrument": {"@id": TOOL}, "object": {"@id": site}, "result": {"@id": "./"}}
    if asked_by:
        people.setdefault(asked_by, _person(asked_by))
        made["agent"] = {"@id": people[asked_by]["@id"]}
        made["participant"] = {"@id": HOSTING_TEAM}
        team["actedOnBehalfOf"] = {"@id": people[asked_by]["@id"]}
        made["description"] = "Asked for by the person named, and carried out on the host by its hosting team."
    else:
        made["agent"] = {"@id": HOSTING_TEAM}
        made["description"] = "Made by the hosting team, at the host."
    software = {"@id": TOOL, "@type": "SoftwareApplication", "name": plain(tool, 80),
                "description": "The tool on the host that makes a take-away copy of one site."}
    if plain(version, 80):
        software["version"] = plain(version, 80)
    if tool_at:
        if not isinstance(tool_at, str) or len(tool_at) > 200 or not _WHERE.match(tool_at):
            raise ValueError("not an address for the platform")
        software["url"] = tool_at

    root = {"@id": "./", "@type": "Dataset",
            "name": "A copy of %s, made %s" % (domain, day),
            "description": ("Everything the people of %s wrote and uploaded there, as it stood on %s, in a form that needs "
                            "neither the site nor the service that held it.  READ-ME-FIRST.txt says what is here and what "
                            "is not.  No licence is stated: nobody with the standing to set one has." % (domain, day)),
            "datePublished": day, "about": {"@id": site}, "mentions": {"@id": MADE}, "hasPart": listed}
    descriptor = {"@id": METADATA_FILE, "@type": "CreativeWork", "about": {"@id": "./"}, "conformsTo": {"@id": SPEC}}
    return {"@context": CONTEXT,
            "@graph": [descriptor, root] + described + [about, made, {"@id": DONE, "@type": "ActionStatusType", "name": "Completed"}, software, team]
            + [people[who] for who in sorted(people)]}


def written(crate):
    """A crate as the text of its file.  Sorted and indented, so two copies of one site differ only where they differ."""
    return json.dumps(crate, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
