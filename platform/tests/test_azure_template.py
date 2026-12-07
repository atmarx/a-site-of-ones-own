"""The Azure template, checked as far as it can be without deploying it.

It has not been deployed since its bootstrap last changed.  These hold the
things a deployment would trip on first: a placeholder nobody fills, a
bootstrap too large for Azure to hand to the VM, and a script that is not
valid shell once the placeholders are filled.
"""
import base64
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

AZURE = Path(__file__).resolve().parents[2] / "templates" / "azure"
BICEP = (AZURE / "main.bicep").read_text(encoding="utf-8")
BOOTSTRAP = (AZURE / "bootstrap" / "virtualmin-bootstrap.sh").read_text(encoding="utf-8")
TOKEN = re.compile(r"__[A-Z0-9]+(?:_[A-Z0-9]+)*__")

# Azure hands custom data to the VM as one value of at most 65,535 bytes
# before encoding.  Stop well short, so the day it is nearly full is a failed
# test and not a failed deployment.
CUSTOM_DATA_LIMIT = 65535
ROOM_TO_KEEP = 16000


def composed():
    filled = BOOTSTRAP
    for token, helper in (("__GROW_SCRIPT_BASE64__", "grow-data-disk.sh"), ("__BACKUP_SCRIPT_BASE64__", "virtualmin-backup.sh")):
        encoded = base64.b64encode((AZURE / "bootstrap" / helper).read_bytes()).decode("ascii")
        filled = filled.replace(token, encoded)
    for token, value in (("__HOST_FQDN__", "host.region.cloudapp.example"), ("__ADMIN_USERNAME__", "hostadmin"),
                         ("__BACKUP_STORAGE_ACCOUNT__", "examplebackups"), ("__BACKUP_CONTAINER__", "virtualmin-backups"),
                         ("__ADMIN_SOURCE_CIDRS__", "192.0.2.0/24,198.51.100.7/32")):
        filled = filled.replace(token, value)
    return filled


class Placeholders(unittest.TestCase):
    def test_every_placeholder_in_the_bootstrap_is_filled_by_the_template(self):
        for token in sorted(set(TOKEN.findall(BOOTSTRAP))):
            self.assertIn("'%s'" % token, BICEP, "%s is in the bootstrap and the template never fills it" % token)

    def test_the_template_fills_nothing_the_bootstrap_does_not_have(self):
        for token in sorted(set(TOKEN.findall(BICEP))):
            self.assertIn(token, BOOTSTRAP, "the template fills %s, which the bootstrap does not contain" % token)

    def test_each_is_there_once(self):
        # replace() fills every occurrence; a second one in a comment or a
        # check would be filled too, and change what that line means.
        for token in sorted(set(TOKEN.findall(BOOTSTRAP))):
            self.assertEqual(BOOTSTRAP.count(token), 1, token)

    def test_none_survive_filling(self):
        self.assertEqual(TOKEN.findall(composed()), [])

    def test_the_helpers_carry_no_placeholders_of_their_own(self):
        # They are embedded encoded, so nothing could fill one.
        for helper in ("grow-data-disk.sh", "virtualmin-backup.sh"):
            self.assertEqual(TOKEN.findall((AZURE / "bootstrap" / helper).read_text(encoding="utf-8")), [], helper)


class WhatTheVmIsHanded(unittest.TestCase):
    def test_it_fits_with_room_to_spare(self):
        size = len(composed().encode("utf-8"))
        self.assertLess(size, CUSTOM_DATA_LIMIT - ROOM_TO_KEEP,
                        "the filled bootstrap is %d bytes; Azure refuses custom data over %d" % (size, CUSTOM_DATA_LIMIT))

    def test_it_is_a_script_cloud_init_will_run(self):
        self.assertTrue(composed().startswith("#!/usr/bin/env bash\n"))

    def test_it_is_valid_shell_once_filled(self):
        with tempfile.NamedTemporaryFile("w", suffix=".sh", encoding="utf-8") as handle:
            handle.write(composed())
            handle.flush()
            done = subprocess.run(["bash", "-n", handle.name], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_the_embedded_helpers_come_back_as_they_went_in(self):
        filled = composed()
        for helper in ("grow-data-disk.sh", "virtualmin-backup.sh"):
            original = (AZURE / "bootstrap" / helper).read_bytes()
            encoded = base64.b64encode(original).decode("ascii")
            line = [l for l in filled.splitlines() if encoded in l]
            self.assertEqual(len(line), 1, helper)
            self.assertIn("| base64 --decode > /usr/local/sbin/", line[0])
            self.assertIn("printf '%s' '", line[0])
            self.assertNotIn("'", encoded)

    def test_the_helpers_are_valid_shell(self):
        for helper in ("grow-data-disk.sh", "virtualmin-backup.sh"):
            done = subprocess.run(["bash", "-n", str(AZURE / "bootstrap" / helper)], capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, helper + ": " + done.stderr)


class TheBackupJobHasOneNameOnEveryHost(unittest.TestCase):
    """Five tools find the backup by its unit's name: the morning read, the
    launch check, the failure notice, the record of when it last worked, and
    the check that a restart would not interrupt it.  This template once
    called the unit something else, and on a host built from it all five
    would have looked straight past the backup."""

    TEMPLATES = Path(__file__).resolve().parents[2] / "templates"
    NAME = "virtualmin-offhost-backup"

    def test_both_templates_use_it(self):
        for template in ("azure", "proxmox"):
            text = (self.TEMPLATES / template / "bootstrap" / "virtualmin-bootstrap.sh").read_text(encoding="utf-8")
            self.assertIn("/etc/systemd/system/%s.service" % self.NAME, text, template)
            self.assertIn("/etc/systemd/system/%s.timer" % self.NAME, text, template)
            self.assertEqual(re.findall(r"virtualmin-[a-z]+-backup", text).count(self.NAME),
                             len(re.findall(r"virtualmin-[a-z]+-backup", text)), template)

    def test_the_tools_look_for_it(self):
        bin_dir = Path(__file__).resolve().parents[1] / "bin"
        for tool in ("last-night", "launch-check", "host-prepare", "notify-failure", "host-patch"):
            self.assertIn(self.NAME, (bin_dir / tool).read_text(encoding="utf-8"), tool)

    def test_the_azure_check_script_asks_for_it(self):
        self.assertIn("%s.timer" % self.NAME, (AZURE / "scripts" / "verify.ps1").read_text(encoding="utf-8"))



class HostLogs(unittest.TestCase):
    """Optional, off by default, and the house rather than the people.  Not compiled and not deployed: these hold the shape."""

    DEPLOY = (AZURE / "scripts" / "deploy.ps1").read_text(encoding="utf-8")
    RULE = BICEP[BICEP.index("resource logRule 'Microsoft.Insights/dataCollectionRules@"):BICEP.index("resource logRuleAssociation ")]

    def test_no_workspace_named_means_nothing_is_sent(self):
        self.assertIn("param logAnalyticsWorkspaceId string = ''", BICEP)
        self.assertIn("var shipLogs = !empty(logAnalyticsWorkspaceId)", BICEP)
        for resource in ("logAgent", "logRule", "logRuleAssociation"):
            self.assertRegex(BICEP, r"resource %s '[^']+' = if \(shipLogs\) \{" % resource)

    def test_the_template_never_makes_the_workspace(self):
        # It, its retention and where its contents go next are the security team's.
        self.assertNotIn("Microsoft.OperationalInsights/workspaces@", BICEP)

    def test_what_is_sent_is_four_facilities_and_no_files(self):
        self.assertEqual(re.findall(r"^            '([a-z0-9]+)'$", self.RULE, re.MULTILINE), ["auth", "authpriv", "daemon", "local5"])
        self.assertEqual(self.RULE.count("'Microsoft-Syslog'"), 4)
        for never in ("logFiles", "access_log", "filePatterns", "'*'", "Debug"):
            self.assertNotIn(never, self.RULE)

    def test_the_platforms_lines_are_the_facility_its_tools_write_to(self):
        collect = (AZURE.parents[1] / "platform" / "bin" / "event-collect").read_text(encoding="utf-8")
        self.assertIn('syslog.openlog("research-web-hosting", 0, syslog.LOG_LOCAL5)', collect)
        self.assertIn("syslog.syslog(syslog.LOG_NOTICE,", collect)
        platform = self.RULE[self.RULE.index("name: 'platformEvents'"):self.RULE.index("destinations:")]
        self.assertIn("'local5'", platform)
        self.assertIn("'Notice'", platform)

    def test_the_rule_sits_in_the_workspaces_region(self):
        self.assertIn("var logRuleLocation = empty(logAnalyticsWorkspaceLocation) ? location : logAnalyticsWorkspaceLocation", BICEP)
        self.assertIn("location: logRuleLocation", self.RULE)

    def test_the_agent_is_one_that_knows_this_operating_system(self):
        agent = BICEP[BICEP.index("resource logAgent "):BICEP.index("resource logRule ")]
        self.assertIn("publisher: 'Microsoft.Azure.Monitor'", agent)
        self.assertIn("type: 'AzureMonitorLinuxAgent'", agent)
        version = re.search(r"typeHandlerVersion: '1\.(\d+)'", agent)
        self.assertGreaterEqual(int(version.group(1)), 44)

    def test_the_deploy_script_can_name_the_workspace(self):
        self.assertIn("[string]$LogAnalyticsWorkspaceId = '',", self.DEPLOY)
        self.assertIn("logAnalyticsWorkspaceId = @{ value = $LogAnalyticsWorkspaceId }", self.DEPLOY)
        self.assertIn("logAnalyticsWorkspaceLocation = @{ value = $LogAnalyticsWorkspaceLocation }", self.DEPLOY)

    def test_the_template_still_closes_everything_it_opens(self):
        # No compiler here.  This catches a dropped bracket and nothing subtler.
        for opening, closing in ("{}", "[]", "()"):
            self.assertEqual(BICEP.count(opening), BICEP.count(closing), opening)
        self.assertEqual(BICEP.count("'") % 2, 0)

    def test_the_page_says_what_is_not_sent_and_that_this_was_not_deployed(self):
        page = (AZURE / "README.md").read_text(encoding="utf-8")
        logs = page[page.index("## Host logs"):page.index("## Prerequisites")]
        for said in ("It does not make the workspace.", "Web access logs.", "no person", "Not deployed."):
            self.assertIn(said, logs)


if __name__ == "__main__":
    unittest.main()
