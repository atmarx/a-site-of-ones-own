"""Whether a host is ready for somebody else's site (platform/bin/launch-check)."""

import json
import importlib.machinery
import importlib.util
import stat
import subprocess
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("launch_check", str(PLATFORM / "bin" / "launch-check"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("launch_check", _loader))
_loader.exec_module(tool)
SOURCE = (PLATFORM / "bin" / "launch-check").read_text(encoding="utf-8")


def ready_host(**changes):
    facts = {
        "settings": {"TLS_MODE": "host", "CANARY": "guide.example.test", "SUPPORT_EMAIL": "web@example.test",
                     "STAGING": "", "ADMIN_NETWORKS": "192.0.2.0/24", "OS_UPDATES": "1",
                     "REBOOT_WINDOW": "Sun *-*-* 05:30:00", "DIRECTORY_SITE": "sites.example.test", "METRICS_FROM": "",
                     "MAIL_RELAY": "smtp.example.test:25", "MAIL_FROM": "web@example.test", "MAIL_DOMAINS": "example.test", "MESSAGES_KEPT_DAYS": "365",
                     "SITE_LIMIT_MB": "2048", "DESK_SITE": "desk.example.test", "OWNERS_MAY_INVITE": "example.test"},
        "settings_missing": False, "failed_units": [], "hook": "ok", "report_age": 3600, "report_asks": False,
        "backup_configured": True, "backup_worked": True, "terms": "ok", "feed": True, "identity": True, "mail": True,
        "forms_unkept": [], "outbound_fenced": True,
        "sites": ["guide.example.test", "sites.example.test"],
        "limits_differ": [], "desk_administrators": 0,
        "tree": {"dropped": 0, "nodes": 12, "strays": [], "named": True, "top": True},
    }
    settings = changes.pop("settings", {})
    facts.update(changes)
    facts["settings"] = dict(facts["settings"], **settings)
    return facts


def states(lines):
    return [state for state, _, _ in lines]


def about(lines, word):
    return [(state, what, more) for state, what, more in lines if word in what or word in more]


class AHostWithEverythingInPlace(unittest.TestCase):
    def test_nothing_is_left_to_settle(self):
        lines = tool.judge(ready_host())
        self.assertNotIn(tool.NOT_READY, states(lines))
        self.assertIn("Ready for somebody else's site.", tool.render(lines))

    def test_patching_is_read_the_way_host_prepare_writes_it(self):
        self.assertTrue(about(tool.judge(ready_host()), "patches itself"))
        self.assertEqual(about(tool.judge(ready_host()), "patches itself")[0][0], tool.READY)

    def test_it_still_says_what_it_could_not_check(self):
        text = tool.render(tool.judge(ready_host()))
        self.assertIn("cannot tell a run started by hand", text)
        self.assertIn("a backup nobody has restored from is a hope", text)
        self.assertIn("open both links in the terms file yourself", text)


class EachThingThatIsSilentByDefault(unittest.TestCase):
    def not_ready(self, word, **changes):
        found = about(tool.judge(ready_host(**changes)), word)
        self.assertTrue(found, word)
        self.assertEqual(found[0][0], tool.NOT_READY, found)
        return found[0]

    def test_messages_kept_for_ever_are_remarked_on_and_do_not_refuse_the_host(self):
        for unset in ("", "forever", "7"):
            found = about(tool.judge(ready_host(settings={"MESSAGES_KEPT_DAYS": unset})), "contact form is kept until")
            self.assertEqual([state for state, _, _ in found], [tool.NOTE], unset)

    def test_a_chosen_number_of_days_is_said_back_with_what_was_not_checked(self):
        found = about(tool.judge(ready_host()), "removed after 365 days")
        self.assertEqual(found[0][0], tool.READY)
        self.assertIn("privacy notice", found[0][2])

    def test_a_backup_key_nobody_has_copied(self):
        found = self.not_ready("copied the backup key", backup_key="not_copied")
        self.assertIn("backup-key sheet", found[2])

    def test_encrypted_backups_and_no_key(self):
        found = self.not_ready("no key to encrypt", backup_key="none")
        self.assertIn("backup-key mint", found[2])
        self.assertIn("backup-key install", found[2])

    def test_a_key_whose_state_cannot_be_read_is_not_waved_through(self):
        self.not_ready("could not be read", backup_key="unknown")

    def test_a_copied_key_is_ready_and_says_what_it_did_not_check(self):
        found = about(tool.judge(ready_host(backup_key="copied")), "backup key")
        self.assertEqual(found[0][0], tool.READY)
        self.assertIn("did not open the envelope", found[0][2])

    def test_a_host_whose_backups_are_not_encrypted_is_asked_nothing_about_a_key(self):
        self.assertFalse(about(tool.judge(ready_host()), "backup key"))
        self.assertFalse(about(tool.judge(ready_host(backup_key=None)), "backup key"))

    def test_encrypted_backups_are_read_from_the_hosts_own_settings(self):
        self.assertTrue(tool.encrypted_backups("DATA_DISK=/dev/x\nBACKUP_RESTIC=sftp:bk@192.0.2.5:/data/restic\n"))
        self.assertTrue(tool.encrypted_backups("BACKUP_RESTIC='azure:container:/sites'\n"))
        for unset in ("", "BACKUP_SFTP=bk@192.0.2.5:/data\n", "BACKUP_RESTIC=\n", "BACKUP_RESTIC=''\n", "# BACKUP_RESTIC=sftp:x@y:/z\n"):
            self.assertFalse(tool.encrypted_backups(unset), unset)

    def test_the_key_is_asked_about_and_never_read(self):
        source = (PLATFORM / "bin" / "launch-check").read_text(encoding="utf-8")
        self.assertIn('"backup-key"), "status"]', source)
        self.assertNotIn("rwh-backup.key", source)
        self.assertNotIn('"sheet"', source)
        self.assertNotIn('"derive"', source)

    def test_a_relay_with_no_list_of_where_it_may_write_is_remarked_on(self):
        found = about(tool.judge(ready_host(settings={"MAIL_DOMAINS": ""})), "any address at all")
        self.assertEqual([state for state, _, _ in found], [tool.NOTE])
        self.assertFalse(about(tool.judge(ready_host()), "any address at all"))
        self.assertFalse(about(tool.judge(ready_host(settings={"MAIL_RELAY": "", "MAIL_FROM": "", "MAIL_DOMAINS": ""})), "any address at all"))

    def test_a_relay_every_site_could_use(self):
        found = self.not_ready("can send mail through", outbound_fenced=False)
        self.assertIn("smtp.example.test:25", found[1])

    def test_no_relay_and_still_no_fence(self):
        self.not_ready("can open a mail connection out", outbound_fenced=False, settings={"MAIL_RELAY": "", "MAIL_FROM": ""})

    def test_the_fence_is_read_from_what_is_loaded(self):
        loaded = """table inet research_web_hosting_outbound {
	chain output {
		type filter hook output priority filter; policy accept;
		meta skuid 0 accept
		tcp dport { 25, 465, 587, 2525 } reject with tcp reset
	}
}"""
        self.assertTrue(tool.outbound_fenced(loaded))
        self.assertFalse(tool.outbound_fenced(loaded.replace("25, 465, 587, 2525", "465, 587")))
        self.assertFalse(tool.outbound_fenced(loaded.replace("meta skuid 0 accept", "")))
        self.assertFalse(tool.outbound_fenced(loaded.replace("hook output", "hook input")))
        self.assertFalse(tool.outbound_fenced(""))

    def test_a_host_that_counts_nothing_is_asked_nothing_about_a_tracker(self):
        self.assertEqual(about(tool.judge(ready_host()), "tracker"), [])

    def test_the_hosts_own_tracker_matching_the_services_is_said(self):
        lines = about(tool.judge(ready_host(tracker="same")), "tracker")
        self.assertEqual([state for state, _, _ in lines], [tool.READY])

    def test_a_tracker_the_service_has_changed_is_a_line_somebody_sees(self):
        lines = about(tool.judge(ready_host(tracker="changed")), "tracker")
        self.assertEqual([state for state, _, _ in lines], [tool.NOTE])
        self.assertIn("counting-sites --take-tracker", lines[0][2])
        self.assertIn("find out why first", lines[0][2])
        # Sites serve the host's copy whatever the service says, so this does not refuse the host.
        self.assertNotIn(tool.NOT_READY, states(tool.judge(ready_host(tracker="changed"))))

    def test_no_copy_means_nothing_is_counted_and_says_so(self):
        lines = about(tool.judge(ready_host(tracker="none")), "tracker")
        self.assertEqual(lines[0][1], "Page views are switched on and nothing is counted")

    def test_a_service_that_did_not_answer_is_not_called_the_same(self):
        self.assertEqual([state for state, _, _ in about(tool.judge(ready_host(tracker="unknown")), "tracker")], [tool.NOTE])
        self.assertIn('facts["tracker"] = word if word in ("same", "changed", "none") else "unknown"', SOURCE)

    def test_the_tracker_is_asked_about_only_where_pages_are_counted(self):
        self.assertIn('if facts["settings"].get("COUNTING"):', SOURCE)
        self.assertIn('"counting-sites"), "--tracker-state"]', SOURCE)

    def test_nobody_hears_about_a_failure(self):
        self.not_ready("Nobody is told", hook="none")

    def test_monitoring_counts_as_being_told(self):
        lines = tool.judge(ready_host(hook="none", settings={"METRICS_FROM": "192.0.2.10"}))
        self.assertFalse(about(lines, "Nobody is told"))

    def test_a_hook_someone_else_could_write_is_worse_than_none(self):
        self.not_ready("not root's alone", hook="unsafe")

    def test_no_terms(self):
        self.not_ready("Nobody is asked to accept", terms="none")

    def test_terms_that_switch_nothing_on(self):
        self.not_ready("switches nothing on", terms="broken")

    def test_no_backup(self):
        self.not_ready("No backup leaves this host", backup_configured=False)

    def test_a_backup_that_has_never_worked(self):
        self.not_ready("has not yet worked", backup_worked=False)

    def test_a_host_that_cannot_send_mail_and_a_site_that_keeps_nothing(self):
        found = self.not_ready("cannot send mail", mail=False, forms_unkept=["lab.example.test"])
        self.assertIn("1 site keeps nothing", found[1])
        self.assertIn("lab.example.test", found[2])
        self.assertIn("flamingo", found[2])

    def test_a_host_that_cannot_send_mail_before_any_night_has_said_what_sites_carry(self):
        self.not_ready("nothing has yet said which sites keep their messages", mail=False, forms_unkept=None)

    def test_a_host_that_cannot_send_mail_where_every_form_is_kept_is_a_note(self):
        lines = tool.judge(ready_host(mail=False))
        found = [line for line in lines if "cannot send mail" in line[1]]
        self.assertEqual([line[0] for line in found], [tool.NOTE])
        self.assertIn("under Messages", found[0][2])
        self.assertNotIn(tool.NOT_READY, states(lines))

    def test_which_sites_keep_nothing_is_read_from_the_nightly_report(self):
        report = {"sites": [
            {"domain": "kept.example.test", "plugins": [{"name": "contact-form-7", "status": "active"}, {"name": "flamingo", "status": "active"}]},
            {"domain": "unkept.example.test", "plugins": [{"name": "contact-form-7", "status": "active"}, {"name": "flamingo", "status": "inactive"}]},
            {"domain": "no-form.example.test", "plugins": [{"name": "the-events-calendar", "status": "active"}]},
            {"domain": "static.example.test"},
        ]}
        self.assertEqual(tool.forms_unkept(report), ["unkept.example.test"])

    def test_no_feed(self):
        self.not_ready("Known vulnerabilities are not checked", feed=False)

    def test_plugins_the_host_keeps_are_named_with_the_hosts_own_reasons(self):
        found = about(tool.judge(ready_host(kept_plugins=({"our-map": "The campus map, by our web office.", "a-trial": "On trial until March."}, 0))), "outside the catalog")
        self.assertEqual(found[0][0], tool.NOTE)
        self.assertIn("keeps 2 plugins", found[0][1])
        self.assertIn("a-trial (On trial until March.); our-map (The campus map, by our web office.)", found[0][2])
        self.assertIn("nobody has reviewed these", found[0][2])

    def test_a_host_that_keeps_none_is_told_nothing_about_it(self):
        for none in (({}, 0), None):
            self.assertEqual(about(tool.judge(ready_host(kept_plugins=none)), "outside the catalog"), [])
        self.assertEqual(about(tool.judge(ready_host()), "will not be read"), [])

    def test_a_line_the_night_will_not_read_is_heard_about_before_the_night(self):
        found = self.not_ready("will not be read", kept_plugins=({"our-map": "The campus map."}, 2))
        self.assertIn("2 lines", found[1])
        self.assertIn("kept.example.json", found[2])

    def test_the_list_is_read_by_the_rule_the_nightly_report_uses(self):
        kept, unread = tool.kept_plugins(json.dumps({"plugins": {
            "our-map": " The campus map. ", "Bad Name": "x", "no-reason": "", "markup": "<b>why</b>", "long": "y" * 201, "number": 4}}))
        self.assertEqual((kept, unread), ({"our-map": "The campus map."}, 5))
        for broken in ("not json", "[]", '{"plugins": []}', "{}"):
            self.assertEqual(tool.kept_plugins(broken), ({}, 1), broken)
        self.assertEqual(tool.kept_plugins('{"plugins": {}}'), ({}, 0))
        nightly = (PLATFORM / "bin" / "fleet-update").read_text(encoding="utf-8")
        self.assertIn('PLAIN_NAME = re.compile(r"^[a-z0-9-]{1,64}$")', nightly)
        self.assertIn('PLAIN_NAME = re.compile(r"^[a-z0-9-]{1,64}$")', SOURCE)
        self.assertIn(r'and len(why) <= 200 and not re.search(r"[\x00-\x1f<>]", why)', nightly)
        self.assertIn(r'and len(why) <= 200 and not re.search(r"[\x00-\x1f<>]", why)', SOURCE)

    def test_no_night_yet(self):
        self.not_ready("has not been through a night", report_age=None)

    def test_a_report_that_stopped_arriving(self):
        self.not_ready("nightly report is old", report_age=40 * 3600)

    def test_a_report_that_asks_for_someone(self):
        self.not_ready("asks for a person", report_asks=True)

    def test_a_rehearsal_host(self):
        self.not_ready("rehearsal", settings={"STAGING": "1"})

    def test_a_canary_that_is_not_a_site(self):
        self.not_ready("does not exist", settings={"CANARY": "gone.example.test"})

    def test_no_canary(self):
        self.not_ready("No site is named", settings={"CANARY": ""})

    def test_a_failed_unit(self):
        self.not_ready("failed state", failed_units=["something.service"])

    def test_an_unprepared_host_gets_one_line(self):
        lines = tool.judge(ready_host(settings_missing=True))
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0][0], tool.NOT_READY)


class ChoicesAreShownNotJudged(unittest.TestCase):
    def test_an_open_dashboard_passwords_and_outside_patching_are_notes(self):
        lines = tool.judge(ready_host(identity=False, settings={"ADMIN_NETWORKS": "", "OS_UPDATES": "", "DIRECTORY_SITE": ""}))
        self.assertNotIn(tool.NOT_READY, states(lines))
        self.assertEqual(states(lines).count(tool.NOTE), 3)
        self.assertTrue(about(lines, "--password-link"))

    def test_a_dashboard_open_to_the_internet_is_a_warning_that_stops_nothing(self):
        """The one choice here that keeps out the most; and a campus with no network to name is right to leave it."""
        lines = tool.judge(ready_host(settings={"ADMIN_NETWORKS": ""}))
        found = about(lines, "sign-in page and dashboard")
        self.assertEqual([line[0] for line in found], [tool.WARNING])
        self.assertIn("host-prepare --admin-networks 192.0.2.0/24,2001:db8::/32", found[0][2])
        self.assertNotIn(tool.NOT_READY, states(lines))
        said = tool.render(lines)
        self.assertIn("Ready for somebody else's site.", said)
        self.assertTrue(said.rstrip().endswith("1 warning above.  It does not stop a launch."), said[-120:])
        self.assertIn("WARNING    Anyone on the internet", said)

    def test_a_host_with_its_networks_named_has_no_warning_and_no_last_line_about_one(self):
        lines = tool.judge(ready_host())
        self.assertNotIn(tool.WARNING, states(lines))
        self.assertTrue(tool.render(lines).rstrip().endswith("Ready for somebody else's site."))

    def test_a_warning_is_said_by_roots_tools_and_by_no_site(self):
        rules = "".join(path.read_text(encoding="utf-8") for path in (PLATFORM / "mu-plugin").glob("*.php"))
        self.assertNotIn("admin-networks", rules)
        self.assertNotIn("ADMIN_NETWORKS", rules)

    def test_a_platform_with_no_relay_of_its_own_is_a_note(self):
        lines = tool.judge(ready_host(settings={"MAIL_RELAY": ""}))
        found = about(lines, "sends no mail of its own")
        self.assertEqual([line[0] for line in found], [tool.NOTE])
        self.assertNotIn(tool.NOT_READY, states(lines))

    def test_a_relay_is_named_and_not_claimed_to_work(self):
        found = about(tool.judge(ready_host()), "through smtp.example.test:25")
        self.assertEqual(found[0][0], tool.READY)
        self.assertIn("did not send any", found[0][2])


class SmallThings(unittest.TestCase):
    def test_settings_are_read_as_host_prepare_writes_them(self):
        read = tool.read_settings("# Written by host-prepare.\nTLS_MODE=edge\nREBOOT_WINDOW='Sun *-*-* 05:30:00'\nSTAGING=\nCANARY=guide.example.test\n")
        self.assertEqual(read["REBOOT_WINDOW"], "Sun *-*-* 05:30:00")
        self.assertEqual(read["STAGING"], "")
        self.assertEqual(read["TLS_MODE"], "edge")

    def test_the_terms_test_is_the_sites_own(self):
        self.assertTrue(tool.terms_ok('{"version": "2026-12", "terms": "https://a.example/t", "privacy": "https://a.example/p"}'))
        for bad in ('{"version": "2026-12", "terms": "https://a.example/t"}',
                    '{"version": "", "terms": "https://a/t", "privacy": "https://a/p"}',
                    '{"version": "1", "terms": "http://a/t", "privacy": "https://a/p"}', "not json", "[]"):
            self.assertFalse(tool.terms_ok(bad), bad)
        self.assertTrue(tool.terms_ok((PLATFORM / "terms.example.json").read_text(encoding="utf-8")))

    def test_the_hook_must_be_roots_alone(self):
        self.assertTrue(tool.hook_ok(stat.S_IFREG | 0o700, 0))
        self.assertFalse(tool.hook_ok(stat.S_IFREG | 0o700, 1000))
        self.assertFalse(tool.hook_ok(stat.S_IFREG | 0o770, 0))
        self.assertFalse(tool.hook_ok(stat.S_IFREG | 0o600, 0))

    def test_it_changes_nothing_in_the_tree_it_reads(self):
        body = SOURCE.split('"""', 2)[2]
        for word in ("site_tree.save", "set_node", "apply_definition", "add_staff", ".place("):
            self.assertNotIn(word, body, word)

    def test_it_changes_nothing(self):
        body = SOURCE.split('"""', 2)[2]
        for word in ("write_text", "open(", ".unlink", "os.remove", "systemctl\", \"start", "systemctl\", \"enable\""):
            self.assertNotIn(word, body, word)


LISTING = """guide.example.test
    ID: 1
    Username: guide
    Server block quota: 2097152
    Server quota: 2 GiB
chem.example.test
    ID: 2
    Username: chem_bond
    Username for mailboxes: chem_bond
    Server block quota: 10485760
old.example.test
    ID: 3
    Username: hist_past
    Server block quota: Unlimited
"""


class WhomAnOwnerMayInvite(unittest.TestCase):
    """From a review: with no endings named, an owner at a public mail service could invite anyone at it."""

    def test_no_endings_named_is_said_with_what_follows_from_it(self):
        line = about(tool.judge(ready_host(settings={"OWNERS_MAY_INVITE": ""})), "may invite")[0]
        self.assertEqual(line[0], tool.NOTE)
        self.assertIn("public mail service", line[2])
        self.assertIn("--owners-may-invite", line[2])

    def test_the_endings_are_said_back(self):
        line = about(tool.judge(ready_host(settings={"OWNERS_MAY_INVITE": "example.edu,partner.example.org"})), "may invite")[0]
        self.assertEqual(line[0], tool.READY)
        self.assertIn("example.edu, partner.example.org", line[1])


class TheDiskLimit(unittest.TestCase):
    def test_no_limit_set_is_not_ready_and_says_why_a_rebuild_matters(self):
        line = about(tool.judge(ready_host(settings={"SITE_LIMIT_MB": ""})), "disk limit")[0]
        self.assertEqual(line[0], tool.NOT_READY)
        self.assertIn("--site-limit", line[2])
        self.assertIn("rebuilt", line[2])

    def test_a_limit_is_said_back(self):
        line = about(tool.judge(ready_host()), "2048 MB")[0]
        self.assertEqual((line[0], line[2]), (tool.READY, ""))

    def test_sites_with_a_limit_of_their_own_are_named_and_do_not_refuse_the_host(self):
        line = about(tool.judge(ready_host(limits_differ=["chem.example.test", "old.example.test"])), "2048 MB")[0]
        self.assertEqual(line[0], tool.READY)
        self.assertIn("2 sites have a different limit", line[2])
        self.assertIn("chem.example.test", line[2])

    def test_no_limit_at_all_is_a_choice_that_is_shown(self):
        line = about(tool.judge(ready_host(settings={"SITE_LIMIT_MB": "unlimited"})), "no disk limit")[0]
        self.assertEqual(line[0], tool.NOTE)

    def test_each_sites_limit_is_read_from_the_panels_own_list(self):
        sites = tool.read_listing(LISTING)
        self.assertEqual(sites["chem.example.test"], {"account": "chem_bond", "blocks": "10485760"})
        self.assertEqual(tool.limits_differ(sites, "2048"), ["chem.example.test", "old.example.test"])
        self.assertEqual(tool.limits_differ(sites, "unlimited"), ["chem.example.test", "guide.example.test"])
        self.assertIsNone(tool.limits_differ(sites, ""))

    def test_new_site_gives_the_limit_itself_and_reads_it_back(self):
        script = (PLATFORM / "bin" / "new-site").read_text(encoding="utf-8")
        given = script[script.index("step='setting the disk limit'"):script.index("certificate='self-signed")]
        self.assertIn('--quota "${limit_blocks}" --uquota "${limit_blocks}"', given)
        self.assertIn("Server block quota: ", given)
        self.assertIn('[[ "${given}" == "${limit_blocks}" ]]', given)
        self.assertLess(script.index("virtualmin create-domain"), script.index("step='setting the disk limit'"))

    def test_host_prepare_remembers_the_limit_and_changes_no_site_that_has_one(self):
        script = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        self.assertIn("SITE_LIMIT_MB='${site_limit}'", script)
        self.assertNotIn("modify-domain --domain", script.replace('echo "  To change one:  virtualmin modify-domain --domain', ""))
        self.assertNotIn("--apply", script[script.index("virtualmin modify-plan"):script.index('cat > "${SETTINGS_FILE}"')])

    def test_host_prepare_reads_megabytes_or_gigabytes_and_refuses_too_little(self):
        script = (PLATFORM / "bin" / "host-prepare").read_text(encoding="utf-8")
        check = script[script.index('if [[ "${site_limit}" =~ ^[0-9]{1,4}[Gg]$ ]]'):script.index('if [[ -n "${mail_relay}" ]]; then\n  if [[ !')]
        def read(value):
            done = subprocess.run(["bash", "-c", 'site_limit="$1"\n%s\nprintf "%%s" "${site_limit}"' % check, "bash", value],
                                  capture_output=True, text=True)
            return done.returncode, done.stdout
        self.assertEqual(read("2G"), (0, "2048"))
        self.assertEqual(read("2048"), (0, "2048"))
        self.assertEqual(read("0800"), (0, "800"))
        self.assertEqual(read("unlimited"), (0, "unlimited"))
        self.assertEqual(read(""), (0, ""))
        for bad in ("100", "2T", "lots", "-5", "2 G"):
            self.assertEqual(read(bad)[0], 2, bad)


class TheTreeOfUnits(unittest.TestCase):
    def tree(self, **changes):
        return dict({"dropped": 0, "nodes": 12, "strays": [], "named": True, "top": True}, **changes)

    def test_a_tree_every_site_sits_on_is_ready(self):
        line = about(tool.judge(ready_host()), "node of the tree")[0]
        self.assertEqual(line[0], tool.READY)
        self.assertIn("12 nodes", line[2])

    def test_a_site_in_a_unit_that_is_not_a_node(self):
        line = about(tool.judge(ready_host(tree=self.tree(strays=["past.hist.example.test"]))), "not in the tree")[0]
        self.assertEqual(line[0], tool.NOT_READY)
        self.assertIn("1 site sits", line[1])
        self.assertIn("past.hist.example.test", line[1])

    def test_a_tree_file_that_could_not_be_read_whole(self):
        line = about(tool.judge(ready_host(tree=self.tree(dropped=1))), "could not be read")[0]
        self.assertEqual(line[0], tool.NOT_READY)
        self.assertIn("do not move it aside", line[2])

    def test_no_tree_is_a_note_and_says_what_it_costs(self):
        line = about(tool.judge(ready_host(tree=self.tree(nodes=0, named=False, top=False))), "no tree of units")[0]
        self.assertEqual(line[0], tool.NOTE)
        self.assertIn("--load", line[2])

    def test_a_tree_that_could_not_be_looked_at_is_not_waved_through(self):
        self.assertEqual(about(tool.judge(ready_host(tree=None)), "could not be looked at")[0][0], tool.NOT_READY)

    def test_the_facts_come_from_the_tree_and_the_panels_list(self):
        tree = tool.site_tree.empty()
        tool.site_tree.set_node(tree, "chem", "Chemistry")
        tool.site_tree.add_staff(tree, "pat@example.test", "chem")
        facts = tool.tree_facts(tree, [], tool.read_listing(LISTING))
        self.assertEqual(facts, {"dropped": 0, "nodes": 1, "strays": ["old.example.test"], "named": True, "top": False})


class TheDesk(unittest.TestCase):
    def test_an_administrator_on_the_desk(self):
        line = about(tool.judge(ready_host(desk_administrators=2)), "Administrators")[0]
        self.assertEqual(line[0], tool.NOT_READY)
        self.assertIn("2 people are Administrators", line[1])
        self.assertIn("--role editor", line[2])

    def test_accounts_that_could_not_be_read_are_not_waved_through(self):
        self.assertEqual(about(tool.judge(ready_host(desk_administrators=None)), "could not be read")[0][0], tool.NOT_READY)

    def test_the_support_account_and_people_named_on_top_are_the_hosting_team(self):
        people = [{"login": "platform-support", "role": "administrator", "email": "web@example.test"},
                  {"login": "sam", "role": "administrator", "email": "Sam@Example.test"},
                  {"login": "pat", "role": "administrator", "email": "pat@example.test"},
                  {"login": "lee", "role": "editor", "email": "lee@example.test"}]
        self.assertEqual(tool.desk_administrators(people, {"sam@example.test"}), 1)
        self.assertEqual(tool.desk_administrators(people, set()), 2)

    def test_nobody_named_yet_means_everyone_sees_everything_and_it_is_said(self):
        lines = tool.judge(ready_host(tree={"dropped": 0, "nodes": 3, "strays": [], "named": False, "top": False}))
        line = about(lines, "shown every site")[0]
        self.assertEqual(line[0], tool.NOTE)
        self.assertIn("top first", line[2])

    def test_named_people_and_nobody_on_top_is_remarked_on(self):
        lines = tool.judge(ready_host(tree={"dropped": 0, "nodes": 3, "strays": [], "named": True, "top": False}))
        self.assertEqual(about(lines, "Nobody is named on the top")[0][0], tool.NOTE)

    def test_a_host_with_no_desk_is_asked_nothing_about_one(self):
        lines = tool.judge(ready_host(settings={"DESK_SITE": ""}, desk_administrators=None))
        self.assertEqual(about(lines, "no desk")[0][0], tool.NOTE)
        self.assertFalse(about(lines, "Administrator"))
        self.assertNotIn(tool.NOT_READY, states(lines))

    def test_nobody_on_the_desk_is_named_by_this(self):
        lines = tool.judge(ready_host(desk_administrators=1))
        self.assertFalse(any("@" in what or "@" in more.replace("EMAIL", "") for _, what, more in lines if "desk" in what))


if __name__ == "__main__":
    unittest.main()
