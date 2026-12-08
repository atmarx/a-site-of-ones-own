"""Making and copying off the key, the nightly run, and the fetch
(platform/bin/backup-key, backup-sites, backup-fetch)."""

import contextlib
import datetime
import importlib.machinery
import importlib.util
import io
import json
import os
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_backups as backups  # noqa: E402


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(PLATFORM / "bin" / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


key_tool, sites_tool, fetch_tool = load("backup-key"), load("backup-sites"), load("backup-fetch")

KEY = bytes(range(32))
KEY_TEXT = backups.key_text(KEY)
CHECK = backups.fingerprint(KEY)
SFTP_CONF = {"BACKUP_RESTIC": "sftp:keeper@backups.example.test:/data/restic", "BACKUP_RETENTION_DAYS": "30"}


class Done:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


class Elsewhere(unittest.TestCase):
    """Every path the tools write to, moved into a folder of the test's own."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        # The tools talk to a person; a test run should not.
        self.said = contextlib.ExitStack()
        self.told = self.said.enter_context(contextlib.redirect_stderr(io.StringIO()))
        self.said.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.addCleanup(self.said.close)
        root = Path(self.folder.name)
        self.saved = {name: getattr(backups, name) for name in ("KEY_FILE", "COPIED", "STAGING", "STATE", "PROVEN")}
        backups.KEY_FILE, backups.COPIED = root / "key", root / "state" / "copied.json"
        backups.PROVEN = root / "restore-proven"
        backups.STAGING, backups.STATE = root / "staging", root / "state"
        backups.STAGING.mkdir()
        backups.STATE.mkdir()
        self.saved_marker = sites_tool.MAINTAINED
        sites_tool.MAINTAINED = backups.STATE / "last-backup-maintenance"
        self.root = root

    def tearDown(self):
        for name, value in self.saved.items():
            setattr(backups, name, value)
        sites_tool.MAINTAINED = self.saved_marker


# ----------------------------------------------------------------- backup-key --

class TheRecoverySheet(unittest.TestCase):
    def sheet(self, conf=SFTP_CONF):
        return key_tool.sheet_text(KEY, conf, "web.example.test", "2026-12-06T12:00:00Z", "pat", "v0.1.0")

    def test_it_carries_the_key_the_check_and_where_the_backups_are(self):
        sheet = self.sheet()
        self.assertEqual(backups.parse_key("".join(sheet.split("1. THE BACKUP KEY")[1].split("Check:")[0].split())), KEY)
        self.assertIn("Check: %s" % CHECK, sheet)
        self.assertIn("sftp:keeper@backups.example.test:/data/restic", sheet)
        self.assertIn("web.example.test", sheet)
        self.assertIn("v0.1.0", sheet)

    def test_it_says_what_it_does_not_know_and_leaves_a_blank(self):
        sheet = self.sheet()
        self.assertIn("break-glass", sheet)
        self.assertIn("This tool does not know them", sheet)
        self.assertIn("bootstrap settings file:  ____", sheet)

    def test_it_says_how_to_bring_the_host_back(self):
        sheet = self.sheet()
        self.assertLess(sheet.index("backup-key install"), sheet.index("backup-fetch --all"))

    def test_over_sftp_it_says_the_access_key_is_not_here(self):
        self.assertIn("That key is not on this sheet", self.sheet())

    def test_on_azure_it_names_the_account_and_the_role_a_rebuilt_vm_needs(self):
        sheet = self.sheet({"BACKUP_RESTIC": "azure:site-backups:/", "BACKUP_STORAGE_ACCOUNT": "examplebackups"})
        self.assertIn("Storage account: examplebackups", sheet)
        self.assertIn("Storage Blob Data Contributor", sheet)

    def test_for_a_mounted_folder_it_asks_where_the_mounts_credential_is_kept(self):
        sheet = self.sheet({"BACKUP_RESTIC": "/mnt/backups/restic"})
        self.assertIn("/mnt/backups/restic", sheet)
        self.assertIn("where the credential that mounts it is kept", sheet)
        self.assertLessEqual(len(sheet.splitlines()), 60)

    def test_with_no_destination_set_it_leaves_a_blank_and_does_not_fail(self):
        self.assertIn("Not set on this host yet", self.sheet({}))

    def test_it_fits_a_page_and_a_printer(self):
        sheet = self.sheet()
        self.assertLessEqual(len(sheet.splitlines()), 60)
        self.assertLessEqual(max(len(line) for line in sheet.splitlines()), 80)
        sheet.encode("ascii")

    def test_it_says_to_write_the_check_on_the_envelope_and_why(self):
        sheet = self.sheet()
        self.assertIn("Write the check on the outside of the envelope", sheet)
        self.assertIn("envelope unopened", sheet)
        self.assertIn("everything on it is on this paper", sheet)
        # The check is the only part of the sheet meant for the outside.
        self.assertEqual(sheet.count(CHECK), 1)


class CopyingItOff(Elsewhere):
    def test_the_ceremony_names_the_check_for_the_envelope_before_and_after(self):
        out = io.StringIO()
        key_tool.do_sheet(KEY, SFTP_CONF, ask=lambda prompt: KEY_TEXT[:4], out=out, pick=lambda count: 0)
        said = out.getvalue()
        before, after = said.split("Recorded: the key was copied off")
        self.assertIn("write the check (%s) on the outside" % CHECK, before)
        self.assertIn("Is the check, %s, written on the outside of the envelope?" % CHECK, after)
        self.assertNotIn(KEY_TEXT[:8], after)

    def test_status_says_where_else_the_check_belongs_once_copied(self):
        backups.write_key(KEY)
        backups.record_copied(KEY, "pat", "2026-12-06T12:00:00Z", "sheet")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(key_tool.do_status(), key_tool.COPIED_OK)
        self.assertIn(CHECK, out.getvalue())
        self.assertIn("outside of the envelope", out.getvalue())

    def test_typing_the_group_asked_for_records_who_and_when_and_not_the_key(self):
        out, asked = io.StringIO(), []

        def answer(prompt):
            asked.append(prompt)
            return " " + backups.grouped(KEY_TEXT[28:]).split()[2].lower() + " "
        # Place 9 of 13: line 2, group 3.
        status = key_tool.do_sheet(KEY, SFTP_CONF, ask=answer, out=out, pick=lambda count: 9)
        self.assertEqual(status, 0)
        self.assertIn("group 3 on line 2", asked[0])
        record = backups.copied_record(KEY)
        self.assertEqual(record["how"], "sheet")
        self.assertNotIn(KEY_TEXT, backups.COPIED.read_text())
        self.assertIn(backups.grouped(KEY_TEXT[:28]), out.getvalue())

    def test_any_of_the_thirteen_groups_can_be_asked_for_and_each_is_on_the_sheet(self):
        sheet = key_tool.sheet_text(KEY, SFTP_CONF, "host.example.test", "2026-12-06 12:00 UTC", "root")
        printed = [line.split() for line in sheet.splitlines() if line.startswith("   ") and len(line.split()) in (6, 7)
                   and all(len(group) == 4 for group in line.split())]
        seen = set()
        for number in range(13):
            line, place, group = key_tool.group_to_ask(KEY, pick=lambda count: number)
            self.assertEqual(printed[line - 1][place - 1], group)
            seen.add((line, place))
        self.assertEqual(len(seen), 13)
        self.assertEqual("".join("".join(row) for row in printed), KEY_TEXT)

    def test_the_check_is_not_enough_because_other_commands_show_it(self):
        answers = iter([CHECK, "q"])
        out = io.StringIO()
        status = key_tool.do_sheet(KEY, SFTP_CONF, ask=lambda prompt: next(answers), out=out, pick=lambda count: 0)
        self.assertEqual(status, key_tool.NOT_COPIED)
        self.assertIsNone(backups.copied_record(KEY))
        self.assertIn("That is not what the sheet has there", out.getvalue())

    def test_a_wrong_group_is_asked_again_and_stopping_records_nothing(self):
        answers = iter([KEY_TEXT[4:8], "q"])
        out = io.StringIO()
        status = key_tool.do_sheet(KEY, SFTP_CONF, ask=lambda prompt: next(answers), out=out, pick=lambda count: 0)
        self.assertEqual(status, key_tool.NOT_COPIED)
        self.assertIsNone(backups.copied_record(KEY))

    def test_a_closed_terminal_is_a_stop_and_not_a_confirmation(self):
        def gone(prompt):
            raise EOFError
        self.assertEqual(key_tool.do_sheet(KEY, SFTP_CONF, ask=gone, out=io.StringIO()), key_tool.NOT_COPIED)
        self.assertIsNone(backups.copied_record(KEY))

    def test_the_sheet_can_be_written_to_a_file_and_never_over_one(self):
        target = self.root / "sheet.txt"
        key_tool.do_sheet(KEY, SFTP_CONF, to=str(target), ask=lambda prompt: KEY_TEXT[:4], out=io.StringIO(),
                          pick=lambda count: 0)
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        self.assertIn(CHECK, target.read_text())
        self.assertEqual(key_tool.do_sheet(KEY, SFTP_CONF, to=str(target), ask=lambda prompt: CHECK, out=io.StringIO()), 1)

    def test_status_tells_a_copied_key_from_one_nobody_holds_from_none(self):
        self.assertEqual(key_tool.do_status(quiet=True), key_tool.NO_KEY)
        backups.write_key(KEY)
        self.assertEqual(key_tool.do_status(quiet=True), key_tool.NOT_COPIED)
        backups.record_copied(KEY, "pat", "2026-12-06T12:00:00Z", "sheet")
        self.assertEqual(key_tool.do_status(quiet=True), key_tool.COPIED_OK)


class MakingAndPuttingBack(Elsewhere):
    def test_a_second_key_is_never_made_over_the_first(self):
        backups.write_key(KEY)
        self.assertEqual(key_tool.do_mint(SFTP_CONF, sheet=False), 1)
        self.assertEqual(backups.load_key(), KEY)

    def test_a_key_made_away_from_a_terminal_is_made_and_marked_as_held_by_nobody(self):
        self.assertEqual(key_tool.do_mint(SFTP_CONF, sheet=False), key_tool.NOT_COPIED)
        self.assertEqual(len(backups.load_key()), backups.KEY_BYTES)
        self.assertIsNone(backups.copied_record(backups.load_key()))

    def test_two_hosts_never_make_the_same_key(self):
        key_tool.do_mint(SFTP_CONF, sheet=False)
        first = backups.load_key()
        backups.KEY_FILE.unlink()
        key_tool.do_mint(SFTP_CONF, sheet=False)
        self.assertNotEqual(first, backups.load_key())

    def test_a_rebuilt_host_takes_the_key_from_the_sheet_file(self):
        sheet = self.root / "sheet.txt"
        sheet.write_text(key_tool.sheet_text(KEY, SFTP_CONF, "old.example.test", "2026-12-06T12:00:00Z", "pat"))
        out = io.StringIO()
        self.assertEqual(key_tool.do_install(str(sheet), out=out), 0)
        self.assertEqual(backups.load_key(), KEY)
        self.assertEqual(backups.copied_record(KEY)["how"], "installed from a copy")

    def test_a_typed_key_must_agree_with_the_typed_check(self):
        mistyped = KEY_TEXT[:-1] + ("A" if KEY_TEXT[-1] != "A" else "B")
        answers = iter([CHECK])
        sheet = self.root / "bare.txt"
        sheet.write_text(mistyped + "\n")
        self.assertEqual(key_tool.do_install(str(sheet), ask=lambda prompt: next(answers), out=io.StringIO()), 1)
        self.assertFalse(backups.KEY_FILE.exists())
        # It must not offer the check that would make the wrong key pass.
        self.assertNotIn(backups.fingerprint(backups.parse_key(mistyped)), self.told.getvalue())
        answers = iter([CHECK])
        sheet.write_text(backups.grouped(KEY_TEXT) + "\n")
        self.assertEqual(key_tool.do_install(str(sheet), ask=lambda prompt: next(answers), out=io.StringIO()), 0)
        self.assertEqual(backups.load_key(), KEY)

    def test_installing_never_replaces_a_key_that_is_there(self):
        backups.write_key(bytes(32))
        sheet = self.root / "sheet.txt"
        sheet.write_text(key_tool.sheet_text(KEY, SFTP_CONF, "old.example.test", "2026-12-06T12:00:00Z", "pat"))
        self.assertEqual(key_tool.do_install(str(sheet), out=io.StringIO()), 1)
        self.assertEqual(backups.load_key(), bytes(32))


# --------------------------------------------------------------- backup-sites --

class Panel:
    """Stands in for the control panel: lists sites and writes an archive where told."""

    def __init__(self, names, broken=()):
        self.names, self.broken, self.calls = list(names), set(broken), []

    def __call__(self, command, **keywords):
        self.calls.append(command)
        if command[:2] == ["virtualmin", "list-domains"]:
            return Done(stdout="".join("%s\n" % name for name in self.names))
        folder = Path(command[command.index("--dest") + 1])
        if "--all-virtualmin" in command:
            (folder / "virtualmin.tar.gz").write_bytes(b"panel settings")
            return Done()
        name = command[command.index("--domain") + 1]
        if name in self.broken:
            return Done(1, stdout="Backup failed: the database could not be dumped")
        (folder / ("%s.tar" % name)).write_bytes(b"site archive")
        return Done()


class Carrier:
    """Stands in for restic: remembers what it was handed and what was there at the time."""

    def __init__(self, broken=(), unchecked=(), unread=(), unsized=()):
        self.sent, self.checked, self.forgotten, self.broken = {}, [], [], set(broken)
        self.unchecked, self.unread, self.unsized = set(unchecked), set(unread), set(unsized)

    def ensure(self, name):
        return True

    def kept(self, name):
        if name in self.unsized:
            raise backups.BackupError("restic stats failed for %s (exit 1): connection lost" % name)
        return 4096, 7

    def backup(self, name, folder):
        if name in self.broken:
            raise backups.BackupError("restic backup failed for %s (exit 1): connection lost" % name)
        self.sent[name] = (Path(folder), sorted(path.name for path in Path(folder).iterdir()),
                           (Path(folder) / "sites.txt").read_text() if (Path(folder) / "sites.txt").exists() else None)
        return {"total_bytes_processed": 12, "data_added_packed": 3, "snapshot_id": "abcdef0123456789"}

    def check(self, name, read=None):
        self.checked.append((name, read))
        if name in (self.unread if read else self.unchecked):
            raise backups.BackupError("restic check failed for %s (exit 1): pack file cannot be read" % name)

    def forget(self, name, days):
        self.forgotten.append((name, days))


class TheNightlyRun(Elsewhere):
    def night(self, panel, carrier, now=None, room=lambda: True):
        said = []
        sent, failed = sites_tool.night(SFTP_CONF, carrier, run=panel, say=said.append, now=now, room=room)
        return sent, failed, said

    def test_each_site_goes_alone_with_its_old_addresses_uncompressed(self):
        panel, carrier = Panel(["a.example.test", "b.example.test"]), Carrier()
        sent, failed, _ = self.night(panel, carrier)
        self.assertEqual((sent, failed), (["a.example.test", "b.example.test"], []))
        site_calls = [call for call in panel.calls if "--domain" in call]
        self.assertEqual(len(site_calls), 2)
        for call in site_calls:
            self.assertIn("--parent", call)
            self.assertIn("--all-features", call)
            self.assertEqual(call[call.index("--compression") + 1], "tar")
            self.assertNotIn("--all-domains", call)
        self.assertEqual(panel.calls[0], ["virtualmin", "list-domains", "--toplevel", "--name-only"])

    def test_the_download_cache_is_left_out_and_wordpress_own_folders_are_not(self):
        panel = Panel(["a.example.test"])
        self.night(panel, Carrier())
        call = next(call for call in panel.calls if "--domain" in call)
        left_out = [call[i + 1] for i, word in enumerate(call) if word == "--exclude"]
        self.assertIn(".wp-cli/cache", left_out)
        self.assertNotIn("public_html/wp-content/upgrade", left_out)
        self.assertNotIn("tmp", left_out)
        self.assertNotIn("public_html/wp-content/uploads", left_out)

    def test_restic_is_only_ever_pointed_at_the_staging_folder(self):
        carrier = Carrier()
        self.night(Panel(["a.example.test"]), carrier)
        for name, (folder, _, _) in carrier.sent.items():
            self.assertEqual(folder, backups.STAGING / name)

    def test_staging_is_emptied_after_every_site_and_after_a_failure(self):
        carrier = Carrier(broken=["b.example.test"])
        self.night(Panel(["a.example.test", "b.example.test"]), carrier)
        self.assertEqual(list(backups.STAGING.iterdir()), [])

    def test_one_site_failing_does_not_stop_the_others_and_is_named(self):
        panel, carrier = Panel(["a.example.test", "b.example.test", "c.example.test"], broken=["b.example.test"]), Carrier()
        sent, failed, said = self.night(panel, carrier)
        self.assertEqual(sent, ["a.example.test", "c.example.test"])
        self.assertEqual(failed, ["b.example.test"])
        self.assertTrue(any("b.example.test: FAILED" in line and "database" in line for line in said))

    def test_the_hosts_own_backup_lists_only_the_sites_that_were_sent(self):
        carrier = Carrier(broken=["b.example.test"])
        self.night(Panel(["a.example.test", "b.example.test"]), carrier)
        _, names, listing = carrier.sent["_host"]
        self.assertEqual(listing, "a.example.test\n")
        self.assertIn("virtualmin.tar.gz", names)

    def test_a_name_that_is_not_a_site_address_is_failed_and_never_staged(self):
        panel, carrier = Panel(["../../etc", "a.example.test"]), Carrier()
        sent, failed, _ = self.night(panel, carrier)
        self.assertEqual((sent, failed), (["a.example.test"], ["../../etc"]))
        self.assertFalse(any("../../etc" in call for call in panel.calls if "--domain" in call))

    def test_a_full_disk_stops_before_staging_anything(self):
        panel, carrier = Panel(["a.example.test"]), Carrier()
        sent, failed, said = self.night(panel, carrier, room=lambda: False)
        self.assertEqual((sent, failed), ([], ["a.example.test"]))
        self.assertFalse(any("--domain" in call for call in panel.calls))

    def test_every_repository_is_checked_the_night_it_is_written(self):
        carrier = Carrier()
        self.night(Panel(["a.example.test"]), carrier, now=0)
        self.assertEqual([check for check in carrier.checked if check[1] is None], [("a.example.test", None), ("_host", None)])

    def test_weekly_upkeep_runs_when_due_and_not_again_the_next_night(self):
        carrier = Carrier()
        self.night(Panel(["a.example.test"]), carrier)
        self.assertEqual(carrier.forgotten, [("a.example.test", 30), ("_host", 30)])
        self.assertIn(("a.example.test", "5%"), carrier.checked)
        again = Carrier()
        self.night(Panel(["a.example.test"]), again)
        self.assertEqual(again.forgotten, [])
        late = Carrier()
        self.night(Panel(["a.example.test"]), late, now=sites_tool.MAINTAINED.stat().st_mtime + 7 * 86400)
        self.assertEqual(len(late.forgotten), 2)

    def test_keeping_everything_means_nothing_is_ever_dropped(self):
        carrier, said = Carrier(), []
        sites_tool.night({"BACKUP_RETENTION_DAYS": "0"}, carrier, run=Panel(["a.example.test"]), say=said.append, room=lambda: True)
        self.assertEqual(carrier.forgotten, [])

    def test_only_this_platforms_own_settings_ride_in_the_hosts_backup(self):
        etc = self.root / "etc"
        etc.mkdir()
        for name in ("research-web-hosting.conf", "research-web-hosting-held.json", "research-web-hosting-restore-proven",
                     "rwh-backup.key", "shadow"):
            (etc / name).write_text("x")
        (etc / "research-web-hosting-held.d").mkdir()
        os.symlink("/etc/shadow", etc / "research-web-hosting-link")
        folder = sites_tool.fresh(backups.STAGING / "_host")
        sites_tool.host_archive(folder, ["a.example.test"], run=Panel([]), etc=etc)
        with tarfile.open(folder / "host-settings.tar.gz") as archive:
            # The day a restore was last proven rides along, so a rebuilt host still knows it.
            self.assertEqual(sorted(archive.getnames()), ["research-web-hosting-held.json",
                                                          "research-web-hosting-restore-proven", "research-web-hosting.conf"])
        self.assertEqual((folder / "host-settings.tar.gz").stat().st_mode & 0o777, 0o600)

    def test_a_staging_folder_swapped_for_a_link_is_refused(self):
        os.symlink("/etc", backups.STAGING / "a.example.test")
        with self.assertRaises(backups.BackupError):
            sites_tool.fresh(backups.STAGING / "a.example.test")
        with self.assertRaises(backups.BackupError):
            sites_tool.fresh(self.root / "somewhere-else")

    # -- the record it leaves for whatever shows a site's standing to a person --

    def record(self):
        return json.loads((backups.STATE / backups.STATUS_NAME).read_text())

    def test_it_leaves_a_record_of_each_site_and_the_host_for_root_alone(self):
        self.night(Panel(["a.example.test", "b.example.test"]), Carrier(), now=1796612400)
        record = self.record()
        self.assertEqual(sorted(record), ["host", "restore_proven", "sites", "written"])
        self.assertEqual(record["written"], "2026-12-07T03:00:00Z")
        self.assertEqual(sorted(record["sites"]), ["a.example.test", "b.example.test"])
        for line in list(record["sites"].values()) + [record["host"]]:
            self.assertEqual(line, {"last_attempt": "2026-12-07T03:00:00Z", "last_good": "2026-12-07T03:00:00Z",
                                    "checked": True, "kept_bytes": 4096, "kept_backups": 7})
        self.assertEqual((backups.STATE / backups.STATUS_NAME).stat().st_mode & 0o777, 0o600)
        self.assertEqual([path.name for path in backups.STATE.iterdir() if path.name.endswith(".new")], [])

    def test_a_site_that_fails_keeps_the_good_night_it_had_and_says_it_was_tried(self):
        self.night(Panel(["a.example.test", "b.example.test"]), Carrier(), now=1796612400)
        self.night(Panel(["a.example.test", "b.example.test"], broken=["b.example.test"]), Carrier(), now=1796698800)
        record = self.record()
        self.assertEqual(record["sites"]["a.example.test"]["last_good"], "2026-12-08T03:00:00Z")
        self.assertEqual(record["sites"]["b.example.test"], {
            "last_attempt": "2026-12-08T03:00:00Z", "last_good": "2026-12-07T03:00:00Z",
            "checked": False, "kept_bytes": 4096, "kept_backups": 7})

    def test_a_site_never_sent_has_no_good_night_at_all(self):
        self.night(Panel(["a.example.test"], broken=["a.example.test"]), Carrier(), now=1796612400)
        self.assertEqual(self.record()["sites"]["a.example.test"], {
            "last_attempt": "2026-12-07T03:00:00Z", "last_good": None,
            "checked": False, "kept_bytes": None, "kept_backups": None})

    def test_sent_and_then_failing_its_check_is_not_a_good_night(self):
        sent, failed, _ = self.night(Panel(["a.example.test"]), Carrier(unchecked=["a.example.test"]), now=1796612400)
        self.assertEqual((sent, failed), ([], ["a.example.test"]))
        line = self.record()["sites"]["a.example.test"]
        self.assertEqual((line["last_good"], line["checked"]), (None, False))

    def test_a_weekly_reading_back_that_fails_says_not_checked_and_only_for_that_site(self):
        carrier = Carrier(unread=["b.example.test"])
        _, failed, _ = self.night(Panel(["a.example.test", "b.example.test"]), carrier, now=1796612400)
        self.assertEqual(failed, ["upkeep of b.example.test"])
        record = self.record()
        self.assertTrue(record["sites"]["a.example.test"]["checked"])
        self.assertFalse(record["sites"]["b.example.test"]["checked"])
        self.assertEqual(record["sites"]["b.example.test"]["last_good"], "2026-12-07T03:00:00Z")
        self.assertTrue(record["host"]["checked"])

    def test_not_knowing_the_size_is_not_a_failed_backup(self):
        sent, failed, said = self.night(Panel(["a.example.test"]), Carrier(unsized=["a.example.test"]), now=1796612400)
        self.assertEqual((sent, failed), (["a.example.test"], []))
        line = self.record()["sites"]["a.example.test"]
        self.assertEqual((line["checked"], line["kept_bytes"], line["kept_backups"]), (True, None, None))
        self.assertTrue(any("how much is kept could not be read" in each for each in said))

    def test_a_site_that_has_left_the_host_leaves_the_record(self):
        self.night(Panel(["a.example.test", "b.example.test"]), Carrier(), now=1796612400)
        self.night(Panel(["a.example.test"]), Carrier(), now=1796698800)
        self.assertEqual(sorted(self.record()["sites"]), ["a.example.test"])

    def test_a_name_that_is_not_a_site_address_is_never_in_the_record(self):
        self.night(Panel(["../../etc", "a.example.test"]), Carrier(), now=1796612400)
        self.assertEqual(sorted(self.record()["sites"]), ["a.example.test"])

    def test_nothing_is_believed_from_an_old_record_that_is_not_the_shape_this_writes(self):
        (backups.STATE / backups.STATUS_NAME).write_text(json.dumps({"sites": {
            "a.example.test": {"last_good": "<b>yesterday</b>", "kept_bytes": "lots", "kept_backups": True},
            "b.example.test": "fine", "Not A Site": {"last_good": "2026-12-01T03:00:00Z"}}, "host": ["x"]}))
        self.night(Panel(["a.example.test", "b.example.test"], broken=["a.example.test", "b.example.test"]),
                   Carrier(), now=1796612400)
        record = self.record()
        for name in ("a.example.test", "b.example.test"):
            line = record["sites"][name]
            self.assertEqual((line["last_good"], line["kept_bytes"], line["kept_backups"]), (None, None, None))
        (backups.STATE / backups.STATUS_NAME).write_text("not json at all")
        self.night(Panel(["a.example.test"]), Carrier(), now=1796698800)
        self.assertTrue(self.record()["sites"]["a.example.test"]["checked"])

    def test_a_good_night_dated_after_tonight_is_not_carried(self):
        (backups.STATE / backups.STATUS_NAME).write_text(json.dumps({"sites": {
            "a.example.test": {"last_good": "2099-01-01T03:00:00Z", "kept_bytes": 5, "kept_backups": 1},
            "b.example.test": {"last_good": "2026-12-06T03:00:00Z", "kept_bytes": 5, "kept_backups": 1}}}))
        self.night(Panel(["a.example.test", "b.example.test"], broken=["a.example.test", "b.example.test"]),
                   Carrier(), now=1796612400)
        record = self.record()
        self.assertIsNone(record["sites"]["a.example.test"]["last_good"])
        self.assertEqual(record["sites"]["b.example.test"]["last_good"], "2026-12-06T03:00:00Z")

    def test_a_record_that_cannot_be_written_fails_the_run(self):
        with mock.patch.object(backups, "write_status", side_effect=OSError("disk full")):
            sent, failed, said = self.night(Panel(["a.example.test"]), Carrier(), now=1796612400)
        self.assertEqual(sent, ["a.example.test"])
        self.assertEqual(failed, ["the record of tonight's backups"])

    def test_a_proven_restore_is_a_date_a_person_wrote_and_nothing_else(self):
        today = datetime.date(2026, 12, 8)
        for text, believed in (("2026-12-07\n", "2026-12-07"), ("2026-12-07 the home rehearsal\n", "2026-12-07"),
                               ("2026-12-08", "2026-12-08"), ("2026-12-09", None), ("2026-13-40", None),
                               ("yesterday", None), ("", None), ("<script>2026-12-07", None)):
            backups.PROVEN.write_text(text)
            self.assertEqual(backups.restore_proven(today=today), believed, text)
        backups.PROVEN.unlink()
        self.assertIsNone(backups.restore_proven(today=today))
        os.symlink("/etc/hostname", backups.PROVEN)
        self.assertIsNone(backups.restore_proven(today=today))

    def test_the_record_carries_the_proven_date_and_null_until_someone_writes_one(self):
        self.night(Panel(["a.example.test"]), Carrier(), now=1796612400)
        self.assertIsNone(self.record()["restore_proven"])
        backups.PROVEN.write_text("2026-12-07\n")
        self.night(Panel(["a.example.test"]), Carrier(), now=1796698800)
        self.assertEqual(self.record()["restore_proven"], "2026-12-07")

    def test_asked_what_it_does_it_says_and_sends_nothing(self):
        out = io.StringIO()
        with mock.patch.object(sites_tool, "night") as night, contextlib.redirect_stdout(out):
            self.assertEqual(sites_tool.main(["--help"]), 0)
        night.assert_not_called()
        self.assertIn("Exit status", out.getvalue())

    def test_anything_else_after_its_name_is_refused_and_sends_nothing(self):
        err = io.StringIO()
        with mock.patch.object(sites_tool, "night") as night, contextlib.redirect_stderr(err):
            self.assertEqual(sites_tool.main(["--dry-run"]), 2)
        night.assert_not_called()
        self.assertIn("--dry-run", err.getvalue())


# --------------------------------------------------------------- backup-fetch --

class Shelf:
    """Stands in for restic on the way back: writes what a snapshot held into the folder."""

    def __init__(self, sites, missing=()):
        self.sites, self.missing, self.fetched = list(sites), set(missing), []

    def latest(self, name):
        if name in self.missing:
            raise backups.BackupError("There is no repository for %s." % name)
        return {"id": "snap-" + name, "time": "2026-12-06T03:20:00.5Z", "paths": ["/staging/" + name]}

    def restore(self, name, snapshot, folder):
        self.fetched.append(name)
        if name == "_host":
            (Path(folder) / "sites.txt").write_text("".join("%s\n" % site for site in self.sites))
        else:
            (Path(folder) / ("%s.tar" % name)).write_bytes(b"site archive")


class Fetching(Elsewhere):
    def test_everything_means_the_host_first_and_then_each_site_it_lists(self):
        shelf, said = Shelf(["a.example.test", "b.example.test"]), []
        failed = fetch_tool.fetch_all(shelf, self.root, say=said.append)
        self.assertEqual(failed, [])
        self.assertEqual(shelf.fetched, ["_host", "a.example.test", "b.example.test"])
        self.assertTrue((self.root / "a.example.test.tar").exists())

    def test_the_list_is_not_left_where_the_control_panel_would_trip_on_it(self):
        # Found by rebuilding a host: restore-domain --source FOLDER/ stops at
        # "sites.txt : Not a valid tar or tar.gz file".
        fetch_tool.fetch_all(Shelf(["a.example.test"]), self.root, say=lambda line: None)
        self.assertEqual(sorted(path.name for path in self.root.iterdir() if path.suffix == ".txt"), [])

    def test_a_list_that_is_refused_is_still_taken_out_of_the_folder(self):
        with self.assertRaises(backups.BackupError):
            fetch_tool.fetch_all(Shelf(["../../root"]), self.root, say=lambda line: None)
        self.assertFalse((self.root / "sites.txt").exists())

    def test_a_site_that_cannot_be_fetched_is_named_and_the_rest_still_come(self):
        shelf = Shelf(["a.example.test", "b.example.test"], missing=["a.example.test"])
        self.assertEqual(fetch_tool.fetch_all(shelf, self.root, say=lambda line: None), ["a.example.test"])
        self.assertEqual(shelf.fetched, ["_host", "b.example.test"])

    def test_a_list_holding_anything_but_site_addresses_is_not_followed(self):
        shelf = Shelf(["a.example.test", "../../root"])
        with self.assertRaises(backups.BackupError):
            fetch_tool.fetch_all(shelf, self.root, say=lambda line: None)
        self.assertEqual(shelf.fetched, ["_host"])

    def test_a_host_backup_with_no_list_says_to_fetch_by_name(self):
        with self.assertRaises(backups.BackupError) as refused:
            fetch_tool.listed_sites(self.root)
        self.assertIn("by name", str(refused.exception))

    def test_the_folder_must_be_a_full_path_and_not_a_link(self):
        with self.assertRaises(backups.BackupError):
            fetch_tool.target("relative/folder")
        os.symlink(str(self.root), str(self.root / "link"))
        with self.assertRaises(backups.BackupError):
            fetch_tool.target(str(self.root / "link"))

    def test_a_folder_above_that_others_can_write_in_is_named_and_nothing_is_made(self):
        # The 2 a.m. mistake: --to /home/SITE/restore.  Here "others can write" stands in for "a site owns it".
        loose = self.root / "site-home"
        loose.mkdir()
        os.chmod(loose, 0o777)
        with self.assertRaises(backups.BackupError) as refused:
            fetch_tool.target(str(loose / "restore" / "tonight"))
        self.assertIn(str(loose), str(refused.exception))
        self.assertIn("never into a site's home", str(refused.exception))
        self.assertEqual(list(loose.iterdir()), [])

    def test_a_link_anywhere_on_the_way_is_refused(self):
        (self.root / "real").mkdir()
        os.symlink(str(self.root / "real"), str(self.root / "link"))
        self.assertEqual(fetch_tool.weak_folder(str(self.root / "link" / "restore")), str(self.root / "link"))
        with self.assertRaises(backups.BackupError):
            fetch_tool.target(str(self.root / "link" / "restore"))
        self.assertEqual(list((self.root / "real").iterdir()), [])

    def test_a_sticky_folder_passes_only_while_the_next_name_is_ours_or_not_there(self):
        sticky = self.root / "shared"
        sticky.mkdir()
        os.chmod(sticky, 0o1777)
        self.assertIsNone(fetch_tool.weak_folder(str(sticky / "restore")))
        (sticky / "restore").mkdir()
        os.chmod(sticky / "restore", 0o700)
        self.assertIsNone(fetch_tool.weak_folder(str(sticky / "restore" / "deeper")))
        os.chmod(sticky, 0o777)
        self.assertEqual(fetch_tool.weak_folder(str(sticky / "restore" / "deeper")), str(sticky))

    def test_dots_in_the_path_do_not_step_around_the_check(self):
        loose = self.root / "site-home"
        loose.mkdir()
        os.chmod(loose, 0o777)
        with self.assertRaises(backups.BackupError):
            fetch_tool.target(str(self.root / "elsewhere" / ".." / "site-home" / "restore"))
        self.assertFalse((self.root / "elsewhere").exists())

    def test_a_site_name_with_a_line_end_on_it_is_not_a_site_name(self):
        (self.root / "sites.txt").write_bytes(b"a.example.test\n\nb.example.test\n")
        self.assertEqual(fetch_tool.listed_sites(self.root), ["a.example.test", "b.example.test"])
        with self.assertRaises(backups.BackupError):
            backups.check_name("a.example.test\n")
        with self.assertRaises(backups.BackupError):
            backups.kind_of("/mnt/backups\n")

    def test_a_name_that_appears_while_it_is_being_made_is_a_sentence(self):
        def beaten(path, mode=0o777):
            raise FileExistsError(path)
        with mock.patch.object(fetch_tool.os, "mkdir", beaten):
            with self.assertRaises(backups.BackupError) as refused:
                fetch_tool.target(str(self.root / "restore"))
        self.assertIn("did not make it", str(refused.exception))

    @unittest.skipUnless(os.geteuid() == 0, "needs root to own the folder")
    def test_a_new_folder_is_made_for_root_alone(self):
        made = fetch_tool.target(str(self.root / "restore"))
        self.assertEqual(made.stat().st_mode & 0o777, 0o700)

    @unittest.skipIf(os.geteuid() == 0, "root owns everything it makes")
    def test_a_folder_that_is_not_roots_is_refused(self):
        with self.assertRaises(backups.BackupError) as refused:
            fetch_tool.target(str(self.root / "restore"))
        self.assertIn("not root's alone", str(refused.exception))


if __name__ == "__main__":
    unittest.main()
