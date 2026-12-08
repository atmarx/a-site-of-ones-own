"""The key, the names, and how restic is called (platform/bin/site_backups.py)."""

import fnmatch
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLATFORM / "bin"))
import site_backups as backups  # noqa: E402

KEY = bytes(range(32))
KEY_TEXT = "AAAQEAYEAUDAOCAJBIFQYDIOB4IBCEQTCQKRMFYYDENBWHA5DYPQ"
SFTP_CONF = {"BACKUP_RESTIC": "sftp:keeper@backups.example.test:/data/restic", "BACKUP_SFTP_KEY": "/root/.ssh/id_backup_ed25519"}


class Done:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


class Recorder:
    """Stands in for subprocess.run: remembers every call and answers from a script."""

    def __init__(self, answers=None):
        self.calls, self.answers = [], dict(answers or {})

    def __call__(self, command, **keywords):
        self.calls.append((command, keywords))
        # The verb is the word after the repository and any -o option.
        verb = next((word for word in command[3:] if word not in ("-o", "--no-lock") and not word.startswith("sftp.")), "")
        answer = self.answers.get(verb, Done())
        return answer.pop(0) if isinstance(answer, list) else answer


class TheKey(unittest.TestCase):
    def test_what_a_person_copies_reads_back_as_the_same_key(self):
        self.assertEqual(backups.key_text(KEY), KEY_TEXT)
        self.assertEqual(backups.parse_key(KEY_TEXT), KEY)

    def test_spaces_dashes_line_ends_and_small_letters_do_not_matter(self):
        typed = backups.grouped(KEY_TEXT[:28]).lower() + "\n" + backups.grouped(KEY_TEXT[28:]).replace(" ", "-") + "\n"
        self.assertEqual(backups.parse_key(typed), KEY)

    def test_a_character_that_is_not_in_a_key_is_named_and_never_repaired(self):
        with self.assertRaises(ValueError) as refused:
            backups.parse_key(KEY_TEXT[:-1] + "0")
        self.assertIn("0", str(refused.exception))

    def test_a_short_or_long_key_is_refused(self):
        for wrong in (KEY_TEXT[:-1], KEY_TEXT + "A", ""):
            with self.assertRaises(ValueError):
                backups.parse_key(wrong)

    def test_the_check_is_the_same_every_time_and_differs_for_another_key(self):
        self.assertEqual(backups.fingerprint(KEY), "7CDD-9E81-5B5F")
        self.assertNotEqual(backups.fingerprint(KEY), backups.fingerprint(bytes(32)))

    def test_a_repositorys_password_never_changes_for_the_same_key_and_site(self):
        # If either value below ever changes, every backup already made can
        # no longer be opened.  Do not update them to make a test pass.
        self.assertEqual(backups.derive(KEY, "alpha.chem.example.test"),
                         "10139ce5be0ffeeacb2eecfec8859bc580c82da7926a0af61ae19da2d93861c9")
        self.assertEqual(backups.derive(KEY, "_host"),
                         "4ec9c783c0c6dd944bad5a684794122e614fc63bc14bae2e0654e1418aa43568")

    def test_each_site_has_its_own_password_and_none_is_the_key(self):
        one, two = backups.derive(KEY, "a.example.test"), backups.derive(KEY, "b.example.test")
        self.assertNotEqual(one, two)
        self.assertNotIn(KEY_TEXT.lower(), one + two)
        self.assertNotEqual(backups.derive(bytes(32), "a.example.test"), one)

    def test_the_key_file_is_not_one_the_backup_sweeps_up(self):
        # Every /etc/research-web-hosting* file rides in the backup.  The key
        # inside the backups it opens would be no key on the day it was needed.
        self.assertEqual(backups.KEY_FILE.parent, Path("/etc"))
        self.assertFalse(fnmatch.fnmatch(backups.KEY_FILE.name, "research-web-hosting*"))

    def test_it_is_written_once_readable_by_root_only_and_never_over_another(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "key"
            backups.write_key(KEY, path)
            self.assertEqual(path.stat().st_mode & 0o777, 0o400)
            self.assertEqual(backups.load_key(path), KEY)
            with self.assertRaises(FileExistsError):
                backups.write_key(bytes(32), path)
            self.assertEqual(backups.load_key(path), KEY)

    def test_no_key_says_what_to_do_on_a_new_host_and_on_a_rebuilt_one(self):
        with self.assertRaises(backups.BackupError) as refused:
            backups.load_key("/nonexistent/key")
        self.assertIn("backup-key mint", str(refused.exception))
        self.assertIn("backup-key install", str(refused.exception))

    def test_a_copy_is_recorded_for_one_key_and_does_not_vouch_for_another(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "copied.json"
            self.assertIsNone(backups.copied_record(KEY, path))
            backups.record_copied(KEY, "pat", "2026-12-06T12:00:00Z", "sheet", path)
            self.assertEqual(backups.copied_record(KEY, path)["by"], "pat")
            self.assertIsNone(backups.copied_record(bytes(32), path))
            self.assertNotIn(KEY_TEXT, path.read_text())
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)


class Names(unittest.TestCase):
    def test_a_site_gets_a_folder_of_its_own_under_the_place(self):
        self.assertEqual(backups.repository("sftp:keeper@host.example.test:/data/restic", "a.example.test"),
                         "sftp:keeper@host.example.test:/data/restic/a.example.test")
        self.assertEqual(backups.repository("azure:site-backups:/", "a.example.test"), "azure:site-backups:/a.example.test")
        self.assertEqual(backups.repository("/mnt/backups/restic/", "_host"), "/mnt/backups/restic/_host")

    def test_a_name_cannot_climb_out_or_carry_an_option(self):
        for bad in ("../other", "a/b", "", "-o", "a b", "A.Example.Test", "_other", "a.example.test;rm"):
            with self.assertRaises(backups.BackupError, msg=bad):
                backups.repository("/mnt/backups", bad)
            with self.assertRaises(backups.BackupError, msg=bad):
                backups.derive(KEY, bad)

    def test_a_place_it_does_not_know_is_refused_in_words(self):
        for bad in ("", "s3:bucket/path", "rest:https://user:pass@host/", "sftp:host:/path", "relative/path", "azure:UPPER:/"):
            with self.assertRaises(backups.BackupError, msg=bad):
                backups.kind_of(bad)

    def test_the_settings_file_is_read_as_the_shell_would(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "conf"
            path.write_text("# a comment\nBACKUP_RESTIC='sftp:k@h:/p'\nBACKUP_RETENTION_DAYS=30\nBACKUP_SFTP=\nnot a setting\n")
            self.assertEqual(backups.read_conf(path), {"BACKUP_RESTIC": "sftp:k@h:/p", "BACKUP_RETENTION_DAYS": "30", "BACKUP_SFTP": ""})
        self.assertEqual(backups.read_conf("/nonexistent/conf"), {})


class CallingRestic(unittest.TestCase):
    def restic(self, conf=SFTP_CONF, answers=None, environ=None):
        run = Recorder(answers)
        return backups.Restic(conf, KEY, run=run, environ=environ or {"PATH": "/usr/bin"}, cache="/var/cache/x"), run

    def test_the_password_is_in_the_environment_and_never_on_the_command_line(self):
        restic, run = self.restic()
        restic.check("a.example.test")
        command, keywords = run.calls[0]
        password = backups.derive(KEY, "a.example.test")
        self.assertEqual(keywords["env"]["RESTIC_PASSWORD"], password)
        self.assertNotIn(password, " ".join(command))
        self.assertNotIn(KEY_TEXT, " ".join(command) + json.dumps(keywords["env"]))

    def test_each_call_names_that_sites_repository_and_uses_its_password(self):
        restic, run = self.restic()
        restic.check("a.example.test")
        restic.check("b.example.test")
        self.assertEqual(run.calls[0][0][:3], ["restic", "-r", "sftp:keeper@backups.example.test:/data/restic/a.example.test"])
        self.assertNotEqual(run.calls[0][1]["env"]["RESTIC_PASSWORD"], run.calls[1][1]["env"]["RESTIC_PASSWORD"])

    def test_over_sftp_only_the_named_key_is_offered_and_nothing_is_asked(self):
        restic, run = self.restic()
        restic.check("a.example.test")
        options = run.calls[0][0][3:5]
        self.assertEqual(options[0], "-o")
        for wanted in ("-i /root/.ssh/id_backup_ed25519", "IdentitiesOnly=yes", "BatchMode=yes", "StrictHostKeyChecking=yes"):
            self.assertIn(wanted, options[1])

    def test_a_caller_that_only_reads_asks_restic_not_to_lock(self):
        run = Recorder()
        restic = backups.Restic(SFTP_CONF, KEY, run=run, environ={"PATH": "/usr/bin"}, cache="/var/cache/x", reading=True)
        restic.must("a.example.test", "dump", "abc123", "/staging/sites.txt")
        restic.check("a.example.test")
        for command, _ in run.calls:
            self.assertIn("--no-lock", command)
            # A global option: before the command's own name.
            self.assertLess(command.index("--no-lock"), min(command.index(word) for word in ("dump", "check") if word in command))

    def test_a_caller_that_only_reads_cannot_be_made_to_write(self):
        run = Recorder()
        restic = backups.Restic(SFTP_CONF, KEY, run=run, environ={"PATH": "/usr/bin"}, cache="/var/cache/x", reading=True)
        for words in (("backup", "/staging"), ("init",), ("forget", "--prune"), ("prune",), ("unlock",), ("key", "add")):
            with self.assertRaises(backups.BackupError) as refused:
                restic.call("a.example.test", *words)
            self.assertIn("only reads", str(refused.exception))
        self.assertEqual(run.calls, [])

    def test_the_nightly_caller_still_locks(self):
        restic, run = self.restic()
        restic.check("a.example.test")
        self.assertNotIn("--no-lock", run.calls[0][0])

    def test_on_azure_the_account_is_named_and_no_secret_is_passed(self):
        conf = {"BACKUP_RESTIC": "azure:site-backups:/", "BACKUP_STORAGE_ACCOUNT": "examplebackups"}
        restic, run = self.restic(conf, environ={"PATH": "/usr/bin", "AZURE_ACCOUNT_KEY": "left-in-a-shell", "RESTIC_PASSWORD_FILE": "/x"})
        restic.check("a.example.test")
        command, keywords = run.calls[0]
        self.assertEqual(command, ["restic", "-r", "azure:site-backups:/a.example.test", "check"])
        self.assertEqual(keywords["env"]["AZURE_ACCOUNT_NAME"], "examplebackups")
        self.assertNotIn("AZURE_ACCOUNT_KEY", keywords["env"])
        self.assertNotIn("RESTIC_PASSWORD_FILE", keywords["env"])

    def test_azure_without_an_account_name_is_refused(self):
        restic, _ = self.restic({"BACKUP_RESTIC": "azure:site-backups:/"})
        with self.assertRaises(backups.BackupError):
            restic.check("a.example.test")

    def test_a_repository_is_made_only_when_restic_says_there_is_none(self):
        restic, run = self.restic(answers={"cat": Done(backups.NO_REPOSITORY, stderr="Fatal: repository does not exist")})
        self.assertTrue(restic.ensure("a.example.test"))
        self.assertEqual([call[0][5] for call in run.calls], ["cat", "init"])
        restic, run = self.restic()
        self.assertFalse(restic.ensure("a.example.test"))
        self.assertEqual(len(run.calls), 1)

    def test_a_repository_this_key_does_not_open_is_never_made_again(self):
        restic, run = self.restic(answers={"cat": Done(backups.WRONG_PASSWORD, stderr="Fatal: wrong password")})
        with self.assertRaises(backups.BackupError) as refused:
            restic.ensure("a.example.test")
        self.assertIn("not the key", str(refused.exception))
        self.assertEqual(len(run.calls), 1, "it did not go on to init")

    def test_any_other_trouble_reaching_it_is_not_taken_for_an_empty_place(self):
        restic, run = self.restic(answers={"cat": Done(1, stderr="ssh: connect to host: Connection refused")})
        with self.assertRaises(backups.BackupError) as refused:
            restic.ensure("a.example.test")
        self.assertIn("Connection refused", str(refused.exception))
        self.assertEqual(len(run.calls), 1)

    def test_a_backup_reports_what_restic_says_it_stored(self):
        lines = '{"message_type":"status","percent_done":1}\n{"message_type":"summary","data_added_packed":123,"snapshot_id":"abcdef0123"}\n'
        restic, run = self.restic(answers={"backup": Done(stdout=lines)})
        summary = restic.backup("a.example.test", "/home/.virtualmin-data/backup-staging/restic/a.example.test")
        self.assertEqual(summary["data_added_packed"], 123)
        command = run.calls[0][0]
        self.assertIn("--host", command)
        self.assertEqual(command[command.index("--host") + 1], backups.SNAPSHOT_HOST)
        self.assertEqual(command[-1], "/home/.virtualmin-data/backup-staging/restic/a.example.test")

    def test_a_backup_restic_could_not_finish_is_a_failure(self):
        restic, _ = self.restic(answers={"backup": Done(3, stderr="Warning: at least one source file could not be read")})
        with self.assertRaises(backups.BackupError) as refused:
            restic.backup("a.example.test", "/x")
        self.assertIn("exit 3", str(refused.exception))

    def test_the_newest_backup_is_the_one_fetched(self):
        listing = json.dumps([{"id": "old", "time": "2026-12-05T03:20:00Z", "paths": ["/s/a"]},
                              {"id": "new", "time": "2026-12-06T03:20:00Z", "paths": ["/s/a"]}])
        restic, run = self.restic(answers={"snapshots": Done(stdout=listing)})
        snapshot = restic.latest("a.example.test")
        self.assertEqual(snapshot["id"], "new")
        restic.restore("a.example.test", snapshot, "/home/.virtualmin-data/restore")
        command = run.calls[1][0]
        self.assertEqual(command[5:], ["restore", "new:/s/a", "--target", "/home/.virtualmin-data/restore", "--verify"])

    def test_a_site_with_no_repository_or_no_backup_is_said_plainly(self):
        restic, _ = self.restic(answers={"snapshots": Done(backups.NO_REPOSITORY)})
        with self.assertRaises(backups.BackupError) as refused:
            restic.latest("a.example.test")
        self.assertIn("no repository", str(refused.exception))
        restic, _ = self.restic(answers={"snapshots": Done(stdout="[]")})
        with self.assertRaises(backups.BackupError) as refused:
            restic.latest("a.example.test")
        self.assertIn("holds no backup", str(refused.exception))

    def test_old_backups_are_dropped_by_age_and_only_this_platforms(self):
        restic, run = self.restic()
        restic.forget("a.example.test", 30)
        self.assertEqual(run.calls[0][0][5:], ["forget", "--host", backups.SNAPSHOT_HOST, "--keep-within", "30d", "--prune"])

    def test_how_much_is_kept_is_what_the_repository_takes_and_how_many_nights(self):
        # The answer restic 0.19.1 gave for a real site's repository.
        answer = ('{"total_size":107127637,"total_uncompressed_size":380771958,"compression_ratio":3.55,'
                  '"compression_progress":100,"compression_space_saving":71.8,"total_blob_count":599,"snapshots_count":7}\n')
        restic, run = self.restic(answers={"stats": Done(stdout=answer)})
        self.assertEqual(restic.kept("a.example.test"), (107127637, 7))
        self.assertEqual(run.calls[0][0][5:], ["stats", "--mode", "raw-data", "--json"])

    def test_an_answer_about_size_that_cannot_be_read_is_said_and_not_guessed(self):
        for answer in (Done(stdout="not json"), Done(stdout='{"total_size":"big"}'), Done(stdout="[]"),
                       Done(1, stderr="Fatal: unable to open repository")):
            restic, _ = self.restic(answers={"stats": answer})
            with self.assertRaises(backups.BackupError):
                restic.kept("a.example.test")

    def test_restic_missing_from_the_host_is_said_with_the_way_to_get_it(self):
        def absent(command, **keywords):
            raise FileNotFoundError("restic")
        restic = backups.Restic(SFTP_CONF, KEY, run=absent, environ={})
        with self.assertRaises(backups.BackupError) as refused:
            restic.check("a.example.test")
        self.assertIn("dnf install restic", str(refused.exception))


class TheModuleItself(unittest.TestCase):
    def test_it_loads_with_nothing_but_the_standard_library(self):
        done = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import site_backups" % str(PLATFORM / "bin")],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
