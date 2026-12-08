"""Read files a site's account owns, as root, without being led anywhere else.

A site's account owns its whole folder and can turn any part of it into a
link to somewhere else: another site's uploads, /etc, a root-only key.  Root
follows links without noticing.  A tool that walks "the site's uploads" by
path will walk wherever that path now leads, and copy or list what it finds.

Refusing to follow a link on the last part of a path (O_NOFOLLOW) is not
enough: it says nothing about the parts before it, or about the folder a
walk starts from.  So nothing here goes by path.  Everything starts from one
folder the site's account cannot replace (its home, whose entry lives in a
folder only root can write) and goes down one name at a time, each opened
relative to the folder above it and refused if it is a link.  A folder that
turns out to be a link is not entered, and is reported, because on this
platform nothing legitimate makes one.

Two things this cannot see, and what covers them:

  - The anchor itself is opened by its path.  That is safe only if every
    folder above it belongs to root and only root can write there, so it is
    checked (anchor_is_sound) and the site is refused if not.  An account's
    home under /home passes.  A home nested inside another account's folder
    would not, and should not.
  - A hard link looks like an ordinary file.  The kernel's own rule
    (fs.protected_hardlinks) stops an account making one to a file it could
    not already read; host-prepare sets that rule and does not leave it to
    the image's default.

Used by house-check and site-export.
"""

import errno
import os
import stat

FILE_LIMIT = 20 * 1024 * 1024
ENTRY_LIMIT = 300000
_DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


def parts_between(anchor, path):
    """The names leading from anchor down to path, or None if path is not plainly inside anchor."""
    anchor, path = os.path.normpath(anchor), os.path.normpath(path)
    if path == anchor:
        return []
    if not path.startswith(anchor.rstrip(os.sep) + os.sep):
        return None
    parts = path[len(anchor.rstrip(os.sep)) + 1:].split(os.sep)
    return None if any(part in ("", ".", "..") for part in parts) else parts


def anchor_is_sound(anchor):
    """True if nobody but root (or whoever is running this) could have put a link anywhere above anchor.

    Every folder from / down to the one holding anchor must belong to root,
    or to the user running this, and must not be writable by anyone else.
    A sticky folder such as /tmp is allowed when the next name in it belongs
    to root or to that user, since nobody else can then replace that name.
    """
    mine = (0, os.geteuid())
    anchor = os.path.normpath(anchor)
    if not anchor.startswith(os.sep):
        return False
    names = [part for part in anchor.split(os.sep) if part]
    above = os.sep
    for name in names:
        try:
            folder = os.stat(above, follow_symlinks=False)
            below = os.stat(os.path.join(above, name), follow_symlinks=False)
        except OSError:
            return False
        if not stat.S_ISDIR(folder.st_mode) or folder.st_uid not in mine:
            return False
        if folder.st_mode & 0o022:
            if not folder.st_mode & stat.S_ISVTX or below.st_uid not in mine:
                return False
        above = os.path.join(above, name)
    return True


def _down(fd, parts):
    """Follow parts from an open folder.  Returns (a new descriptor, None), or (None, why): "missing" or "link"."""
    current = os.dup(fd)
    for part in parts:
        try:
            following = os.open(part, _DIR, dir_fd=current)
        except FileNotFoundError:
            os.close(current)
            return None, "missing"
        except OSError:
            # ELOOP for a link, ENOTDIR for a file where a folder should be.
            os.close(current)
            return None, "link"
        os.close(current)
        current = following
    return current, None


class Tree:
    """One site's folder, entered from an anchor its account cannot replace."""

    def __init__(self, anchor, top):
        """anchor: the account's home.  top: the folder to work in, at or beneath it."""
        self.fd, self.why = None, "missing"
        parts = parts_between(anchor, top)
        if parts is None or not anchor_is_sound(anchor):
            self.why = "link"
            return
        try:
            start = os.open(anchor, _DIR)
        except OSError:
            return
        try:
            self.fd, self.why = _down(start, parts)
        finally:
            os.close(start)

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def __enter__(self):
        return self

    def __exit__(self, *unused):
        self.close()

    def folder(self, relative):
        """(a descriptor for a folder beneath this one, None), or (None, "missing" | "link").  The caller closes it."""
        if self.fd is None:
            return None, self.why
        return _down(self.fd, [part for part in relative.split("/") if part])

    def kind(self, relative):
        """What is at a path beneath this folder: "file", "folder", "link", "other" or "missing"."""
        directory, _, name = relative.rpartition("/")
        fd, why = self.folder(directory)
        if fd is None:
            return why
        try:
            facts = os.stat(name, dir_fd=fd, follow_symlinks=False)
        except OSError:
            return "missing"
        finally:
            os.close(fd)
        if stat.S_ISLNK(facts.st_mode):
            return "link"
        return "file" if stat.S_ISREG(facts.st_mode) else "folder" if stat.S_ISDIR(facts.st_mode) else "other"

    def open_file(self, relative):
        """(a descriptor for an ordinary file, None), or (None, why).  Never a link, a pipe or a device."""
        directory, _, name = relative.rpartition("/")
        fd, why = self.folder(directory)
        if fd is None:
            return None, why
        try:
            return open_plain(name, fd)
        finally:
            os.close(fd)

    def read(self, relative, limit=FILE_LIMIT):
        """(the bytes of an ordinary file, None), or (None, "missing" | "link" | "other" | "large")."""
        descriptor, why = self.open_file(relative)
        if descriptor is None:
            return None, why
        try:
            if os.fstat(descriptor).st_size > limit:
                return None, "large"
            pieces, left = [], limit + 1
            while left > 0:
                piece = os.read(descriptor, min(left, 1 << 20))
                if not piece:
                    break
                pieces.append(piece)
                left -= len(piece)
            content = b"".join(pieces)
            return (content, None) if len(content) <= limit else (None, "large")
        except OSError:
            return None, "other"
        finally:
            os.close(descriptor)

    def names(self, relative=""):
        """(plain sub-folders, sub-folders that are links) directly inside a folder beneath this one."""
        fd, why = self.folder(relative)
        if fd is None:
            return [], []
        plain, links = [], []
        try:
            for name in sorted(os.listdir(fd)):
                try:
                    facts = os.stat(name, dir_fd=fd, follow_symlinks=False)
                except OSError:
                    continue
                if stat.S_ISDIR(facts.st_mode):
                    plain.append(name)
                elif stat.S_ISLNK(facts.st_mode):
                    try:
                        if stat.S_ISDIR(os.stat(name, dir_fd=fd).st_mode):
                            links.append(name)
                    except OSError:
                        pass
        finally:
            os.close(fd)
        return plain, links

    def walk(self, relative="", limit=ENTRY_LIMIT):
        """Every file beneath a folder of this one.

        Yields (path relative to that folder, an open folder descriptor, the
        file's name in it): open the file with open_plain(name, descriptor)
        while the generator is paused there.  Folders that are links are never
        entered.  Afterwards self.linked holds them, self.finished says
        whether the limit cut the walk short, and self.entered whether the
        starting folder could be opened at all ("missing" or "link" if not).
        """
        self.linked, self.finished, self.entered = [], True, None
        top, why = self.folder(relative)
        if top is None:
            self.entered = why
            return
        seen = 0
        try:
            # follow_symlinks=False makes fwalk compare each folder it opens
            # with what was there before it opened it, and skip a link.
            for where, folders, names, descriptor in os.fwalk(".", dir_fd=top, follow_symlinks=False):
                inside = "" if where == "." else where[2:] + "/"
                for folder in list(folders):
                    try:
                        if stat.S_ISLNK(os.stat(folder, dir_fd=descriptor, follow_symlinks=False).st_mode):
                            self.linked.append(inside + folder)
                            folders.remove(folder)
                    except OSError:
                        folders.remove(folder)
                folders.sort()
                for name in sorted(names):
                    seen += 1
                    if seen > limit:
                        self.finished = False
                        return
                    yield inside + name, descriptor, name
        finally:
            os.close(top)


def open_plain(name, folder_descriptor):
    """(a descriptor for an ordinary file in an open folder, None), or (None, "missing" | "link" | "other")."""
    try:
        descriptor = os.open(name, _FILE, dir_fd=folder_descriptor)
    except FileNotFoundError:
        return None, "missing"
    except OSError:
        return None, "link"
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        return None, "other"
    return descriptor, None


# --- Changing things inside a site's folder, as root, on the same terms. ---
#
# Reading through a link leaks.  Writing through one is worse: chmod, chown
# and "install" all act on whatever a name points at, so a root job that
# tidies a site by path can be aimed at any file on the host by the site it
# is tidying.  Everything below acts on an open descriptor, never on a name
# that could have been swapped.

RULES_FOLDER = "wp-content/mu-plugins"


def make_private(tree, relative, mode=0o600):
    """See that an ordinary file in a site is readable by its owner alone.

    Returns "ok", "fixed", "missing", or "link" (it is a link or not an
    ordinary file, and was left alone).  check_only never changes anything:
    see is_private.
    """
    descriptor, why = tree.open_file(relative)
    if descriptor is None:
        return "missing" if why == "missing" else "link"
    try:
        if stat.S_IMODE(os.fstat(descriptor).st_mode) == mode:
            return "ok"
        os.fchmod(descriptor, mode)
        return "fixed"
    finally:
        os.close(descriptor)


def is_private(tree, relative, mode=0o600):
    """"ok", "wrong", "missing" or "link", changing nothing."""
    descriptor, why = tree.open_file(relative)
    if descriptor is None:
        return "missing" if why == "missing" else "link"
    try:
        return "ok" if stat.S_IMODE(os.fstat(descriptor).st_mode) == mode else "wrong"
    finally:
        os.close(descriptor)


def _rules_folder(tree, owner, group, change, now):
    """(an open descriptor for the site's rules folder, what was wrong with it).

    The folder sits inside wp-content, which the site's account owns, so the
    account can rename it away and put anything in its place.  A link, a
    file, or a folder the site made is never adopted: whatever is in it is
    the site's.  It is moved aside under a dated name, nothing is deleted,
    and a fresh folder that only root can write to is made.
    """
    content, why = tree.folder("wp-content")
    if content is None:
        return None, ["wp-content is %s" % ("a link" if why == "link" else "missing")]
    wrong, made = [], False
    try:
        for attempt in range(4):
            try:
                folder = os.open("mu-plugins", _DIR, dir_fd=content)
            except FileNotFoundError:
                if not made:
                    wrong.append("the rules folder was missing")
                if not change:
                    return None, wrong
                try:
                    os.mkdir("mu-plugins", 0o755, dir_fd=content)
                    made = True
                except FileExistsError:
                    # The site put something there in the moment between looking and
                    # making.  mkdir follows nothing, so no harm; look again and judge
                    # whatever it is on the next turn.
                    pass
                continue
            except OSError:
                wrong.append("the rules folder was a link or a file, not a folder")
                if not change:
                    return None, wrong
                os.rename("mu-plugins", "mu-plugins.set-aside.%s" % now, src_dir_fd=content, dst_dir_fd=content)
                made = True
                continue
            facts = os.fstat(folder)
            if facts.st_uid != owner:
                os.close(folder)
                wrong.append("the rules folder belonged to the site, which could rewrite what is in it")
                if not change:
                    return None, wrong
                os.rename("mu-plugins", "mu-plugins.set-aside.%s" % now, src_dir_fd=content, dst_dir_fd=content)
                made = True
                continue
            if stat.S_IMODE(facts.st_mode) != 0o755 or facts.st_gid != group:
                if not made:
                    # A folder made a moment ago is not news for having been made.
                    wrong.append("the rules folder had the wrong group or permissions")
                if change:
                    os.fchown(folder, owner, group)
                    os.fchmod(folder, 0o755)
            return folder, wrong
        return None, wrong + ["the rules folder kept changing while it was being put right"]
    finally:
        os.close(content)


def install_rules(tree, name, content, group, owner=0, change=True, now=None):
    """See that a site carries one of the platform's rules files, exactly, where the site cannot rewrite it.

    Returns a list of sentences about what was wrong (empty if nothing
    was).  With change=False it reports and touches nothing.  owner is who
    the folder and file must belong to: root, except in the tests.
    """
    import time
    now = now or time.strftime("%Y%m%d%H%M%S")
    folder, wrong = _rules_folder(tree, owner, group, change, now)
    if folder is None:
        return wrong
    try:
        current = None
        descriptor, why = open_plain(name, folder)
        if descriptor is not None:
            try:
                facts = os.fstat(descriptor)
                good = facts.st_uid == owner and facts.st_gid == group and stat.S_IMODE(facts.st_mode) == 0o644
                if good and facts.st_size == len(content):
                    current = os.read(descriptor, len(content) + 1)
            finally:
                os.close(descriptor)
        if current == content:
            return wrong
        wrong.append("the platform rules file %s was missing, out of date, or not root's" % name)
        if not change:
            return wrong
        # A new file, moved into place: whatever was there before, and anyone
        # still holding it open, is left with the old one.
        partial = ".%s.%s.new" % (name, now)
        try:
            os.unlink(partial, dir_fd=folder)
        except OSError:
            pass
        made = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=folder)
        try:
            try:
                # All of it or none of it.  A disk that fills, or a site at its
                # limit, lets a write take part of what it was given and say so
                # only in the number it returns.  A rules file cut short is
                # worse than an old one: every page of the site loads it.
                left = memoryview(content)
                while left:
                    took = os.write(made, left)
                    if took <= 0:
                        raise OSError(errno.ENOSPC, "nothing more could be written")
                    left = left[took:]
                os.fchown(made, owner, group)
                os.fchmod(made, 0o644)
                # On the disk before it takes the name.  Without this a host
                # that lost power just after the move could come back with
                # the new name on a file that is short or empty.
                os.fsync(made)
            finally:
                os.close(made)
        except OSError:
            # The file that was there stays, and the caller hears why.
            try:
                os.unlink(partial, dir_fd=folder)
            except OSError:
                pass
            raise
        os.rename(partial, name, src_dir_fd=folder, dst_dir_fd=folder)
        try:
            os.fsync(folder)        # and the new name itself
        except OSError:
            pass                    # some filesystems will not sync a folder; the file is whole either way
        return wrong
    finally:
        os.close(folder)


def tail(tree, relative, limit):
    """The last `limit` bytes of an ordinary file in a site, or b"" for anything else."""
    descriptor, _ = tree.open_file(relative)
    if descriptor is None:
        return b""
    try:
        size = os.fstat(descriptor).st_size
        if size > limit:
            os.lseek(descriptor, size - limit, os.SEEK_SET)
        pieces, left = [], limit
        while left > 0:
            piece = os.read(descriptor, min(left, 1 << 20))
            if not piece:
                break
            pieces.append(piece)
            left -= len(piece)
        return b"".join(pieces)
    except OSError:
        return b""
    finally:
        os.close(descriptor)
