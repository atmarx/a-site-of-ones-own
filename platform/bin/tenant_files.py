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
