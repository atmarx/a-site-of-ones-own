"""A site's certificate is served with the certificates above it (platform/bin/site-certificate), and the nightly check looks."""

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

PLATFORM = Path(__file__).resolve().parents[1]
_path = str(PLATFORM / "bin" / "site-certificate")
_loader = importlib.machinery.SourceFileLoader("site_certificate", _path)
_spec = importlib.util.spec_from_loader("site_certificate", _loader)
tool = importlib.util.module_from_spec(_spec)
_loader.exec_module(tool)

ENFORCE = (PLATFORM / "bin" / "site-enforce").read_text(encoding="utf-8")
BLOCK = ENFORCE[ENFORCE.index("# --- the certificate is served with the certificates that stand above it"):ENFORCE.index("# A site that is not WordPress (the directory")]

MADE = {}
FOLDER = None


def _run(*arguments):
    subprocess.run(arguments, check=True, capture_output=True, cwd=FOLDER)


def _signed(name, subject, by, extensions):
    """A certificate for `subject`, signed by the one called `by`, with these extension lines."""
    with open(os.path.join(FOLDER, name + ".ext"), "w", encoding="ascii") as handle:
        handle.write(extensions + "\n")
    _run("openssl", "req", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-keyout", name + ".key", "-out", name + ".csr", "-subj", subject)
    _run("openssl", "x509", "-req", "-in", name + ".csr", "-CA", by + ".pem", "-CAkey", by + ".key", "-CAcreateserial", "-out", name + ".pem", "-days", "2", "-extfile", name + ".ext")


def setUpModule():
    """A root, an intermediate it signed, and sites' certificates the intermediate signed: made here, for names that are nobody's."""
    global FOLDER
    if not shutil.which("openssl"):
        raise unittest.SkipTest("openssl is not on this machine")
    FOLDER = tempfile.mkdtemp(prefix="test-site-certificate-")
    for name in ("root", "other"):
        _run("openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-keyout", name + ".key", "-out", name + ".pem",
             "-subj", "/CN=Test %s" % name, "-days", "2", "-addext", "basicConstraints=critical,CA:TRUE")
    _signed("between", "/CN=Test Intermediate", "root", "basicConstraints=critical,CA:TRUE\nauthorityInfoAccess=caIssuers;URI:http://ca.example.org/root")
    _signed("site", "/CN=lab.example.edu", "between", "basicConstraints=CA:FALSE\nauthorityInfoAccess=caIssuers;URI:http://ca.example.org/between")
    _signed("silent", "/CN=silent.example.edu", "between", "basicConstraints=CA:FALSE")
    _signed("odd", "/CN=odd.example.edu", "between", "basicConstraints=CA:FALSE\nauthorityInfoAccess=caIssuers;URI:ftp://ca.example.org/between")
    for name in ("root", "other", "between", "site", "silent", "odd"):
        MADE[name] = tool.split(Path(FOLDER, name + ".pem").read_text(encoding="ascii"))[0]
        _run("openssl", "x509", "-in", name + ".pem", "-outform", "DER", "-out", name + ".der")
        MADE[name + ".der"] = Path(FOLDER, name + ".der").read_bytes()


def tearDownModule():
    if FOLDER:
        shutil.rmtree(FOLDER)


class Published:
    """What is published at each address, and a count of what was asked for."""

    def __init__(self, at):
        self.at, self.asked = at, []

    def __call__(self, address):
        self.asked.append(address)
        return self.at.get(address)


class WhatIsServed(unittest.TestCase):
    def test_a_certificate_that_signed_itself_has_nothing_above_it(self):
        self.assertIsNone(tool.served_whole(MADE["root"], MADE["root"]))

    def test_a_sites_certificate_alone_is_not_whole_and_with_the_one_above_it_is(self):
        self.assertIs(tool.served_whole(MADE["site"], MADE["site"]), False)
        self.assertIs(tool.served_whole(MADE["site"], MADE["site"] + "\n" + MADE["between"]), True)

    def test_a_file_with_no_certificate_in_it_is_a_problem_and_not_in_order(self):
        with self.assertRaises(tool.Problem):
            tool.served_whole("-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----\n", "")


class TheWayUp(unittest.TestCase):
    def setUp(self):
        self.published = Published({"http://ca.example.org/between": MADE["between.der"], "http://ca.example.org/root": MADE["root.der"]})

    def test_it_fetches_what_each_names_and_stops_at_the_root_without_keeping_it(self):
        self.assertEqual(tool.above(MADE["site"], fetch=self.published), [MADE["between"]])
        self.assertEqual(self.published.asked, ["http://ca.example.org/between", "http://ca.example.org/root"])

    def test_what_is_published_is_kept_only_if_it_signed_the_one_below(self):
        """Trust comes from the signature.  Whoever answers at the address, a certificate that did not sign this one is refused."""
        self.published.at["http://ca.example.org/between"] = MADE["other.der"]
        with self.assertRaises(tool.Problem) as refused:
            tool.above(MADE["site"], fetch=self.published)
        self.assertIn("did not sign", str(refused.exception))

    def test_the_certificate_itself_served_back_is_not_the_one_above_it(self):
        """openssl agrees a certificate 'verifies' against itself.  From review: an address serving the site's own certificate gave four kept."""
        self.assertTrue(tool.stands_above(MADE["site"], MADE["site"]), "which is why above() has to ask more than this")
        self.published.at["http://ca.example.org/between"] = MADE["site.der"]
        with self.assertRaises(tool.Problem) as refused:
            tool.above(MADE["site"], fetch=self.published)
        self.assertIn("already in hand", str(refused.exception))
        self.assertEqual(len(self.published.asked), 1)

    def test_one_already_kept_served_back_further_up_is_refused_too(self):
        self.published.at["http://ca.example.org/root"] = MADE["between.der"]
        with self.assertRaises(tool.Problem) as refused:
            tool.above(MADE["site"], fetch=self.published)
        self.assertIn("already in hand", str(refused.exception))

    def test_its_name_has_to_be_the_name_the_one_below_says_signed_it(self):
        source = Path(_path).read_text(encoding="utf-8")
        self.assertIn("if about(found)[0] != issuer or not stands_above(found, current):", source)

    def test_a_failure_does_not_repeat_the_address_which_is_a_strangers_words(self):
        """From review: a mis-shaped address was printed whole, markup and all, and a well-shaped one reads as a sentence."""
        for certificate, at in ((MADE["odd"], None), (MADE["site"], b"<html>"), (MADE["site"], MADE["other.der"]), (MADE["site"], MADE["site.der"])):
            self.published.at["http://ca.example.org/between"] = at
            with self.assertRaises(tool.Problem) as refused:
                tool.above(certificate, fetch=self.published)
            self.assertNotIn("ca.example.org", str(refused.exception))
            self.assertNotIn("://", str(refused.exception))
            self.assertIn("authorityInfoAccess", str(refused.exception), "and says how to see it")

    def test_nothing_fetched_or_something_that_is_no_certificate_is_a_problem(self):
        for answer in (None, b"", b"<html>not found</html>", b"\x30\x82" + b"\x00" * 40, MADE["between.der"] * 200):
            self.published.at["http://ca.example.org/between"] = answer
            with self.assertRaises(tool.Problem):
                tool.above(MADE["site"], fetch=self.published)

    def test_only_a_plain_web_address_is_fetched(self):
        with self.assertRaises(tool.Problem):
            tool.above(MADE["odd"], fetch=self.published)
        self.assertEqual(self.published.asked, [], "refused before anything was asked for")
        for never in ("file:///etc/passwd", "http://ca.example.org/a b", "http://ca.example.org/x?y=1", "http://[::1]/", "http://user@ca.example.org/", "gopher://x/"):
            self.assertIsNone(tool.ADDRESS.match(never), never)

    def test_a_certificate_that_names_no_address_gives_nothing_and_asks_nothing(self):
        self.assertEqual(tool.above(MADE["silent"], fetch=self.published), [])
        self.assertEqual(self.published.asked, [])

    def test_it_goes_up_a_few_steps_and_no_further(self):
        self.assertEqual(tool.above(MADE["site"], fetch=self.published, steps=1), [MADE["between"]])
        self.assertEqual(len(self.published.asked), 1)
        self.assertLessEqual(tool.STEPS_UP, 5)

    def test_text_is_taken_as_it_is_and_binary_is_turned_into_text(self):
        self.assertEqual(tool.as_pem(MADE["between"].encode()), MADE["between"])
        self.assertEqual(tool.as_pem(MADE["between.der"]), MADE["between"])


class TheFetch(unittest.TestCase):
    def test_no_redirect_is_followed(self):
        """From review: it was said to follow two and followed none.  None is right, and this keeps a later hand from adding one."""
        for never in ("-L", "--location", "--location-trusted", "--max-redirs", "--proto-redir"):
            self.assertNotIn(never, tool.FETCH)
        self.assertEqual(tool.FETCH[-1], "--", "the address is an address and never an option")
        self.assertIn("=http,https", tool.FETCH)

    def test_the_size_is_counted_here_and_not_on_the_fetching_programs_word(self):
        """From review: an older curl handed back 300 MB when the server never said how much was coming."""
        endless = [sys.executable, "-c", "import sys\nwhile True: sys.stdout.buffer.write(b'x' * 65536)"]
        began = time.monotonic()
        self.assertIsNone(tool.fetch("http://ca.example.org/x", command=endless))
        self.assertLess(time.monotonic() - began, 10, "stopped, not waited out")

    def test_exactly_the_most_allowed_is_taken_and_one_byte_more_is_not(self):
        say = "import sys; sys.stdout.buffer.write(b'x' * %d)"
        self.assertEqual(len(tool.fetch("http://ca.example.org/x", command=[sys.executable, "-c", say % tool.LARGEST])), tool.LARGEST)
        self.assertIsNone(tool.fetch("http://ca.example.org/x", command=[sys.executable, "-c", say % (tool.LARGEST + 1)]))

    def test_a_fetch_that_failed_gives_nothing_even_if_it_wrote_something(self):
        self.assertIsNone(tool.fetch("http://ca.example.org/x", command=[sys.executable, "-c", "import sys; sys.stdout.write('partial'); sys.exit(22)"]))
        self.assertEqual(tool.fetch("http://ca.example.org/x", command=[sys.executable, "-c", "import sys; sys.stdout.write('whole')"]), b"whole")


class TheCommand(unittest.TestCase):
    def run_it(self, *arguments):
        said, erred = io.StringIO(), io.StringIO()
        with mock.patch.object(tool.os, "geteuid", return_value=0), contextlib.redirect_stdout(said), contextlib.redirect_stderr(erred):
            status = tool.main(list(arguments))
        return status, said.getvalue() + erred.getvalue()

    def test_a_file_outside_the_control_panels_folder_is_not_read(self):
        """A site keeps nothing of its own there; a certificate in a site's home is the site's to have written."""
        status, said = self.run_it("lab.example.edu", "--own", os.path.join(FOLDER, "site.pem"))
        self.assertEqual(status, 0)
        self.assertIn("kept outside", said)

    def test_a_link_out_of_that_folder_is_followed_before_deciding(self):
        self.assertIn("os.path.realpath(path).startswith(KEPT_UNDER)", Path(_path).read_text(encoding="utf-8"))
        self.assertEqual(tool.KEPT_UNDER, "/etc/ssl/virtualmin/")

    def test_a_name_that_is_not_a_sites_address_is_refused(self):
        for never in ("--all", "lab", "lab.example.edu; id", "../x.example.edu"):
            with self.subTest(never):
                try:
                    status, _ = self.run_it(never)
                except SystemExit as left:
                    status = left.code
                self.assertEqual(status, 2)

    def test_installing_is_the_control_panels_own_command(self):
        source = Path(_path).read_text(encoding="utf-8")
        self.assertIn('["virtualmin", "install-cert", "--domain", domain, "--ca", path]', source)
        self.assertNotIn("ssl.combined", source, "the tool writes none of the control panel's files itself")
        self.assertNotIn("nginx", source.split('"""')[2])


class TheNightlyCheck(unittest.TestCase):
    def test_every_kind_of_site_is_looked_at(self):
        """A site of files has a certificate too, so this comes before such a site leaves the checks."""
        self.assertLess(ENFORCE.index("bin/site-certificate"), ENFORCE.index("not a WordPress site; nothing more to check"))

    def test_it_is_handed_what_the_control_panel_already_said(self):
        self.assertIn("sed -n 's/^ *SSL cert file: //p' <<< \"${details}\"", BLOCK)
        self.assertIn('--own "${own_certificate}"', BLOCK)
        self.assertIn('certificate_look+=(--served "${served_certificate}")', BLOCK)

    def test_a_check_looks_and_changes_nothing(self):
        self.assertIn("(( check_only )) && certificate_look+=(--check)", BLOCK)

    def test_put_right_is_a_fix_and_anything_else_is_a_failure(self):
        self.assertIn("if (( certificate_status == 3 )); then\n      report", BLOCK)
        self.assertIn("elif (( certificate_status != 0 )); then", BLOCK)
        self.assertIn('problem "${certificate_said}"', BLOCK)

    def test_a_site_with_no_certificate_on_record_is_passed_over(self):
        self.assertIn('if [[ -n "${own_certificate}" ]]; then', BLOCK)


if __name__ == "__main__":
    unittest.main()
