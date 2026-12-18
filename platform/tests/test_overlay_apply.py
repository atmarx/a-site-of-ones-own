"""An institution's overlay is laid on a host by one command, which checks everything first and never lays a secret (overlay-apply)."""

import importlib.machinery
import importlib.util
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
PLATFORM = REPOSITORY / "platform"
SKELETON = REPOSITORY / "templates" / "overlay"
_loader = importlib.machinery.SourceFileLoader("overlay_apply", str(PLATFORM / "bin" / "overlay-apply"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("overlay_apply", _loader))
_loader.exec_module(tool)

ME = {os.getuid()}
CONF = "TLS_MODE=edge\nFRONT_DOOR=192.0.2.10\nSUPPORT_EMAIL=web@example.edu\nINSTITUTION='Example University'\n"
BAR = b'{"label": "Research sites"}\n'


class Host:
    """An /etc of our own, and a record of what was run and written."""

    def __init__(self, folder):
        self.etc = Path(folder)
        self.ran, self.said, self.wrote = [], [], []
        self.fails = set()

    def run(self, arguments):
        self.ran.append([Path(argument).name if os.sep in argument else argument for argument in arguments])
        return 1 if arguments[0] in self.fails else 0

    def write(self, path, raw, mode=0o644):
        self.wrote.append(Path(path).name)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(raw)

    def work(self, found, refused=(), check=False, running="0.2.5", scratch="/nowhere"):
        return tool.work(dict(found), list(refused), check, etc=self.etc, running=running, run=self.run,
                         say=self.said.append, write=self.write, scratch=scratch)

    def text(self):
        return "\n".join(self.said)


class Case(unittest.TestCase):
    def setUp(self):
        self._folder = tempfile.TemporaryDirectory()
        self.addCleanup(self._folder.cleanup)
        self.folder = Path(self._folder.name)
        (self.folder / "etc").mkdir()
        self.host = Host(self.folder / "etc")
        self.overlay = self.folder / "overlay"
        self.overlay.mkdir(mode=0o755)

    def put(self, name, content, mode=0o644):
        path = self.overlay / name
        path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        os.chmod(str(path), mode)
        return path


class TheSettingsFileIsReadByRootAsShell(unittest.TestCase):
    def test_what_host_prepare_writes_is_what_this_knows(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        written = prepare.split('cat > "${SETTINGS_FILE}" <<SETTINGS')[1].split("\nSETTINGS\n")[0]
        self.assertEqual(tuple(re.findall(r"^([A-Z_0-9]+)=", written, re.M)), tool.KEYS + tool.HOSTS_OWN_KEYS)

    def test_and_this_reads_every_line_host_prepare_can_write(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        written = prepare.split('cat > "${SETTINGS_FILE}" <<SETTINGS')[1].split("\nSETTINGS\n")[0]
        honest = {"tls_mode": "edge", "front_door": "192.0.2.10", "never_ban": "10.0.0.0/8,192.0.2.7", "canary": "lab.chem.example.edu",
                  "support_email": "web@example.edu", "staging": "1", "directory_site": "sites.example.edu", "desk_site": "desk.example.edu",
                  "metrics_from": "192.0.2.20", "counting": "http://192.0.2.30:3000", "mail_relay": "relay.example.edu:587",
                  "mail_from": "sites@example.edu", "mail_domains": "example.edu partner.example.org", "messages_kept": "90",
                  "os_updates": "1", "reboot_window": "Sun *-*-* 05:30:00", "admin_networks": "10.20.0.0/16", "site_limit": "2048",
                  "upload_limit": "25", "owners_may_invite": "example.edu", "asks_for_others": "desk@example.edu",
                  "requests_at": "https://help.example.edu/request/site?form=3&x=1", "platform_at": "https://research.example.edu/web",
                  "site_timezone": "America/New_York", "desk_open_to": "any", "sign_in_domains": "example.edu,med.example.edu",
                  "service_name": "Research Group Sites",
                  "institution": "Example University", "answer_within": "two working days", "suggested_generator": "Zensical",
                  "other_generators": "Hugo, Jekyll", "owner_called": "Principal investigator", "map_sha": "ab" * 32}
        filled = re.sub(r"\$\{([a-z_]+)\}", lambda match: honest[match.group(1)], written)
        read = tool.settings_in(filled, hosts_own=True)
        self.assertEqual(len(read), len(tool.KEYS) + 1)
        self.assertEqual(tool.said(read["REQUESTS_AT"]), honest["requests_at"])

    def test_host_prepare_writes_every_value_inside_single_quotes(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        written = prepare.split('cat > "${SETTINGS_FILE}" <<SETTINGS')[1].split("\nSETTINGS\n")[0]
        lines = [line for line in written.splitlines() if line and not line.startswith("#")]
        self.assertEqual(len(lines), len(tool.KEYS) + 1)
        for line in lines:
            self.assertRegex(line, r"\A[A-Z0-9_]+='\$\{[a-z_]+\}'\Z")

    def test_and_refuses_to_write_one_that_holds_a_quote(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        before, written = prepare.split('cat > "${SETTINGS_FILE}" <<SETTINGS')
        loop = before[before.rindex("for kept in "):]
        for variable in re.findall(r"\$\{([a-z_]+)\}", written.split("\nSETTINGS\n")[0]):
            self.assertIn('"${%s}"' % variable, loop, variable)
        self.assertIn("""if [[ "${kept}" == *\\'* || "${kept}" == *$'\\n'* ]]; then""", loop)
        self.assertIn("exit 2", loop)

    def test_every_setting_has_a_shape(self):
        self.assertEqual(set(tool.SHAPES), set(tool.KEYS + tool.HOSTS_OWN_KEYS))

    def test_a_setting_says_only_what_it_can_say(self):
        for never in ("CANARY='lab.example.edu ; /usr/bin/sh -c \"id > /root/x\"'", "CANARY='lab.example.edu --report-only'",
                      "CANARY=Lab.example.edu", "DESK_SITE=desk", "DIRECTORY_SITE='a.example.edu b.example.edu'",
                      "NEVER_BAN=0.0.0.0/0", "NEVER_BAN=::/0", "NEVER_BAN='10.0.0.1 ; id'", "ADMIN_NETWORKS=everyone", "FRONT_DOOR=proxy.example.edu",
                      "SUPPORT_EMAIL='a@example.edu; id'", "SUPPORT_EMAIL=nobody", "STAGING=yes", "OS_UPDATES=on", "TLS_MODE=both",
                      "COUNTING=http://counter.example.edu", "MAIL_RELAY=relay.example.edu", "MESSAGES_KEPT_DAYS=7d", "UPLOAD_LIMIT_MB=lots",
                      "REBOOT_WINDOW='Sun; id'", "REQUESTS_AT=http://help.example.edu/", "REQUESTS_AT='https://help.example.edu/ ; id'",
                      "SITE_TIMEZONE='../../etc/passwd'", "INSTITUTION='Example <script>'", "SERVICE_NAME='$HOME'", "INSTITUTION='" + "x" * 81 + "'"):
            with self.assertRaises(tool.Refused, msg=never):
                tool.settings_in(never)

    def test_and_nothing_at_all_clears_any_of_them(self):
        self.assertEqual(len(tool.settings_in("".join("%s=\n" % name for name in tool.KEYS))), len(tool.KEYS))

    def test_plain_and_quoted_values_are_taken(self):
        read = tool.settings_in("# a comment\n\nTLS_MODE=edge\nREBOOT_WINDOW='Sun *-*-* 04:00'\nADMIN_NETWORKS=10.0.0.0/8,192.0.2.0/24\nCANARY=\n")
        self.assertEqual(read, {"TLS_MODE": "edge", "REBOOT_WINDOW": "'Sun *-*-* 04:00'", "ADMIN_NETWORKS": "10.0.0.0/8,192.0.2.0/24", "CANARY": ""})
        self.assertEqual(tool.said(read["REBOOT_WINDOW"]), "Sun *-*-* 04:00")

    def test_nothing_that_shell_would_run_or_expand(self):
        for never in ("TLS_MODE=$(id)", "TLS_MODE=`id`", "TLS_MODE=edge; id", "TLS_MODE=edge && id", "TLS_MODE=\"edge\"", "TLS_MODE='a'b'",
                      "TLS_MODE='a\\'", "TLS_MODE=a b", "TLS_MODE=$HOME", "TLS_MODE=a|b", "TLS_MODE=a>b", "TLS_MODE=~root", "TLS_MODE=a\tb",
                      "id", "export TLS_MODE=edge", " TLS_MODE=edge", "TLS_MODE =edge", "source /tmp/x", ". /tmp/x", "TLS_MODE='a\nb'",
                      "TLS_MODE=a*", "TLS_MODE=a?", "TLS_MODE={a,b}", "TLS_MODE=a#b", "TLS_MODE=!x", "TLS_MODE=a(b)", "TLS_MODE=a&"):
            with self.assertRaises(tool.Refused, msg=never):
                tool.settings_in(never)

    def test_only_settings_this_release_knows(self):
        for never in ("PATH=/tmp", "LD_PRELOAD=/tmp/x.so", "IFS=x", "BASH_ENV=/tmp/x", "PROMPT_COMMAND=id", "SETTINGS_FILE=/tmp/x", "tls_mode=edge"):
            with self.assertRaises(tool.Refused, msg=never):
                tool.settings_in(never)

    def test_what_the_host_works_out_is_never_taken_from_an_overlay(self):
        with self.assertRaises(tool.Refused):
            tool.settings_in("MAP_SHA256=abababababababababababababababababababababababababababababababab")
        self.assertEqual(tool.settings_in("MAP_SHA256=abababababababababababababababababababababababababababababababab", hosts_own=True), {"MAP_SHA256": "abababababababababababababababababababababababababababababababab"})

    def test_a_setting_named_twice_is_refused(self):
        with self.assertRaises(tool.Refused):
            tool.settings_in("TLS_MODE=edge\nTLS_MODE=host")

    def test_the_overlays_values_go_over_the_hosts_and_the_rest_stay(self):
        host = {"TLS_MODE": "host", "CANARY": "one.example.edu", "MAP_SHA256": "abababababababababababababababababababababababababababababababab", "INSTITUTION": "'Example University'"}
        text, changed = tool.merged(host, {"TLS_MODE": "edge", "INSTITUTION": "Example University".join("''"), "DESK_SITE": ""})
        self.assertEqual(changed, ["TLS_MODE"])
        self.assertIn("TLS_MODE=edge\n", text)
        self.assertIn("CANARY=one.example.edu\n", text)
        self.assertIn("MAP_SHA256=abababababababababababababababababababababababababababababababab\n", text)
        self.assertEqual(tool.settings_in(text, hosts_own=True)["DESK_SITE"], "")

    def test_a_setting_is_cleared_by_naming_it_with_nothing(self):
        text, changed = tool.merged({"CANARY": "one.example.edu"}, {"CANARY": ""})
        self.assertEqual(changed, ["CANARY"])
        self.assertIn("CANARY=\n", text)


class HostPrepareChecksEverySettingItKeeps(unittest.TestCase):
    """The fence itself.  The block of checks is run by bash, alone, with one setting at a time made hostile."""

    QUIET = {"canary": "", "directory_site": "", "desk_site": "", "support_email": "", "mail_from": "", "staging": "", "os_updates": "",
             "front_door": "", "never_ban": "", "admin_networks": "", "metrics_from": "", "reboot_window": "Sun *-*-* 05:30:00",
             "mail_domains": "", "map_sha": ""}

    @classmethod
    def setUpClass(cls):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        start = prepare.index("# Every setting this keeps is checked here")
        cls.block = prepare[start:prepare.index('if [[ ! "${upload_limit}"', start)]
        cls.before = prepare[:start]

    def status(self, **settings):
        import subprocess
        values = dict(self.QUIET, **settings)
        environment = dict(os.environ, **{"RWH_%s" % name: value for name, value in values.items()})
        script = "".join('%s="${RWH_%s}"\n' % (name, name) for name in values) + self.block
        return subprocess.run(["bash", "-c", script], env=environment, capture_output=True, text=True, stdin=subprocess.DEVNULL).returncode

    def test_it_runs_before_anything_is_installed_or_written(self):
        for first_deed in ("dnf install", "cat > /etc/", 'cat > "${SETTINGS_FILE}"', "install -m", "design-read"):
            self.assertNotIn(first_deed, self.before.split("done\n\nif [[ ${EUID} -ne 0 ]]")[1], first_deed)

    def test_honest_settings_pass(self):
        self.assertEqual(self.status(), 0)
        self.assertEqual(self.status(canary="lab.chem.example.edu", directory_site="sites.example.edu", desk_site="desk.example.edu",
                                     support_email="Web.Team+sites@Example.edu", mail_from="sites@example.edu", staging="1", os_updates="1",
                                     front_door="192.0.2.10", never_ban="10.0.0.0/8,192.0.2.7,2001:db8::/32", admin_networks="10.20.0.0/16",
                                     metrics_from="192.0.2.20", mail_domains="example.edu partner.example.org", map_sha="ab" * 32), 0)

    def test_a_command_after_a_site_name_stops_the_run(self):
        for name in ("canary", "directory_site", "desk_site"):
            for never in ('lab.example.edu ; /usr/bin/sh -c "id > /root/x"', "lab.example.edu --report-only", "$(id)", "`id`",
                          "Lab.example.edu", "lab", "lab.example.edu\nx", "-lab.example.edu", "lab.example.edu'"):
                self.assertEqual(self.status(**{name: never}), 2, (name, never))

    def test_never_the_whole_internet_and_nothing_that_is_not_a_network(self):
        for name in ("never_ban", "front_door", "admin_networks", "metrics_from"):
            for never in ("0.0.0.0/0", "::/0", "10.0.0.1 ; id", "10.0.0.1,evil", "proxy.example.edu", "10.0.0.0/8,0.0.0.0/0", "$(id)"):
                self.assertEqual(self.status(**{name: never}), 2, (name, never))

    def test_an_address_is_one_address(self):
        for name in ("support_email", "mail_from"):
            for never in ("a@example.edu; id", "nobody", "a@example.edu,b@example.edu", "a b@example.edu", "a@example.edu'"):
                self.assertEqual(self.status(**{name: never}), 2, (name, never))

    def test_the_marks_are_one_or_nothing(self):
        for name in ("staging", "os_updates"):
            for never in ("yes", "on", "1; id", "0", " 1"):
                self.assertEqual(self.status(**{name: never}), 2, (name, never))

    def test_the_rest(self):
        for name, never in (("reboot_window", "Sun'; id"), ("reboot_window", "$(id)"), ("reboot_window", "Sun\nExecStart=/bin/sh"),
                            ("mail_domains", "example.edu; id"), ("map_sha", "abc"), ("map_sha", "ab" * 32 + ";id")):
            self.assertEqual(self.status(**{name: never}), 2, (name, never))

    def test_the_nightly_units_line_takes_the_canary_only_after_that_check(self):
        prepare = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertLess(prepare.index("# Every setting this keeps is checked here"), prepare.index('canary_option=" --canary ${canary}"'))


class WhatIsReadFromTheOverlay(Case):
    def test_everything_it_knows_is_found(self):
        self.put("PIN", "0.2.5\n")
        self.put("etc/research-web-hosting-platform.conf", CONF)
        self.put("etc/research-web-hosting-bar.json", BAR)
        self.put("kept/labtool.zip", b"PK")
        self.put("brand/DESIGN.md", "# d")
        self.put("brand/refusal-page.html", "<html>")
        self.put("map/hierloom.js", "x")
        self.put("units.yaml", "units: []")
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(sorted(found), ["conf", "design", "json:research-web-hosting-bar.json", "map", "package:labtool.zip", "page", "pin", "units.yaml"])
        self.assertEqual(refused, [])

    def test_a_secret_is_refused_by_name_and_never_read(self):
        for name in tool.SECRETS:
            self.put("etc/" + name, "SECRET=hunter2")
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertEqual(len(refused), len(tool.SECRETS))
        for sentence in refused:
            self.assertIn("is a secret", sentence)
            self.assertNotIn("hunter2", sentence)

    def test_every_secret_the_playbook_names_is_one_this_refuses(self):
        page = (REPOSITORY / "playbook" / "your-own-copy.md").read_text(encoding="utf-8")
        table = page[page.index("## What goes in the secret store"):page.index("Three rules for the pipeline")]
        named = set(re.findall(r"`/etc/([a-z-]+(?:\.conf)?)`|inside `/etc/([a-z-]+)`", table))
        for pair in named:
            self.assertIn(next(name for name in pair if name), tool.SECRETS)
        self.assertGreaterEqual(len(named), 4)
        self.assertIn("rwh-backup.key", tool.SECRETS)

    def test_the_hosts_own_files_are_refused_with_what_to_give_instead(self):
        for name in tool.HOSTS_OWN:
            self.put("etc/" + name, "{}")
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertEqual(len(refused), len(tool.HOSTS_OWN))
        page = (REPOSITORY / "playbook" / "your-own-copy.md").read_text(encoding="utf-8")
        for name in re.findall(r"^- `(research-web-hosting-[a-z]+\.json)`", page[page.index("## What the host keeps for itself"):], re.M):
            self.assertIn(name, tool.HOSTS_OWN)

    def test_a_file_it_does_not_know_is_said_and_not_laid(self):
        self.put("etc/passwd", "x")
        self.put("etc/research-web-hosting-surprise.json", "{}")
        self.put("kept/../etc/cron.d-thing", "x")
        self.put("kept/Not A Slug.zip", "x")
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertEqual(len(refused), 4)

    def test_a_link_is_never_followed(self):
        target = self.folder / "elsewhere.json"
        target.write_bytes(BAR)
        (self.overlay / "etc").mkdir()
        os.symlink(str(target), str(self.overlay / "etc" / "research-web-hosting-bar.json"))
        os.symlink("/etc/hostname", str(self.overlay / "PIN"))
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertEqual(len(refused), 2)

    def test_a_file_with_a_second_name_is_not_read(self):
        path = self.put("PIN", "0.2.5\n")
        os.link(str(path), str(self.folder / "another-name"))
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertIn("second name", refused[0])

    def test_a_folder_that_is_a_link_is_refused(self):
        real = self.folder / "real-etc"
        real.mkdir()
        (real / "research-web-hosting-bar.json").write_bytes(BAR)
        os.symlink(str(real), str(self.overlay / "etc"))
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertIn("not a folder", refused[0])

    def test_a_file_someone_else_could_change_is_not_read(self):
        self.put("etc/research-web-hosting-bar.json", BAR, mode=0o666)
        self.put("PIN", "0.2.5\n", mode=0o664)
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertEqual(len(refused), 2)

    def test_nor_one_owned_by_somebody_who_is_neither_root_nor_the_person_who_ran_sudo(self):
        self.put("PIN", "0.2.5\n")
        with self.assertRaises(tool.Refused):
            tool.read_overlay(self.overlay, {0})

    def test_nor_anything_in_a_folder_someone_else_could_change(self):
        self.put("etc/research-web-hosting-bar.json", BAR)
        os.chmod(str(self.overlay / "etc"), 0o777)
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertIn("can be changed by someone other than root or you", refused[0])

    def test_the_person_who_ran_sudo_is_trusted_and_nobody_else(self):
        self.assertEqual(tool.trusted_owners({"SUDO_UID": "1000"}), {0, 1000})
        self.assertEqual(tool.trusted_owners({}), {0})
        self.assertEqual(tool.trusted_owners({"SUDO_UID": "1000; id"}), {0})

    def test_a_file_too_large_to_be_what_it_says_is_not_read(self):
        self.put("PIN", "0" * 100)
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertIn("larger", refused[0])

    def test_two_lists_of_units_and_neither_is_read(self):
        self.put("units.yaml", "a")
        self.put("units.json", "{}")
        found, refused = tool.read_overlay(self.overlay, ME)
        self.assertEqual(found, {})
        self.assertEqual(len(refused), 1)

    def test_no_folder_at_all_cannot_be_run(self):
        with self.assertRaises(tool.Refused):
            tool.read_overlay(self.folder / "nothing-here", ME)


class ThePin(unittest.TestCase):
    def test_the_same_release_says_nothing(self):
        self.assertEqual(tool.pin_line(b"0.2.5\n", "0.2.5"), (None, False))

    def test_the_tooling_after_that_release_is_said_and_is_not_a_difference(self):
        sentence, counts = tool.pin_line(b"0.2.5\n", "0.2.5+")
        self.assertIn("not a release", sentence)
        self.assertFalse(counts)

    def test_another_release_is_a_difference(self):
        for running in ("0.2.4", "0.2.6", "0.2.4+", ""):
            self.assertTrue(tool.pin_line(b"0.2.5\n", running)[1], running)

    def test_a_pin_that_is_not_a_release_is_said(self):
        for never in (b"main\n", b"0.2\n", b"0.2.5 0.2.6\n", b"v0.2.5\n", b"\xff"):
            self.assertTrue(tool.pin_line(never, "0.2.5")[1], never)


class Checking(Case):
    def test_it_changes_nothing_and_runs_nothing_that_changes(self):
        (self.host.etc / tool.SETTINGS).write_text("TLS_MODE=host\n", encoding="utf-8")
        status = self.host.work({"conf": CONF.encode(), "json:research-web-hosting-bar.json": BAR, "package:labtool.zip": b"PK",
                                 "design": b"# d", "units.yaml": b"u"}, check=True)
        self.assertEqual(status, 1)
        self.assertEqual(self.host.wrote, [])
        self.assertEqual(self.host.ran, [["design-read", "DESIGN.md", "--check"], ["site-tree", "--load", "units.yaml", "--dry-run"]])
        self.assertIn("DIFFERS: settings: TLS_MODE, FRONT_DOOR, SUPPORT_EMAIL, INSTITUTION", self.host.text())
        self.assertIn("DIFFERS: etc/research-web-hosting-bar.json", self.host.text())
        self.assertIn("Nothing was changed", self.host.text())

    def test_a_host_as_the_overlay_says_is_told_so(self):
        (self.host.etc / tool.SETTINGS).write_text(CONF + "MAP_SHA256=abababababababababababababababababababababababababababababababab\n", encoding="utf-8")
        (self.host.etc / "research-web-hosting-bar.json").write_bytes(BAR)
        status = self.host.work({"pin": b"0.2.5\n", "conf": CONF.encode(), "json:research-web-hosting-bar.json": BAR}, check=True)
        self.assertEqual(status, 0)
        self.assertNotIn("DIFFERS", self.host.text())

    def test_settings_the_host_has_and_the_overlay_does_not_name_are_listed(self):
        (self.host.etc / tool.SETTINGS).write_text(CONF + "CANARY=one.example.edu\nDESK_SITE=\n", encoding="utf-8")
        self.host.work({"conf": CONF.encode()}, check=True)
        self.assertIn("not named in the overlay's settings file, so left as they are: CANARY.", self.host.text())

    def test_the_package_is_compared_by_what_it_holds_and_its_print_is_said(self):
        (self.host.etc / tool.KEPT_FOLDER).mkdir()
        (self.host.etc / tool.KEPT_FOLDER / "labtool.zip").write_bytes(b"PK-old")
        self.host.work({"package:labtool.zip": b"PK-new"}, check=True)
        self.assertIn(tool.print_of(b"PK-new"), self.host.text())
        self.assertIn(tool.print_of(b"PK-old"), self.host.text())

    def test_the_design_is_compared_with_the_file_the_host_read(self):
        design = b"# Example\n"
        (self.host.etc / tool.DESIGN_FILE).write_text(json.dumps({"source": {"sha256": tool.print_of(design)}}), encoding="utf-8")
        self.host.work({"design": design}, check=True, scratch=None)
        self.assertNotIn("DIFFERS", self.host.text())
        self.host.work({"design": design + b"more"}, check=True, scratch=None)
        self.assertIn("DIFFERS: brand/DESIGN.md", self.host.text())

    def test_a_kept_lists_line_the_host_would_not_read_is_said_by_name(self):
        # Found on a host: a reason of 267 characters was laid without a word, and its package then belonged to nothing.
        loader = importlib.machinery.SourceFileLoader("kept_packages_for_overlay", str(PLATFORM / "bin" / "kept_packages.py"))
        kept_packages = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
        loader.exec_module(kept_packages)
        listed = {"plugins": {"labtool": "Ours, kept from a file.", "slow-thing": "x" * 201, "Not A Slug": "why", "bare": "", "angled": "a <b> c"}}
        raw = json.dumps(listed).encode()
        named = dict(tool.kept_left_out(raw))
        self.assertEqual(sorted(named), ["Not A Slug", "angled", "bare", "slow-thing"])
        self.assertIn("201 characters, and 200 are read", named["slow-thing"])
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "kept.json").write_bytes(raw)
            read = kept_packages.kept(Path(folder) / "kept.json")
        self.assertEqual(sorted(read), ["labtool"], "the two read a list the same way")
        self.assertEqual(tool.kept_left_out(b"not json"), [])

    def test_the_map_is_compared_with_the_print_the_host_kept(self):
        (self.host.etc / tool.SETTINGS).write_text("MAP_SHA256=%s\n" % tool.print_of(b"map"), encoding="utf-8")
        self.host.work({"map": b"map"}, check=True)
        self.assertNotIn("DIFFERS", self.host.text())
        self.host.work({"map": b"another"}, check=True)
        self.assertIn("DIFFERS: map/hierloom.js", self.host.text())

    def test_a_reader_that_refuses_the_file_fails_the_check(self):
        self.host.fails.add("design-read")
        self.assertEqual(self.host.work({"design": b"# d"}, check=True), 1)


class Laying(Case):
    def test_settings_first_then_prepare_then_units_then_the_packages(self):
        found = {"conf": CONF.encode(), "json:research-web-hosting-bar.json": BAR, "package:labtool.zip": b"PK", "design": b"# d",
                 "page": b"<html>", "map": b"m", "units.yaml": b"u"}
        self.assertEqual(self.host.work(found), 0)
        self.assertEqual(self.host.wrote, [tool.SETTINGS, "research-web-hosting-bar.json", "labtool.zip"])
        self.assertEqual(self.host.ran, [["host-prepare", "--design", "DESIGN.md", "--refusal-page", "refusal-page.html", "--map", "hierloom.js"],
                                         ["site-tree", "--load", "units.yaml"], ["kept-plugins"]])
        self.assertEqual((self.host.etc / tool.KEPT_FOLDER / "labtool.zip").read_bytes(), b"PK")

    def test_the_last_line_says_what_was_laid_and_what_host_prepare_took_in(self):
        self.host.work({"json:research-web-hosting-bar.json": BAR, "design": b"# d"})
        self.assertEqual(self.host.said[-1], "1 file(s) laid; host-prepare took in brand/DESIGN.md.")

    def test_host_prepare_is_given_no_setting_on_its_command_line(self):
        """Settings reach it through the file: anything on a command line can be read by every account on the host."""
        self.host.work({"conf": CONF.encode()})
        self.assertEqual(self.host.ran, [["host-prepare"]])

    def test_what_is_laid_is_what_host_prepare_can_read_back(self):
        (self.host.etc / tool.SETTINGS).write_text("TLS_MODE=host\nCANARY=one.example.edu\nMAP_SHA256=abababababababababababababababababababababababababababababababab\n", encoding="utf-8")
        self.host.work({"conf": CONF.encode()})
        laid = tool.settings_in((self.host.etc / tool.SETTINGS).read_text(encoding="utf-8"), hosts_own=True)
        self.assertEqual((laid["TLS_MODE"], laid["CANARY"], laid["MAP_SHA256"]), ("edge", "one.example.edu", "abababababababababababababababababababababababababababababababab"))

    def test_a_second_run_lays_nothing_and_does_not_prepare_again(self):
        found = {"conf": CONF.encode(), "json:research-web-hosting-bar.json": BAR}
        self.host.work(found)
        again = Host(self.host.etc)
        self.assertEqual(again.work(found), 0)
        self.assertEqual(again.wrote, [])
        self.assertEqual(again.ran, [])
        self.assertIn("host-prepare was not run", again.text())

    def test_a_bad_settings_file_lays_nothing_of_itself_and_is_a_failure(self):
        (self.host.etc / tool.SETTINGS).write_text("TLS_MODE=host\n", encoding="utf-8")
        status = self.host.work({"conf": b"TLS_MODE=$(id)\n", "json:research-web-hosting-bar.json": BAR})
        self.assertEqual(status, 1)
        self.assertEqual(self.host.wrote, ["research-web-hosting-bar.json"])
        self.assertEqual((self.host.etc / tool.SETTINGS).read_text(encoding="utf-8"), "TLS_MODE=host\n")
        self.assertNotIn(["host-prepare"], self.host.ran)

    def test_json_that_is_not_json_is_not_laid(self):
        for bad in (b"{", b"[]", b'"a"', b"\xff\xfe"):
            host = Host(self.host.etc)
            self.assertEqual(host.work({"json:research-web-hosting-bar.json": bad}), 1, bad)
            self.assertEqual(host.wrote, [])

    def test_an_overlay_nobody_has_filled_in_lays_nothing_at_all(self):
        status = self.host.work({"conf": b"TLS_MODE=REPLACE_WITH_host_OR_edge\n", "json:research-web-hosting-bar.json": BAR, "package:labtool.zip": b"PK"})
        self.assertEqual(status, 1)
        self.assertEqual(self.host.wrote, [])
        self.assertEqual(self.host.ran, [])
        self.assertIn("Nothing was laid", self.host.text())

    def test_what_was_refused_while_reading_is_said_and_fails_the_run(self):
        status = self.host.work({"json:research-web-hosting-bar.json": BAR}, refused=["etc/rwh-backup.key is a secret"])
        self.assertEqual(status, 1)
        self.assertIn("NOT USED: etc/rwh-backup.key is a secret.", self.host.text())
        self.assertEqual(self.host.wrote, ["research-web-hosting-bar.json"])

    def test_host_prepare_failing_stops_there(self):
        self.host.fails.add("host-prepare")
        self.assertEqual(self.host.work({"conf": CONF.encode(), "units.yaml": b"u"}), 1)
        self.assertEqual(self.host.ran, [["host-prepare"]])

    def test_a_changed_package_says_the_sites_that_have_it_are_not_touched(self):
        self.host.work({"package:labtool.zip": b"PK"})
        self.assertIn("kept-plugins --put SLUG --on SITE", self.host.text())

    def test_a_host_whose_own_settings_file_cannot_be_read_is_left_alone(self):
        (self.host.etc / tool.SETTINGS).write_text("TLS_MODE=$(id)\n", encoding="utf-8")
        self.assertEqual(self.host.work({"conf": CONF.encode()}), 1)
        self.assertEqual(self.host.wrote, [])


class TheSkeleton(unittest.TestCase):
    def test_its_settings_file_reads_and_has_placeholders_so_it_is_never_laid_as_it_comes(self):
        raw = (SKELETON / "etc" / tool.SETTINGS).read_bytes()
        self.assertIn(tool.PLACEHOLDER, raw)
        with self.assertRaises(tool.Refused) as refusal:
            tool.settings_in(raw.decode("utf-8"))
        self.assertIn("still has REPLACE_WITH_ where your own value goes", str(refusal.exception))
        filled = re.sub(r"(?m)^([A-Z_]+)='?REPLACE_WITH_[A-Za-z_]+'?$",
                        lambda line: {"TLS_MODE": "TLS_MODE=host", "SUPPORT_EMAIL": "SUPPORT_EMAIL=web@example.edu"}.get(
                            line.group(1), "%s='Example'" % line.group(1)), raw.decode("utf-8"))
        self.assertEqual(sorted(tool.settings_in(filled)), ["INSTITUTION", "SERVICE_NAME", "SUPPORT_EMAIL", "TLS_MODE"])

    def test_every_setting_is_named_in_it_so_nobody_has_to_guess_a_name(self):
        text = (SKELETON / "etc" / tool.SETTINGS).read_text(encoding="utf-8")
        for name in tool.KEYS:
            self.assertRegex(text, r"(?m)^#?%s=" % name)

    def test_its_json_files_are_the_platforms_examples_word_for_word(self):
        names = sorted(path.name for path in (SKELETON / "etc").glob("*.json"))
        self.assertEqual(names, ["research-web-hosting-%s.json" % name for name in sorted(set(tool.YOURS) - {"cast"})])
        for name in names:
            self.assertEqual((SKELETON / "etc" / name).read_bytes(), (PLATFORM / ("%s.example.json" % name[21:-5])).read_bytes(), name)
        self.assertEqual((SKELETON / "units.yaml").read_bytes(), (PLATFORM / "units.example.yaml").read_bytes())

    def test_its_pin_is_the_release_it_ships_in(self):
        version = (PLATFORM / "VERSION").read_text(encoding="utf-8").strip().rstrip("+")
        self.assertEqual((SKELETON / "PIN").read_text(encoding="utf-8"), version + "\n")

    def test_it_names_no_institution_and_holds_no_picture(self):
        for path in SKELETON.rglob("*"):
            if path.is_file():
                self.assertIn(path.suffix, ("", ".md", ".json", ".conf", ".yaml"), path)

    def test_the_readme_names_every_place_the_tool_reads(self):
        readme = (SKELETON / "README.md").read_text(encoding="utf-8")
        for place in ("`PIN`", "etc/research-web-hosting-platform.conf", "kept/SLUG.zip", "brand/DESIGN.md", "brand/refusal-page.html",
                      "map/hierloom.js", "`units.yaml`", "overlay-apply"):
            self.assertIn(place, readme)
        for name in sorted(set(tool.YOURS) - {"cast"}):
            self.assertIn("etc/research-web-hosting-%s.json" % name, readme)

    def test_the_playbook_sends_people_to_it(self):
        page = (REPOSITORY / "playbook" / "your-own-copy.md").read_text(encoding="utf-8")
        self.assertIn("templates/overlay", page)
        self.assertIn("overlay-apply", page)


if __name__ == "__main__":
    unittest.main()
