"""Which sites are files and nothing else, by the control panel's own record.

The platform's tools need to know whether a site is WordPress before they
ask WordPress's command line anything about it, because that command line
answers by running the site's settings file.  They used to find out by
looking for that file in the site's folder.  The folder belongs to the
site: a site of files that came to hold a file by that name would have had
it run, as its own account, by whichever tool looked next.

So the question is put to something the site cannot write.  When a site of
files is made, PHP is switched off for it in the control panel, and the
panel keeps that in its own records under root.  A site whose PHP is off
is files, whatever is in its folder.  Only for the others is the folder
looked at.
"""

import os
import subprocess

_files = None


def parse(listing):
    """The web roots of every site whose PHP is off, from `virtualmin list-domains --multiline`."""
    roots, root, off = set(), None, False

    def close():
        if root and off:
            roots.add(os.path.normpath(root))

    for line in listing.splitlines():
        if line and not line[0].isspace():
            close()
            root, off = None, False
            continue
        key, _, value = line.strip().partition(": ")
        if key == "HTML directory":
            root = root or value.strip()
        elif key == "PHP execution mode":
            off = value.strip().lower() == "none"
    close()
    return roots


def files_roots(run=None):
    """The web roots of sites that are files, or None if the panel could not be asked.

    Asked once for the life of the process.  Where there is no control panel
    at all (a test, a machine that is not a host) there are no such sites.
    """
    global _files
    if _files is None:
        try:
            listing = (run or subprocess.run)(["virtualmin", "list-domains", "--no-alias", "--multiline"], capture_output=True, text=True)
        except FileNotFoundError:
            _files = frozenset()
            return _files
        except OSError:
            return None
        if listing.returncode != 0:
            return None
        _files = frozenset(parse(listing.stdout))
    return _files


def is_files(web_root):
    """True if the panel says this site has no PHP.  None if the panel could not be asked."""
    roots = files_roots()
    if roots is None:
        return None
    return os.path.normpath(web_root) in roots


def is_wordpress(web_root):
    """Whether WordPress's command line may be asked about this site.

    Never for a site the panel says is files.  Never when the panel could
    not be asked: not knowing is not a reason to run a file.  Otherwise, as
    before, when the site's folder holds a settings file.
    """
    if is_files(web_root) is not False:
        return False
    return os.path.isfile(os.path.join(web_root, "wp-config.php"))


def forget():
    """For a long-running tool that has just made or removed a site."""
    global _files
    _files = None
