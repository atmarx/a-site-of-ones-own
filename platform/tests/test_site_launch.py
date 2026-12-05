"""Opening a site to the public, and taking that back (platform/bin/site-launch)."""

import importlib.machinery
import importlib.util
import types
import unittest
from pathlib import Path

PLATFORM = Path(__file__).resolve().parents[1]


def load(name, filename):
    loader = importlib.machinery.SourceFileLoader(name, str(PLATFORM / "bin" / filename))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


tool = load("site_launch", "site-launch")
sites = load("sites_for_launch", "sites")
SOURCE = (PLATFORM / "bin" / "site-launch").read_text(encoding="utf-8")


class FakeSite:
    """Stands in for WordPress's command line on one site."""

    def __init__(self, installed=True, public="0", refuse_update=False):
        self.installed, self.public, self.refuse_update = installed, public, refuse_update
        self.calls = []

    def __call__(self, user, root, *arguments):
        self.calls.append(arguments)
        answer = types.SimpleNamespace(returncode=0, stdout="", stderr="")
        if arguments == ("core", "is-installed"):
            answer.returncode = 0 if self.installed else 1
        elif arguments == ("option", "get", "blog_public"):
            answer.stdout = self.public + "\n"
        elif arguments[:3] == ("option", "update", "blog_public"):
            if self.refuse_update:
                answer.returncode, answer.stderr = 1, "Error: no"
            else:
                self.public = arguments[3]
        return answer


class Launching(unittest.TestCase):
    def run_it(self, site, withdraw=False):
        said = []
        status, changed = tool.launch("lab.example.test", "unit_lab", "/home/unit_lab/public_html", withdraw, wp=site, say=said.append)
        return status, changed, " ".join(said)

    def test_a_new_site_is_opened(self):
        site = FakeSite(public="0")
        status, changed, said = self.run_it(site)
        self.assertEqual((status, changed, site.public), (0, True, "1"))
        self.assertIn("joins the directory", said)

    def test_launching_twice_changes_nothing_and_is_not_an_error(self):
        site = FakeSite(public="1")
        status, changed, said = self.run_it(site)
        self.assertEqual((status, changed), (0, False))
        self.assertIn("already open", said)
        self.assertNotIn(("option", "update", "blog_public", "1"), site.calls)

    def test_a_launch_can_be_taken_back_and_says_what_that_does_not_do(self):
        site = FakeSite(public="1")
        status, changed, said = self.run_it(site, withdraw=True)
        self.assertEqual((status, changed, site.public), (0, True, "0"))
        self.assertIn("still answer anyone who has the address", said)
        self.assertIn("site-hold", said)

    def test_a_site_of_files_is_refused_in_a_sentence(self):
        site = FakeSite(installed=False)
        status, changed, said = self.run_it(site)
        self.assertEqual((status, changed), (1, False))
        self.assertIn("no WordPress in it", said)
        self.assertEqual(site.calls, [("core", "is-installed")])

    def test_a_refused_change_is_a_failure_not_a_launch(self):
        status, changed, said = self.run_it(FakeSite(refuse_update=True))
        self.assertEqual((status, changed), (1, False))
        self.assertIn("Could not change", said)


class HowItRuns(unittest.TestCase):
    def test_wordpress_is_run_as_the_site_never_as_root(self):
        self.assertIn('"runuser", "-u", user', SOURCE)
        self.assertNotIn("--allow-root", SOURCE)

    def test_it_never_reads_the_site_by_path(self):
        for word in ("open(", "os.path.is", "os.stat", "read_text"):
            self.assertNotIn(word, SOURCE.split('"""', 2)[2], word)

    def test_details_come_from_the_first_match(self):
        listing = "lab.example.test\n    Username: unit_lab\n    HTML directory: /home/unit_lab/public_html\n    Username: other\n"
        self.assertEqual(tool.parse_details(listing), ("unit_lab", "/home/unit_lab/public_html"))


class InTheOneCommand(unittest.TestCase):
    def test_the_plans(self):
        self.assertEqual(sites.plan_launch("lab.example.test"), [[sites.tool("site-launch"), "lab.example.test"]])
        self.assertEqual(sites.plan_launch("lab.example.test", withdraw=True),
                         [[sites.tool("site-launch"), "lab.example.test", "--withdraw"]])

    def test_it_is_the_last_choice_so_the_runbooks_numbers_do_not_move(self):
        self.assertIs(sites.MENU[-1][0], sites.do_launch)
        self.assertIs(sites.MENU[8][0], sites.do_export)


if __name__ == "__main__":
    unittest.main()
