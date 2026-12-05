# Platform tooling

What turns a bootstrapped host into a service: the scripts and data that create sites, fill them, and keep them in order.  The templates under [`templates/`](../templates/) build the building; this directory furnishes it.

It is being built in the open, one piece at a time.  What is here works and is tested; what is not here yet is listed so nobody goes looking.

## Here now

- **`bin/md2blocks.py`** — turns a directory of markdown pages into WordPress block markup, plus a manifest of the page tree.  It is how the [faculty guide](../guide/index.md) becomes a site, and how a new site gets its starter pages.  Markdown stays the source of truth; the site is a rendering.

  ```bash
  python3 platform/bin/md2blocks.py guide /tmp/guide-build
  ```

  Every construct becomes the block a person would have made by hand, so a generated page opens in the editor as ordinary paragraphs, headings, lists, quotes and tables.  Links between pages are rewritten to site addresses, a link to a page that does not exist stops the build, and so does any markdown the converter does not understand — it names the file and line instead of guessing.  It uses the Python standard library only, because the web host should not need a package manager to publish a page.

  **Checked as far as the server can check.**  On a live WordPress 7.1 site, every one of the guide's pages parses into core blocks with nothing left outside a block.  What the server cannot tell you is whether the editor accepts each block without a "this block contains unexpected content" warning; that takes a person opening the pages in the editor, and it has not been done yet.

- **`bin/import-pages`** — loads a build into a site with WP-CLI, run as the site's own Unix user.  Pages are recognised on later runs by a marker stored with them, so importing twice updates instead of duplicating.  A page somebody has edited on the site since the last import is left alone and reported; `--overwrite` is for when the markdown is the source of truth.  `--dry-run` reports and changes nothing.

  ```bash
  sudo -u SITEUSER platform/bin/import-pages /tmp/guide-build --path /home/SITEUSER/public_html --dry-run
  ```

- **`bin/nginx-site-include`** — adds one `include` line to a site's Nginx server block.  Virtualmin writes those blocks and has no command for adding an Nginx directive, so this is the single edit the platform makes to them.  It tests the result with `nginx -t` and restores the file if Nginx objects.  Virtualmin leaves the line in place when it later rewrites the block.

- **`nginx/wordpress.conf`** — the file that line points at, installed on the host as `/etc/nginx/research-web-hosting/wordpress.conf`.  Pretty permalinks, no execution of anything uploaded, no XML-RPC, no serving the configuration file or dotfiles.  One file for every site, so a rule changes once.

- **`catalog.json`** — the supported themes and plugins as data.  The [catalog page](../playbook/catalog.md) is its human-readable twin, and a test keeps them in agreement.

## What a site needs that the host bootstrap does not install

Found while building the first site by hand.  These become the site-creation command; until then they are steps.

- Three PHP extensions WordPress wants and the minimal Virtualmin install lacks: `php-intl`, `php-pecl-zip`, `php-sodium`.
- WP-CLI at `/usr/local/bin/wp`, checked against its published checksum.
- Virtualmin's defaults for a new site, corrected with `virtualmin modify-web`: `--no-webmail` (no `webmail.` and `admin.` redirects), `--disable-cgi`, and `--php-fpm-mode ondemand` with a small `--php-children`.  The default starts five idle PHP workers per site and allows twenty-three, which is a great deal of memory across a fleet of quiet sites.
- WordPress installed by WP-CLI as the site's own user, with `DISALLOW_FILE_MODS` set, the bundled plugins and spare themes removed, and comments and pingbacks closed.

## Tests

```bash
python3 -m unittest discover -s platform/tests
```

One of the tests builds the guide in this repository, so a page that breaks the build is caught before it is published.

## Not here yet

- Site creation as one command.  Every step has now been done by hand on a real host; the command that strings them together is next.
- Images.  The converter records where each one goes; the importer does not upload them yet.
- The platform's must-use plugin.
- The nightly fleet chores: updates, inventory, and the sweep for plugins that have gone bad.
