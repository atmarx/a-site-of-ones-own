"""What the backup tools share: the key, the names of things, and how restic is called.

Each site is sent to a repository of its own, named for the site, under one
place the host is told about (BACKUP_RESTIC in /etc/research-web-hosting.conf).
One more repository, _host, carries what belongs to the host and to no site.
A site's backups can then be opened, kept, handed over or thrown away without
touching anyone else's.

One key opens them all, and it is never used as a password itself.  Each
repository's password is worked out from the key and the repository's name,
every time it is wanted, and stored nowhere.  So there is one thing to keep
safe off the host and not one per site, and a password that leaks opens one
site's backups and says nothing about the next.  What it does not do: root on
this host holds the key, so whoever has root here can open everything.  The
separation protects the backups where they are kept, not from the host that
made them.

The key lives in a file whose name deliberately does not begin with
"research-web-hosting".  Every file in /etc that does is swept into the
backup, and a key inside the backups it opens is no key at all on the day it
is needed.

Nothing here puts a password on a command line.  Every account on the host
can read the list of running commands.

Used by backup-key, backup-sites and backup-fetch.
"""

import base64
import datetime
import hashlib
import hmac
import json
import os
import re
import shlex
import subprocess
from pathlib import Path

CONF = Path("/etc/research-web-hosting.conf")
KEY_FILE = Path("/etc/rwh-backup.key")
STATE = Path("/var/lib/research-web-hosting")
COPIED = STATE / "backup-key-copied.json"
# What the nightly run leaves for anything that shows a site's standing to a
# person: when each site was last sent, and how much is kept.  In STATE.
STATUS_NAME = "backup-status.json"
# The day a rebuild from these backups was last rehearsed, written by a person.
# Its name begins as the platform's other settings do on purpose: it rides in
# the host's own backup, so a rebuilt host still knows it.
PROVEN = Path("/etc/research-web-hosting-restore-proven")
STAGING = Path("/home/.virtualmin-data/backup-staging/restic")
CACHE = Path("/var/cache/research-web-hosting/restic")

DOMAIN = re.compile(r"^[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?$")
HOST_REPOSITORY = "_host"
# Every snapshot is recorded as made by this name, not the machine's own, so
# a rebuilt host with a new name carries on the same series of backups.
SNAPSHOT_HOST = "research-web-hosting"
KEY_BYTES = 32

SFTP = re.compile(r"^sftp:([A-Za-z0-9._-]+@[A-Za-z0-9._-]+):(/[A-Za-z0-9._/-]*)$")
AZURE = re.compile(r"^azure:([a-z0-9][a-z0-9-]{1,61}[a-z0-9]):(/[A-Za-z0-9._/-]*)$")
LOCAL = re.compile(r"^/[A-Za-z0-9._/-]+$")
ACCOUNT = re.compile(r"^[a-z0-9]{3,24}$")

# restic's own exit statuses (its scripting documentation).
NO_REPOSITORY = 10
WRONG_PASSWORD = 12


class BackupError(Exception):
    """Something a person has to put right, said in a sentence."""


# ------------------------------------------------------------------ settings --

def read_conf(path=CONF):
    """The host's settings file, which is shell: NAME=value, one to a line."""
    settings = {}
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return settings
    for line in lines:
        try:
            words = shlex.split(line, comments=True)
        except ValueError:
            continue
        for word in words:
            name, equals, value = word.partition("=")
            if equals and re.fullmatch(r"[A-Z][A-Z0-9_]*", name):
                settings[name] = value
    return settings


def kind_of(base):
    """'sftp', 'azure' or 'local' for a place restic can be told to keep things."""
    for kind, pattern in (("sftp", SFTP), ("azure", AZURE), ("local", LOCAL)):
        if pattern.fullmatch(base or ""):
            return kind
    raise BackupError(
        "BACKUP_RESTIC is not a place this knows how to use: %r.  It takes "
        "sftp:user@host:/path, azure:container:/path, or a folder mounted from another machine." % (base,))


def check_name(name):
    if name != HOST_REPOSITORY and not DOMAIN.fullmatch(name or ""):
        raise BackupError("not a site address: %r" % (name,))
    return name


def repository(base, name):
    """Where one site's backups are kept: its own folder under the base."""
    kind_of(base)
    return base.rstrip("/") + "/" + check_name(name)


# ------------------------------------------------------------------- the key --

def key_text(raw):
    """The key as a person would copy it: 52 letters and digits."""
    return base64.b32encode(raw).decode("ascii").rstrip("=")


def grouped(text, size=4):
    return " ".join(text[i:i + size] for i in range(0, len(text), size))


def parse_key(text):
    """Turn what a person typed, or a file holds, back into the key.

    Spaces, dashes and line ends are ignored and small letters are accepted.
    Anything else that is not in the alphabet is refused by name, because a
    silently repaired key is a different key.
    """
    cleaned = re.sub(r"[\s-]+", "", text or "").upper()
    wrong = sorted(set(re.sub(r"[A-Z2-7]", "", cleaned)))
    if wrong:
        raise ValueError("these are not in a key: %s.  A key has the letters A to Z and the digits 2 to 7."
                         % " ".join(wrong))
    wanted = len(key_text(bytes(KEY_BYTES)))
    if len(cleaned) != wanted:
        raise ValueError("a key is %d characters and this is %d" % (wanted, len(cleaned)))
    try:
        raw = base64.b32decode(cleaned + "=" * (-len(cleaned) % 8))
    except ValueError:
        raise ValueError("that does not read as a key")
    if len(raw) != KEY_BYTES or key_text(raw) != cleaned:
        raise ValueError("that does not read as a key")
    return raw


def fingerprint(raw):
    """A short check a person can compare.  It does not help anyone guess the key."""
    digest = hashlib.sha256(b"research-web-hosting backup key check v1\0" + raw).hexdigest()[:12].upper()
    return "-".join((digest[0:4], digest[4:8], digest[8:12]))


def derive(raw, name):
    """The password of one repository.  The same key and name always give the same one."""
    check_name(name)
    return hmac.new(raw, b"research-web-hosting restic repository v1\0" + name.encode("ascii"),
                    hashlib.sha256).hexdigest()


def load_key(path=None):
    path = KEY_FILE if path is None else path
    try:
        text = Path(path).read_text(encoding="ascii")
    except FileNotFoundError:
        raise BackupError(
            "This host has no backup key.  On a new host: backup-key mint.  "
            "On a host rebuilt from backups: backup-key install, with the recovery sheet in hand.")
    except (OSError, ValueError) as problem:
        raise BackupError("The backup key cannot be read: %s" % problem)
    try:
        return parse_key(text)
    except ValueError as problem:
        raise BackupError("The backup key file is damaged: %s" % problem)


def write_key(raw, path=None):
    """Put the key down once.  Never over another one."""
    path = KEY_FILE if path is None else path
    handle = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
    with os.fdopen(handle, "w", encoding="ascii") as out:
        out.write(key_text(raw) + "\n")


def copied_record(raw, path=None):
    """Who confirmed this key had been copied off the host, or None.

    The record names the key it is about.  A record for some other key is not
    a record for this one.
    """
    path = COPIED if path is None else path
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or record.get("check") != fingerprint(raw):
        return None
    return record


def record_copied(raw, by, when, how, path=None):
    path = COPIED if path is None else path
    Path(path).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = Path(str(path) + ".new")
    temporary.write_text(json.dumps({"check": fingerprint(raw), "by": by, "when": when, "how": how}) + "\n",
                         encoding="utf-8")
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


# ---------------------------------------------------------- what was sent --

MOMENT = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


def stamp(moment):
    """A moment as the record writes it: UTC, to the second."""
    return datetime.datetime.fromtimestamp(moment, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def status_entry(before, moment, good, kept=None):
    """One repository's line in the record.

    last_attempt  when the last run tried it
    last_good     the last time it was sent and restic's check of the
                  repository passed straight afterwards; None if never
    checked       whether every check the last run made of it passed
    kept_bytes    what the repository takes where it is kept, every night it
                  holds together; kept_backups, how many nights that is

    before is the line the run before left, or None.  Nothing in it is
    believed that is not the shape this writes, nor a good night dated after
    this attempt.  A run that fails leaves
    last_good and the sizes as they were: the repository was not changed.
    """
    before = before if isinstance(before, dict) else {}
    earlier, tried = before.get("last_good"), stamp(moment)
    # A good night later than this attempt has not happened yet.  Written that
    # way, the two moments compare as they are spelled.
    entry = {"last_attempt": tried,
             "last_good": earlier if isinstance(earlier, str) and MOMENT.fullmatch(earlier) and earlier <= tried else None,
             "checked": bool(good)}
    for name in ("kept_bytes", "kept_backups"):
        value = before.get(name)
        entry[name] = value if type(value) is int and value >= 0 else None
    if good:
        entry["last_good"] = entry["last_attempt"]
        entry["kept_bytes"], entry["kept_backups"] = kept if kept else (None, None)
    return entry


def read_status(path=None):
    """The record the last run left, as {"sites": {name: line}, "host": line or None}.

    Empty when there is none or it cannot be read; that is a host whose
    backups have not run, not an error.
    """
    path = STATE / STATUS_NAME if path is None else path
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        record = {}
    record = record if isinstance(record, dict) else {}
    sites = record.get("sites") if isinstance(record.get("sites"), dict) else {}
    return {"sites": {name: line for name, line in sites.items()
                      if isinstance(name, str) and DOMAIN.fullmatch(name) and isinstance(line, dict)},
            "host": record.get("host") if isinstance(record.get("host"), dict) else None}


def write_status(record, path=None):
    """Leave the record whole or not at all, for root alone."""
    path = STATE / STATUS_NAME if path is None else path
    temporary = Path(str(path) + ".new")
    handle = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        out.write(json.dumps(record, indent=1, sort_keys=True) + "\n")
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


def restore_proven(path=None, today=None):
    """The day a person wrote down that a rebuild from these backups was last rehearsed, or None.

    One line, a date as 2026-12-07.  Nothing checks that it is true; it is a
    person's word, kept where the next person can see who the host believes.
    A date that has not happened yet is not believed.
    """
    path = PROVEN if path is None else Path(path)
    try:
        if path.is_symlink() or not path.is_file():
            return None
        words = path.read_text(encoding="utf-8").split()
    except (OSError, ValueError):
        return None
    if not words or not re.fullmatch(r"\d{4}-\d\d-\d\d", words[0]):
        return None
    try:
        day = datetime.date.fromisoformat(words[0])
    except ValueError:
        return None
    today = datetime.datetime.now(datetime.timezone.utc).date() if today is None else today
    return words[0] if day <= today else None


# -------------------------------------------------------------------- restic --

class Restic:
    """restic, told which repository and given its password the quiet way."""

    # What a caller that only reads may ask for.  Anything else would write
    # where the backups are kept.
    READS = ("cat", "snapshots", "dump", "restore", "stats", "check")

    def __init__(self, conf, raw_key, run=subprocess.run, environ=None, cache=CACHE, reading=False):
        # reading: this caller fetches and never sends.  restic is told not to
        # lock the repository, because a lock is a file written there, and a
        # host whose access to the backups is read-only cannot write one:
        # without this restic keeps trying, for minutes, and then fails.  The
        # cost is that a fetch does not wait for another host's weekly pruning
        # to finish; a fetch that meets one fails its own verification, loudly,
        # and is run again.
        self.reading = reading
        self.base = conf.get("BACKUP_RESTIC", "")
        self.kind = kind_of(self.base)
        self.conf = conf
        self.raw_key = raw_key
        self.run = run
        self.environ = dict(os.environ if environ is None else environ)
        self.cache = cache

    def options(self):
        if self.kind != "sftp":
            return []
        key = self.conf.get("BACKUP_SFTP_KEY") or "/root/.ssh/id_backup_ed25519"
        if not re.fullmatch(r"/[A-Za-z0-9._/-]+", key):
            raise BackupError("BACKUP_SFTP_KEY is not a plain path: %r" % (key,))
        # Only this key, never a question on a terminal nobody is at, and
        # never a far end whose identity has not already been written down.
        return ["-o", "sftp.args=-i %s -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes" % key]

    def env(self, name):
        env = {k: v for k, v in self.environ.items()
               if not k.startswith("RESTIC_") and k not in ("AZURE_ACCOUNT_KEY", "AZURE_ACCOUNT_SAS")}
        env["RESTIC_PASSWORD"] = derive(self.raw_key, name)
        env["RESTIC_CACHE_DIR"] = str(self.cache)
        if self.kind == "azure":
            account = self.conf.get("BACKUP_STORAGE_ACCOUNT", "")
            if not ACCOUNT.fullmatch(account):
                raise BackupError("An azure: destination needs BACKUP_STORAGE_ACCOUNT, the storage account's name.")
            # No key and no token: restic uses the VM's own identity.
            env["AZURE_ACCOUNT_NAME"] = account
        return env

    def call(self, name, *arguments):
        if self.reading and arguments[0] not in self.READS:
            raise BackupError("restic %s would change the backups, and this tool only reads them." % arguments[0])
        quiet = ["--no-lock"] if self.reading else []
        command = ["restic", "-r", repository(self.base, name)] + self.options() + quiet + list(arguments)
        try:
            return self.run(command, env=self.env(name), capture_output=True, text=True)
        except FileNotFoundError:
            raise BackupError("restic is not installed on this host: dnf install restic")

    def must(self, name, *arguments):
        done = self.call(name, *arguments)
        if done.returncode != 0:
            raise BackupError("restic %s failed for %s (exit %d): %s"
                              % (arguments[0], name, done.returncode, last_line(done.stderr)))
        return done

    def ensure(self, name):
        """Make the repository if there is none.  True if it was made just now."""
        seen = self.call(name, "cat", "config")
        if seen.returncode == 0:
            return False
        if seen.returncode == WRONG_PASSWORD:
            raise BackupError(
                "The repository for %s is there and this host's key does not open it.  "
                "This is not the key those backups were made with." % name)
        if seen.returncode != NO_REPOSITORY:
            raise BackupError("Cannot reach the repository for %s (exit %d): %s"
                              % (name, seen.returncode, last_line(seen.stderr)))
        self.must(name, "init")
        return True

    def backup(self, name, folder):
        """Send one folder.  Returns restic's own summary of what it did."""
        done = self.must(name, "backup", "--json", "--host", SNAPSHOT_HOST, "--tag", "nightly", str(folder))
        for line in reversed(done.stdout.splitlines()):
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if isinstance(message, dict) and message.get("message_type") == "summary":
                return message
        raise BackupError("restic said it backed up %s and did not say what it stored" % name)

    def check(self, name, read=None):
        arguments = ["check"] + (["--read-data-subset", read] if read else [])
        self.must(name, *arguments)

    def forget(self, name, days):
        self.must(name, "forget", "--host", SNAPSHOT_HOST, "--keep-within", "%dd" % days, "--prune")

    def kept(self, name):
        """(bytes the repository takes where it is kept, how many backups it holds)."""
        done = self.must(name, "stats", "--mode", "raw-data", "--json")
        try:
            seen = json.loads(done.stdout)
            return int(seen["total_size"]), int(seen["snapshots_count"])
        except (ValueError, KeyError, TypeError):
            raise BackupError("restic did not say how much it holds for %s" % name)

    def latest(self, name):
        """The newest snapshot, as restic describes it."""
        seen = self.call(name, "snapshots", "--json", "--latest", "1", "--host", SNAPSHOT_HOST)
        if seen.returncode == NO_REPOSITORY:
            raise BackupError("There is no repository for %s at %s." % (name, self.base))
        if seen.returncode == WRONG_PASSWORD:
            raise BackupError("This host's key does not open the repository for %s." % name)
        if seen.returncode != 0:
            raise BackupError("Cannot read the repository for %s (exit %d): %s"
                              % (name, seen.returncode, last_line(seen.stderr)))
        try:
            snapshots = json.loads(seen.stdout or "[]")
        except ValueError:
            raise BackupError("restic's list of snapshots for %s could not be read" % name)
        if not snapshots:
            raise BackupError("The repository for %s holds no backup." % name)
        return max(snapshots, key=lambda snapshot: snapshot.get("time", ""))

    def restore(self, name, snapshot, target):
        """Put one snapshot's files, and only its files, flat into a folder."""
        paths = snapshot.get("paths") or []
        if len(paths) != 1 or not paths[0].startswith("/"):
            raise BackupError("The backup of %s is not in the shape this tool makes; fetch it by hand with restic." % name)
        self.must(name, "restore", "%s:%s" % (snapshot["id"], paths[0]), "--target", str(target), "--verify")


def last_line(text):
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[-1] if lines else "it said nothing"
