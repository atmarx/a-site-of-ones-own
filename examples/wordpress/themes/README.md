# A theme's own words

One folder per catalog theme, named by its slug: `twentytwentyfive`, `twentytwentyfour`, `twentytwentythree`, `ipsum`, `extendable`, `ollie`, `kadence`.

Each folder holds nine files:

- **`theme.md`**: the page *Using {Theme} well*, with its own `# ` title.  It covers what the theme is good at and the kind of group it suits, its header and menu and how to change them, its style variations, the patterns that do the most for a group site, and what to leave alone.
- **One file per page in `../pages/`**, named the same (`index.md`, `research.md`, `people.md`, …).  It holds the words alone, with no title.  `assemble` sets them under *Laying it out in {Theme}* on that page.  Say how this theme carries this page: which pattern to start from, what the People block's layout looks like here, where the theme puts the title.

`assemble` stops if a page has no file here, or a file here has no page.  A theme that has nothing particular to say about a page says so in one line, and says why.

The facts come from Zoe's notes on each theme, [`design/themes/by-theme.md`](../../../design/themes/by-theme.md).  Nothing goes in a file here that hasn't been seen on that theme.
