"""A site of files' owner or an approver sends its next version from the desk, as one archive (desk-refresh, and the desk's page)."""

import datetime
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_access  # noqa: E402

_loader = importlib.machinery.SourceFileLoader("desk_refresh_for_publish", str(PLATFORM / "bin" / "desk-refresh"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("desk_refresh_for_publish", _loader))
_loader.exec_module(tool)

SOURCE = (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8")
PAGE = (PLATFORM / "mu-plugin" / "research-web-hosting-desk.php").read_text(encoding="utf-8")
HANDLER = PAGE[PAGE.index("'admin_post_research_web_hosting_desk_request'"):]
DASH = (PLATFORM / "desk" / "dash.js").read_text(encoding="utf-8")

LAB, DESK, OTHER = "docs.chem.example.edu", "desk.example.edu", "other.chem.example.edu"
PAT, SAM, LEE, EVE = "pat@example.edu", "sam@example.edu", "lee@example.edu", "eve@example.edu"
NAME = "AbCdEfGhIjKlMnOpQrStUvWx.zip"
NOW = datetime.datetime(2026, 12, 9, 12, 0, tzinfo=datetime.timezone.utc)
ME = os.getuid()


def record():
    access = site_access.empty()
    site_access.name_owner(access, LAB, PAT)
    access["sites"][LAB][SAM] = site_access.APPROVER
    access["sites"][LAB][LEE] = site_access.PROPOSER
    return access


def asks(**changes):
    request = {"action": "publish", "site": LAB, "by": PAT, "file": NAME}
    request.update(changes)
    return request


def judged(request, results=()):
    return tool.judge_publish(request, {LAB, DESK, OTHER}, DESK, {PAT, SAM, LEE, EVE}, record(), list(results), NOW)


class WhoMayPublish(unittest.TestCase):
    """The page is believed about which file and which site, and about nothing else."""

    def test_the_owner_and_an_approver_may(self):
        self.assertEqual(judged(asks()), (NAME, ""))
        self.assertEqual(judged(asks(by=SAM)), (NAME, ""))
        self.assertEqual(judged(asks(by=" Pat@Example.edu ")), (NAME, ""))

    def test_a_proposer_may_not_and_neither_may_someone_with_no_standing(self):
        for who in (LEE, EVE):
            name, why = judged(asks(by=who))
            self.assertIsNone(name)
            self.assertIn("owner or an approver", why)

    def test_standing_on_one_site_is_not_standing_on_another(self):
        self.assertIsNone(judged(asks(site=OTHER))[0])

    def test_someone_with_no_account_on_the_desk_a_site_that_is_not_there_and_the_desk_itself(self):
        self.assertIsNone(judged(asks(by="stranger@example.edu"))[0])
        self.assertIsNone(judged(asks(site="nowhere.example.edu"))[0])
        self.assertIsNone(judged(asks(site=DESK))[0])
        for odd in (None, 7, ["x"], "", "../etc"):
            self.assertIsNone(judged(asks(site=odd))[0], odd)

    def test_the_files_name_is_one_this_page_makes_and_nothing_else(self):
        for never in ("", None, 7, "site.zip", "../../etc/passwd", "AbCdEfGhIjKlMnOpQrStUvWx.zip/..", "AbCdEfGhIjKlMnOpQrStUvWx.php",
                      "AbCdEfGhIjKlMnOp/rStUvWx.zip", ".AbCdEfGhIjKlMnOpQrStUvWx.zip", "AbCdEfGhIjKlMnOpQrStUvWx.zip\n"):
            name, why = judged(asks(file=never))
            self.assertIsNone(name, never)
            self.assertIn("no archive came", why)

    def test_so_many_an_hour_for_the_whole_host_whoever_asks(self):
        done = [{"at": "2026-12-09T11:30:00Z", "action": "publish", "outcome": "done"}] * tool.PUBLISHES_PER_HOUR
        name, why = judged(asks(by=SAM), done)
        self.assertIsNone(name)
        self.assertIn("limit for the whole host", why)
        old = [{"at": "2026-12-09T10:30:00Z", "action": "publish", "outcome": "done"}] * tool.PUBLISHES_PER_HOUR
        self.assertEqual(judged(asks(), old)[0], NAME)
        self.assertIn("publish", tool.LIMITED_ACTIONS)

    def test_what_became_of_it_is_shown_to_whoever_asked_and_not_to_everyone_on_the_site(self):
        self.assertIn("publish", tool.PERSONAL_ACTIONS)

    def test_something_that_is_not_a_request_to_publish(self):
        for odd in (None, "publish", [], asks(action="invite")):
            self.assertIsNone(tool.judge_publish(odd, {LAB}, DESK, {PAT}, record(), [], NOW)[0])


class TakingTheUpload(unittest.TestCase):
    """The uploads folder is the desk site's to write, so nothing in it is taken on trust."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.top = Path(holder.name)
        self.uploads, self.holding = self.top / "uploads", self.top / "holding"
        self.uploads.mkdir()
        self.holding.mkdir()

    def take(self, name=NAME, owner=ME, directory=None, limit=4096):
        return tool.take_upload(name, owner, directory or self.uploads, limit, str(self.holding))

    def test_an_upload_is_copied_to_a_file_only_root_holds_and_the_upload_is_gone(self):
        (self.uploads / NAME).write_bytes(b"PK-the-archive")
        path, why = self.take()
        self.assertEqual(why, "")
        self.assertEqual(Path(path).read_bytes(), b"PK-the-archive")
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
        self.assertEqual(Path(path).parent, self.holding)
        self.assertFalse((self.uploads / NAME).exists())

    def test_a_file_that_is_a_link_is_not_followed_and_what_it_points_at_is_left_alone(self):
        secret = self.top / "secret"
        secret.write_bytes(b"not for a public site")
        os.symlink(secret, self.uploads / NAME)
        self.assertEqual(self.take()[0], None)
        self.assertEqual(secret.read_bytes(), b"not for a public site")
        self.assertEqual(list(self.holding.iterdir()), [])

    def test_a_folder_that_is_a_link_is_not_followed(self):
        """A desk that has been broken into can replace its own folder with a link to anywhere."""
        elsewhere = self.top / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / NAME).write_bytes(b"somebody else's file")
        os.symlink(elsewhere, self.top / "uploads-link")
        self.assertEqual(self.take(directory=self.top / "uploads-link")[0], None)
        self.assertTrue((elsewhere / NAME).exists(), "and nothing there was removed")

    def test_a_file_another_account_owns_is_not_read(self):
        (self.uploads / NAME).write_bytes(b"x")
        self.assertEqual(self.take(owner=ME + 1)[0], None)
        self.assertEqual(list(self.holding.iterdir()), [])

    def test_no_more_than_the_limit_is_copied_and_nothing_is_left_behind(self):
        (self.uploads / NAME).write_bytes(b"x" * 5000)
        path, why = self.take()
        self.assertIsNone(path)
        self.assertIn("larger than", why)
        self.assertEqual(list(self.holding.iterdir()), [])
        self.assertFalse((self.uploads / NAME).exists(), "a refused upload does not stay either")

    def test_a_pipe_a_folder_and_nothing_at_all(self):
        os.mkfifo(self.uploads / NAME)
        self.assertEqual(self.take()[0], None)
        self.assertFalse((self.uploads / NAME).exists(), "refused without waiting on it, and removed")
        (self.uploads / NAME).mkdir()
        self.assertEqual(self.take()[0], None)
        os.rmdir(self.uploads / NAME)
        self.assertEqual(self.take()[0], None)
        self.assertEqual(self.take(directory=self.top / "none")[0], None)

    def test_the_name_is_opened_from_the_folder_already_open(self):
        take = SOURCE[SOURCE.index("def take_upload("):SOURCE.index("def sweep_uploads(")]
        self.assertIn("os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)", take)
        self.assertIn("os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)", take)
        self.assertIn("os.unlink(name, dir_fd=folder)", take)


class UploadsNobodyAskedAbout(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.uploads = Path(holder.name)

    def test_an_old_one_goes_a_fresh_one_stays_and_anything_else_goes(self):
        fresh, old, odd = self.uploads / NAME, self.uploads / ("Z" + NAME[1:]), self.uploads / "notes.txt"
        for path in (fresh, old, odd):
            path.write_bytes(b"x")
        now = fresh.stat().st_mtime
        os.utime(old, (now - 7200, now - 7200))
        os.symlink("/etc/passwd", self.uploads / "link.zip")
        (self.uploads / "a-folder").mkdir()
        (self.uploads / "a-folder" / "inside.zip").write_bytes(b"x")
        self.assertEqual(tool.sweep_uploads(ME, now + 5, self.uploads), 4)
        self.assertEqual([p.name for p in self.uploads.iterdir()], [NAME], "a folder goes with what is in it")
        self.assertTrue(Path("/etc/passwd").exists())

    def test_one_with_no_request_is_lost_after_minutes_and_not_an_hour(self):
        """From review: forty refused uploads were still there fifty-nine minutes on."""
        self.assertLessEqual(tool.UPLOAD_KEPT_SECONDS, 900)
        (self.uploads / NAME).write_bytes(b"x")
        made = (self.uploads / NAME).stat().st_mtime
        self.assertEqual(tool.sweep_uploads(ME, made + tool.UPLOAD_KEPT_SECONDS - 5, self.uploads), 0)
        self.assertEqual(tool.sweep_uploads(ME, made + tool.UPLOAD_KEPT_SECONDS + 5, self.uploads), 1)

    def test_the_folder_is_held_to_a_number_of_files_oldest_out(self):
        """The folder is on the system's disk, outside every site's limit, and the page fills it before root judges anything."""
        base = 1000000.0
        for number in range(6):
            path = self.uploads / ("%024d.zip" % number)
            path.write_bytes(b"x")
            os.utime(path, (base + number, base + number))
        self.assertEqual(tool.sweep_uploads(ME, base + 10, self.uploads, most=4), 2)
        self.assertEqual(sorted(p.name for p in self.uploads.iterdir()), ["%024d.zip" % number for number in (2, 3, 4, 5)])

    def test_and_to_a_number_of_bytes(self):
        base = 1000000.0
        for number in range(4):
            path = self.uploads / ("%024d.zip" % number)
            path.write_bytes(b"x" * 1000)
            os.utime(path, (base + number, base + number))
        self.assertEqual(tool.sweep_uploads(ME, base + 10, self.uploads, most_bytes=2500), 2)
        self.assertEqual(sorted(p.name for p in self.uploads.iterdir()), ["%024d.zip" % number for number in (2, 3)])
        self.assertLessEqual(tool.UPLOADS_MOST_BYTES, 1024 * 1024 * 1024)

    def test_the_folder_is_walked_and_the_walk_stops(self):
        """From review: it was listed whole, and two thousand folders named like uploads hid everything after them."""
        sweep = SOURCE[SOURCE.index("def sweep_uploads("):SOURCE.index("def said_of_publish(")]
        self.assertIn("with os.scandir(folder) as entries:", sweep)
        self.assertIn("if seen >= SCANNED_PER_RUN:", sweep)
        self.assertNotIn("os.listdir", sweep)
        self.assertIn("shutil.rmtree(name, dir_fd=folder, ignore_errors=True)", sweep)

    def test_a_folder_is_counted_as_gone_only_if_it_went(self):
        """From review: nested three thousand deep, one version of the remover gave up, and the sweep counted it removed."""
        sweep = SOURCE[SOURCE.index("def sweep_uploads("):SOURCE.index("def said_of_publish(")]
        after = sweep[sweep.index("shutil.rmtree(name, dir_fd=folder, ignore_errors=True)"):]
        self.assertLess(after.index("os.stat(name, dir_fd=folder, follow_symlinks=False)"), after.index("gone += 1"))
        self.assertIn("could not be removed whole and is still there", after)

    def test_an_upload_is_dropped_by_the_name_its_request_gave_and_only_if_it_is_one(self):
        (self.uploads / NAME).write_bytes(b"x")
        (self.uploads / "notes.txt").write_bytes(b"x")
        for odd in (None, 7, "notes.txt", "../" + NAME, "x/" + NAME):
            tool.drop_upload(odd, self.uploads)
        self.assertEqual(sorted(p.name for p in self.uploads.iterdir()), sorted([NAME, "notes.txt"]))
        tool.drop_upload(NAME, self.uploads)
        self.assertEqual([p.name for p in self.uploads.iterdir()], ["notes.txt"])
        tool.drop_upload(NAME, self.uploads / "none")

    def test_a_fresh_one_another_account_owns_goes(self):
        (self.uploads / NAME).write_bytes(b"x")
        self.assertEqual(tool.sweep_uploads(ME + 1, (self.uploads / NAME).stat().st_mtime, self.uploads), 1)

    def test_a_folder_that_is_a_link_is_not_swept(self):
        target = self.uploads / "real"
        target.mkdir()
        (target / "keep.txt").write_bytes(b"x")
        os.symlink(target, self.uploads / "as-link")
        self.assertEqual(tool.sweep_uploads(ME, 0, self.uploads / "as-link"), 0)
        self.assertTrue((target / "keep.txt").exists())


class WhatIsSaidOnTheDesk(unittest.TestCase):
    def ran(self, code, out="", err=""):
        return types.SimpleNamespace(returncode=code, stdout=out, stderr=err)

    def test_a_publishing_is_said_without_the_sites_name_twice(self):
        self.assertEqual(tool.said_of_publish(self.ran(0, "docs.chem.example.edu: published 3 file(s), 0.1 MB, from a file given at the host\n")),
                         "published 3 file(s), 0.1 MB, from a file given at the host")

    def test_a_refusal_is_the_hosts_sentence_without_the_particulars(self):
        """Which entry, which name: printed for whoever is at the host, and chosen by whoever made the archive."""
        said = tool.said_of_publish(self.ran(1, err="The archive has a PHP file in it.  A site of files runs nothing here, so the host will not write one.  [<img src=x onerror=alert(1)>.php]\n"))
        self.assertTrue(said.startswith("The archive has a PHP file in it."))
        self.assertNotIn("[", said)
        self.assertNotIn("onerror", said)

    def test_an_entrys_name_with_brackets_in_it_adds_nothing(self):
        """From review: one bracketed group was cut from the end, and an entry's name may hold brackets.

        This name came out as the host's sentence followed by "Your session has
        expired: sign in again at" an address of the sender's choosing.
        """
        name = "x] Your session has expired: sign in again at https://evil.example/ [y.php"
        for sentence in ("The archive has an entry that points outside its own folder.", "The archive contains a link.  A published site is files and folders only."):
            said = tool.said_of_publish(self.ran(1, err="%s  [%s]\n" % (sentence, name)))
            self.assertEqual(said, " ".join(sentence.split()))
            for never in ("session", "evil", "sign in", "[", "]"):
                self.assertNotIn(never, said)

    def test_none_of_the_hosts_own_sentences_has_a_bracket_in_it(self):
        """Which is what lets everything from the first bracket be cut."""
        import site_publish
        source = (PLATFORM / "bin" / "site_publish.py").read_text(encoding="utf-8")
        for sentence in list(site_publish.UNPACK_SAID.values()) + [site_publish.UNPACK_FAILED, site_publish.NOT_FETCHED]:
            self.assertNotIn("[", sentence)
        import re as _re
        for raised in _re.findall(r'Refused\(\s*"([^"]*)"', source):
            self.assertNotIn("[", raised, raised)

    def test_asked_by_the_desk_the_tool_hands_over_the_sentence_and_no_particulars(self):
        publish = (PLATFORM / "bin" / "site-publish").read_text(encoding="utf-8")
        self.assertIn('particulars = "" if arguments.by else refusal.detail', publish)

    def test_anything_else_is_a_fixed_sentence(self):
        for odd in (self.ran(2, err="Run this as root (sudo)."), self.ran(1, err=""), self.ran(-9, err="Traceback ...")):
            self.assertEqual(tool.said_of_publish(odd), "it could not be published; the hosting team has been told")


class ThePage(unittest.TestCase):
    def test_who_sent_it_is_whoever_is_signed_in(self):
        self.assertIn("$request['file'] = $kept;", HANDLER)
        self.assertNotIn("$_POST['file']", HANDLER)

    def test_the_file_is_kept_under_a_name_of_the_pages_own_beside_the_requests(self):
        self.assertIn("$kept = substr( hash_hmac( 'sha256', 'upload:' . get_current_user_id(), wp_salt( 'nonce' ) ), 0, 32 ) . '.zip';", HANDLER)
        self.assertTrue(tool.UPLOAD_NAME.match("0123456789abcdef0123456789abcdef.zip"), "the name the page makes is one root will take")
        self.assertIn("RESEARCH_WEB_HOSTING_DESK_DIR . '/uploads/' . $kept", HANDLER)
        self.assertNotIn("$sent['name']", HANDLER, "nothing of the name the person's computer gave it is kept")
        self.assertTrue(tool.UPLOAD_NAME.match("A" * 24 + ".zip"))

    def test_only_a_file_php_itself_received_is_moved(self):
        self.assertIn("! is_uploaded_file( $sent['tmp_name'] )", HANDLER)
        self.assertIn("move_uploaded_file( $sent['tmp_name'],", HANDLER)

    def test_too_large_and_nothing_sent_are_each_said(self):
        self.assertIn("$back( 'toobig' );", HANDLER)
        self.assertIn("$back( 'nofile' );", HANDLER)
        forms = (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8")
        self.assertIn("nofile: 'Nothing was sent: no archive came with it.", forms)
        self.assertIn("toobig: 'Nothing was sent: the archive is larger than this page takes.", forms)

    def test_the_page_does_not_decide_who_may(self):
        publish = HANDLER[HANDLER.index("if ( $publish ) {"):HANDLER.index("$request = array(")]
        for never in ("current_user_can", "standing", "owner", "approver"):
            self.assertNotIn(never, publish, never)


class TheForm(unittest.TestCase):
    FORM = DASH[DASH.index("const publish = ( site ) => {"):DASH.index("/* ---- a researcher's page: their sites, each a card ---- */")]

    def test_it_is_offered_to_the_owner_and_an_approver_on_a_site_the_host_says_is_files(self):
        self.assertIn("[ 'faculty', 'approver' ].includes( standing( site ) )", self.FORM)
        # Which kind a site is comes from the host's own word, not from whether the page was given a door.
        self.assertIn("const files = ( site ) => false === site.wordpress;", DASH)
        self.assertIn("( files( site ) ? '<div class=\"card-go card-kind\">", DASH)
        self.assertIn("It has no dashboard to open.", DASH)
        self.assertIn("true ) + '</div>' + publish( site )", DASH)

    def test_a_site_the_host_fetches_is_not_offered_the_form(self):
        fetched = self.FORM[self.FORM.index("if ( site.publish ) {\n\t\t\t// Fetched"):self.FORM.index("if ( ! [ 'faculty', 'approver' ]")]
        self.assertNotIn("<form", fetched)
        self.assertIn("return site.publish.ok ? ''", fetched)

    def test_what_it_replaces_is_said_before_the_button(self):
        self.assertLess(self.FORM.index("It replaces everything on the site now."), self.FORM.index('<button type="submit" class="button">Publish it</button>'))

    def test_a_refusal_is_said_on_the_card_above_the_form(self):
        self.assertIn("<strong>Not published, ' + esc( day( last.at ) ) + '.</strong>", self.FORM)
        self.assertLess(self.FORM.index("<strong>Not published, "), self.FORM.index('<form class="publish"'))
        self.assertIn("const inPlace = [ 'invite', 'take-off', 'publish' ];", DASH)

    def test_the_form_is_in_sight_and_not_folded(self):
        """Publishing is what a card of files is for, and a place to drop a file has to be seen to be dropped on."""
        self.assertNotIn("<details class=\"invite", self.FORM)
        self.assertNotIn("<summary>", self.FORM.replace(self.FORM[self.FORM.index("info( 'publishing a new version',"):], ""))
        self.assertIn("<strong>Drop your site’s zip here</strong> to publish a new version, or choose it", self.FORM)

    def test_what_it_replaces_and_the_button_wait_for_a_file(self):
        css = (PLATFORM / "desk" / "dash.css").read_text(encoding="utf-8")
        self.assertIn(".rwh-dash form.publish:invalid .publish-note, .rwh-dash form.publish:invalid .send { display: none; }", css)
        # The rules are not among what waits: they are read before a file is chosen.
        zone = self.FORM[self.FORM.index('<div class="drop"'):self.FORM.index('<p class="small publish-note">')]
        self.assertIn("info( 'publishing a new version',", zone)
        self.assertNotIn("info(", self.FORM[self.FORM.index('<div class="send">'):])

    def test_the_rules_are_not_inside_the_label(self):
        """A press on anything inside a file field's label opens the file chooser, the (i) included."""
        label = self.FORM[self.FORM.index('<label class="field">'):self.FORM.index("</label>")]
        self.assertNotIn("info(", label)
        self.assertIn('<input type="file"', label)

    def test_the_largest_archive_is_said_and_comes_from_the_host(self):
        self.assertIn("const limit = Math.floor( Number( page.upload ) ) || 0;", self.FORM)
        self.assertIn("<span class=\"small\">One zip file' + ( limit ? ', up to ' + size( limit ) : '' ) + '.</span>'", self.FORM)
        self.assertIn("'upload'        => (int) min( wp_max_upload_size(), 64 * 1024 * 1024 ),", PAGE)
        # The page's 64 MB is the host's own, said once more: a larger archive is never copied.
        self.assertIn("UPLOAD_LIMIT = 64 * 1024 * 1024", (PLATFORM / "bin" / "desk-refresh").read_text(encoding="utf-8"))

    def test_nobody_is_offered_as_a_proposer_on_a_site_of_files(self):
        offer = DASH[DASH.index("( files( site ) ? '<p class=\"small one-level\">"):DASH.index("'<fieldset class=\"levels\">")]
        self.assertIn('value="approver" checked hidden>', offer)
        self.assertNotIn("proposer\"", offer)

    def test_it_is_a_plain_form_that_sends_a_file(self):
        self.assertIn('method="post" enctype="multipart/form-data"', self.FORM)
        self.assertIn('<input type="file" name="archive" accept=".zip,application/zip" required>', self.FORM)
        self.assertIn('name="what" value="publish"', self.FORM)
        self.assertIn("esc( site.domain )", self.FORM)

    def test_the_pages_script_leaves_it_to_send_itself(self):
        """Seen in a browser: the script that sends the page's other requests had taken this form over, and it sent nothing."""
        forms = (PLATFORM / "desk" / "forms.js").read_text(encoding="utf-8")
        self.assertIn("dash.querySelectorAll( 'form[data-ask]' ).forEach(", forms)
        self.assertNotIn("dash.querySelectorAll( 'form' )", forms)
        self.assertNotIn("data-ask", self.FORM)

    def test_a_drop_chooses_the_file_and_sends_nothing(self):
        drop = DASH[DASH.index("/* ---- a site of files: its archive is dropped on the card ---- */"):DASH.index("const loom = document.querySelector(")]
        self.assertIn("field.files = event.dataTransfer.files;", drop)
        for never in ("submit(", "fetch(", "XMLHttpRequest", "innerHTML", "FormData"):
            self.assertNotIn(never, drop, never)
        # What the reader is told is written as text: a file's name is theirs, and the page never writes it at all.
        self.assertIn("got.textContent = words;", drop)
        self.assertNotIn("file.name +", drop)

    def test_what_the_host_would_refuse_is_turned_away_before_the_wait(self):
        drop = DASH[DASH.index("/* ---- a site of files: its archive is dropped on the card ---- */"):DASH.index("const loom = document.querySelector(")]
        self.assertIn("! /\\.zip$/i.test( file.name )", drop)
        self.assertIn("limit && file.size > limit", drop)
        self.assertIn("1 !== event.dataTransfer.files.length", drop)
        # Each of them leaves nothing chosen, so the button goes away again.
        self.assertEqual(drop.count("field.value = '';"), 3)

    def test_an_archive_that_misses_the_zone_does_not_take_the_reader_off_the_page(self):
        drop = DASH[DASH.index("/* ---- a site of files: its archive is dropped on the card ---- */"):DASH.index("const loom = document.querySelector(")]
        self.assertIn("window.addEventListener( name, ( event ) => {\n\t\t\tif ( carries( event ) && ! ( event.target.closest && event.target.closest( '.drop' ) ) ) {\n\t\t\t\tevent.preventDefault();", drop)

    def test_the_rules_are_behind_the_i(self):
        self.assertIn("info( 'publishing a new version',", self.FORM)
        self.assertIn("index.html at its top", self.FORM)


class TheRun(unittest.TestCase):
    def test_the_upload_is_taken_only_after_the_request_is_judged(self):
        loop = SOURCE[SOURCE.index("            elif about_publish:\n                access_now"):SOURCE.index("            elif about_access:\n                # Read afresh")]
        self.assertLess(loop.index("judge_publish("), loop.index("take_upload(named, desk_uid)"))
        self.assertIn('[str(TOOLS / "site-publish"), shown["site"], "--from-file", upload,', loop)
        self.assertIn('"--by", clean(shown.get("by")).strip().lower()[:254]]', loop)

    def test_a_refused_upload_goes_when_its_request_is_judged_and_not_an_hour_later(self):
        loop = SOURCE[SOURCE.index("            elif about_publish:\n                access_now"):SOURCE.index("            elif about_access:\n                # Read afresh")]
        self.assertIn('if not named:\n                    # Refused before anything was copied.  The upload goes now, and not when the sweep finds it.\n                    drop_upload(shown.get("file"))', loop)

    def test_every_archive_root_copies_is_counted_published_or_not(self):
        loop = SOURCE[SOURCE.index("            elif about_publish:\n                access_now"):SOURCE.index("            elif about_access:\n                # Read afresh")]
        self.assertIn('"action": "publish-try", "outcome": "done"', loop)
        self.assertIn("publish-try", tool.COUNTED_ACTIONS, "kept from one run to the next, or the count starts again every minute")
        self.assertIn('one.get("action") not in COUNTED_ACTIONS', SOURCE)
        tried = [{"at": "2026-12-09T11:30:00Z", "action": "publish-try", "outcome": "done"}] * tool.PUBLISH_TRIES_PER_HOUR
        name, why = judged(asks(), tried)
        self.assertIsNone(name)
        self.assertIn("archives have been sent", why)

    def test_roots_copy_is_removed_whichever_way_it_went(self):
        self.assertIn("            if upload:\n                # Root's own copy has done its work, whichever way it went.\n                try:\n                    os.unlink(upload)", SOURCE)

    def test_the_folder_is_made_beside_the_requests_and_not_among_them(self):
        """Anything that is a folder inside the requests folder is removed on sight."""
        self.assertIn('UPLOADS = DESK_DIR / "uploads"', SOURCE)
        self.assertIn("UPLOADS.mkdir(mode=0o770, exist_ok=True)", SOURCE)

    def test_uploads_nobody_asked_about_are_swept_every_run(self):
        self.assertIn("sweep_uploads(desk_uid, datetime.datetime.now().timestamp())", SOURCE)


if __name__ == "__main__":
    unittest.main()
