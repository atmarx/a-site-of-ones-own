#!/usr/bin/env python3
"""Open every page of a site in the block editor, in a real browser, and
report anything the editor does not accept.

    EDITOR_CHECK_PASSWORD=... ./check-blocks.py https://SITE --user LOGIN [--posts]

Pages made by a script (the starter pages, an imported guide) are block
markup written by hand.  WordPress stores whatever it is given; only the
editor, in a browser, decides whether each block is one it recognises and
whether the saved markup matches what that block would have written.  When
it does not, the person who opens the page meets "This block contains
unexpected or invalid content" where their page should be.  No test on the
server can see that.  This one can.

For each page it reports:

  invalid    blocks whose saved markup the editor would not have written
  unknown    blocks of a type this site does not have
  loose      content the editor found outside any block ("Classic")

and exits 1 if there are any.  It also prints what the editor's save button
says for a published page, because guides tell people to click it by name.

It signs in with a password, so it is for a site that still has them: a
development site, or a throwaway account on a site not yet on campus
sign-in.  It opens pages and reads them.  It never saves.

Needs Playwright for Python and a Chromium it can drive:
    pip install playwright && playwright install chromium
"""

import argparse
import os
import sys

WALK = """
() => {
  const found = [];
  const walk = (blocks, path) => blocks.forEach((block, index) => {
    const here = path.concat(index + 1).join('.');
    let kind = null;
    if (block.name === 'core/missing') kind = 'unknown';
    else if (block.name === 'core/freeform') kind = 'loose';
    else if (block.isValid === false) kind = 'invalid';
    found.push({name: block.name, kind, where: here,
                original: block.name === 'core/missing' ? block.attributes.originalName : null});
    walk(block.innerBlocks || [], path.concat(index + 1));
  });
  walk(wp.data.select('core/block-editor').getBlocks(), []);
  const button = document.querySelector('.editor-post-publish-button, .editor-post-publish-button__button');
  return {
    blocks: found,
    button: button ? button.textContent.trim() : null,
    title: wp.data.select('core/editor').getEditedPostAttribute('title'),
    status: wp.data.select('core/editor').getEditedPostAttribute('status'),
    dirty: wp.data.select('core/editor').isEditedPostDirty(),
  };
}
"""

READY = """
() => window.wp && wp.data && wp.data.select('core/editor') && wp.data.select('core/block-editor')
      && wp.data.select('core/editor').getCurrentPostId()
      && (wp.data.select('core/block-editor').getBlockCount() > 0
          || wp.data.select('core/editor').getEditedPostContent() === '')
"""


def post_ids(page, site, post_type):
    """Every page (or post) the signed-in account can see in the dashboard's list."""
    ids, number = [], 1
    while True:
        page.goto("%s/wp-admin/edit.php?post_type=%s&paged=%d" % (site, post_type, number), wait_until="domcontentloaded")
        rows = page.eval_on_selector_all("#the-list tr[id^='post-']", "rows => rows.map(row => row.id.slice(5))")
        fresh = [row for row in rows if row not in ids]
        if not fresh:
            return ids
        ids.extend(fresh)
        number += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("site", help="the site's address, with https://")
    parser.add_argument("--user", required=True)
    parser.add_argument("--posts", action="store_true", help="check posts as well as pages")
    arguments = parser.parse_args()
    password = os.environ.get("EDITOR_CHECK_PASSWORD")
    if not password:
        print("Put the account's password in EDITOR_CHECK_PASSWORD.", file=sys.stderr)
        return 2
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("This needs Playwright: pip install playwright && playwright install chromium", file=sys.stderr)
        return 2
    site = arguments.site.rstrip("/")

    problems, labels, checked, blocks_seen = 0, set(), 0, 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_context().new_page()
        page.goto("%s/wp-login.php" % site, wait_until="domcontentloaded")
        if "wp-login.php" not in page.url:
            print("The site sent the browser to %s instead of showing a password form.  "
                  "It is on campus sign-in; this check needs a site with passwords." % page.url.split("?")[0], file=sys.stderr)
            return 2
        page.fill("#user_login", arguments.user)
        page.fill("#user_pass", password)
        page.click("#wp-submit")
        page.wait_for_load_state("domcontentloaded")
        if "/wp-admin" not in page.url:
            print("Could not sign in as %s." % arguments.user, file=sys.stderr)
            return 2

        for post_type in ["page"] + (["post"] if arguments.posts else []):
            for post in post_ids(page, site, post_type):
                page.goto("%s/wp-admin/post.php?post=%s&action=edit" % (site, post), wait_until="domcontentloaded")
                try:
                    page.wait_for_function(READY, timeout=45000)
                except Exception:
                    print("%-5s %-6s the editor did not finish loading" % (post_type, post))
                    problems += 1
                    continue
                page.wait_for_timeout(500)
                result = page.evaluate(WALK)
                bad = [block for block in result["blocks"] if block["kind"]]
                checked += 1
                blocks_seen += len(result["blocks"])
                if result["status"] == "publish" and result["button"]:
                    labels.add(result["button"])
                line = "%-5s %-6s %-9s %3d blocks  %s" % (
                    post_type, post, result["status"], len(result["blocks"]), result["title"] or "(untitled)")
                if result["dirty"]:
                    line += "   [the editor wants to change this page on opening]"
                print(line)
                for block in bad:
                    problems += 1
                    print("        %-8s block %s: %s" % (
                        block["kind"], block["where"], block["original"] or block["name"]))
        browser.close()

    print()
    print("%d opened, %d blocks, %d the editor does not accept." % (checked, blocks_seen, problems))
    if labels:
        print("The save button on a published page reads: %s" % " / ".join(sorted(labels)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
