# Platform tooling

What turns a bootstrapped host into a service: the scripts and data that create sites, fill them, and keep them in order.  The templates under [`templates/`](../templates/) build the building; this directory furnishes it.

It is being built in the open, one piece at a time.  What is here works and is tested; what is not here yet is listed so nobody goes looking.

## Here now

- **`bin/md2blocks.py`** — turns a directory of markdown pages into WordPress block markup, plus a manifest of the page tree.  It is how the [faculty guide](../guide/index.md) becomes a site, and how a new site gets its starter pages.  Markdown stays the source of truth; the site is a rendering.

  ```bash
  python3 platform/bin/md2blocks.py guide /tmp/guide-build
  ```

  Every construct becomes the block a person would have made by hand, so a generated page opens in the editor as ordinary paragraphs, headings, lists, quotes and tables.  Links between pages are rewritten to site addresses, a link to a page that does not exist stops the build, and so does any markdown the converter does not understand — it names the file and line instead of guessing.  It uses the Python standard library only, because the web host should not need a package manager to publish a page.

  **Not yet checked against a live editor.**  The markup follows the block grammar, but whether WordPress accepts every block without a "this block contains unexpected content" warning is proven by opening the pages in the editor, and that waits on a host.

## Tests

```bash
python3 -m unittest discover -s platform/tests
```

One of the tests builds the guide in this repository, so a page that breaks the build is caught before it is published.

## Not here yet

- The importer that walks the manifest and creates the pages on a site.
- Site creation: one command from nothing to a hardened, populated WordPress site.
- The supported catalog of themes and plugins, as data.
- The platform's must-use plugin.
- The nightly fleet chores: updates, inventory, and the sweep for plugins that have gone bad.
