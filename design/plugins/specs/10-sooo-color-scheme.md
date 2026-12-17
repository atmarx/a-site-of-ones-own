# sooo-color-scheme: the light/dark/system switch

**In one line:** a three-way control, Light, Dark and System, for themes that have a dark style.  It follows the visitor's system by default and remembers a choice in their browser only.

| | |
|---|---|
| Slug | `sooo-color-scheme` |
| Size | About 260 lines (PHP 150, JS 80, CSS 30) |
| Front-end script | Yes, about 80 lines.  Without it the page still follows the system. |

The riskiest of the ten.  Its core step, turning a theme's dark style into CSS a visitor can switch to, rests on WordPress internals I haven't read.  See Open questions; a proof of concept on one theme comes first.

## Problem

Many visitors read at night, or have a system set to dark, or find a bright page painful.  A block theme's dark look is a *style variation* the owner picks for everyone: a visitor can't choose it, and the page doesn't follow their system.  A visitor on a dark system gets a white page, and one who wants light on a dark site can't have it.  The platform has seven themes, and some come with a dark variation.

## What a visitor sees

- **By default, nothing changes except that the page follows their system:** a dark system gets the dark style, a light one the light style, with no control needed.  This works with no script.
- **With script, a control** wherever the owner placed it (usually the foot): a group named `Color scheme` with three choices, `Light`, `Dark`, `System`.  The current one is checked.
- Choosing is immediate, with no reload, and is remembered in that browser for next time.  `System` goes back to following the device.
- Printing is always the light style.
- A theme with no dark variation: the block shows nothing at all, and the plugin does nothing.

## What the site owner sees

- Insert the **Color scheme** block.  It shows the control as visitors see it.
- **Settings**, **Color scheme**: one field, `Dark style`, a list of the active theme's style variations, default `Choose automatically`.  Beneath it: `Your theme's dark style: Evening.` or `Your theme has no dark style, so there's nothing to switch.`
- If the page has a sticky header or custom colors that don't change, they stay.  The plugin switches the theme's own variation, nothing more.

## Settings

| Setting | Default |
|---|---|
| Dark style | Choose automatically (the first variation whose page background is dark) |

## Data stored

- Option `sooo_color_scheme_dark`: a variation's slug, or `auto`.
- In the visitor's browser, `localStorage` key `sooo-scheme`: `light` or `dark`.  Written **only** when they press a control; `System` deletes it.  No cookie, nothing sent to the server.
- **Uninstall removes** the option.  The browser keys are left; they're one word each and harmless.

## How it's built

```
sooo-color-scheme/
  sooo-color-scheme.php        header, hooks                           ~35
  includes/variation.php       find the dark variation                 ~60
  includes/css.php             its CSS, scoped; wp_add_inline_style    ~60
  includes/settings.php        one select, status line                 ~40
  src/scheme/block.json, render.php   the three-way control (dynamic)  ~45
  src/head.js                  set the choice before first paint       ~15
  src/scheme/view.js           the control's behavior                  ~65
  src/scheme/style.css         the segmented control                   ~30
  uninstall.php, readme.txt
```

- **The CSS:** the dark variation's stylesheet is generated on the server from the theme's own variation files, scoped under two conditions: `@media (prefers-color-scheme: dark)` with `:root:not([data-sooo-scheme="light"])`, and `:root[data-sooo-scheme="dark"]` outside any media query.  Everything is inside `@media screen`.  It's added with `wp_add_inline_style()` to a handle our own stylesheet registers, so the page has no hard-coded `<style>`.  `color-scheme: light dark` is set on the root so scrollbars and form controls follow.
- **`head.js`:** enqueued in the head, not deferred, about 15 lines: read `sooo-scheme`; if it's `light` or `dark`, set `data-sooo-scheme` on `<html>`.  It exists to avoid a flash of the wrong style.  It runs only on sites where a dark style exists.
- **`view.js`:** a fieldset of three radio inputs, rendered with the `hidden` attribute, revealed on load.  A change sets or clears the attribute and the key.
- **No server involvement per visitor:** because there's no cookie, full-page caching is unaffected.  That's the reason it's `localStorage`.
- **Why a script:** the saved choice can only be read and acted on in the browser.  Without script, there's no control, and the system setting still works.

## Accessibility

- **1.4.3, 1.4.11:** the plugin can't make a theme's dark style pass; it can only refuse to offer one that fails.  The test suite runs axe-core in dark on each of the seven themes' example sites, and the setting page doesn't offer a dark style that fails; the readme lists any theme excluded and why.
- **4.1.2, 1.3.1:** a `fieldset` with a `legend`, `Color scheme`, and three radio inputs with visible labels `Light`, `Dark`, `System`.  Native keyboard behavior: Tab in, arrows move, no custom roles.
- **2.5.3:** visible labels are the names.
- **2.4.7, 1.4.11:** focus ring at 3:1 in both styles; the checked choice isn't shown by color alone (a filled indicator and bold text).
- **2.5.8:** each choice at least 24×24 px.
- **3.2.2:** choosing changes appearance, not context; no navigation, no submission.
- **2.3.3 / reduced motion:** no transition on the switch at all.
- **1.4.12, 1.4.10:** the control wraps at 320 px.

## Privacy and security

- **Reads:** the theme's variation files, the option, the visitor's own stored choice.  **Writes:** one key in the visitor's own browser, on their click.  **Sends:** nothing.
- It's a preference the visitor sets themselves, kept on their own device; the readme says what it is and when it's written.  Nothing is written until they choose.
- **Capability:** `edit_others_pages` for the setting; nothing for visitors.  Settings API nonce.
- **Input:** the setting must equal `auto` or the slug of an existing variation.  **Output:** the generated CSS comes only from the theme's own files, passed through `wp_strip_all_tags`; the stored value read by `head.js` is compared against `light`/`dark`, never inserted into markup.

## Acceptance tests

1. A theme with a dark variation, system set to dark, no stored choice: the page is dark, with no script.
2. The same, system light: the page is light.
3. Choose `Dark` on a light system: dark immediately, and still dark after a reload with no flash (screenshot the first paint).
4. Choose `Light` on a dark system: light.
5. `System`: removes the key from `localStorage`; the page follows the system again.
6. No cookie is set, and no request is made when a choice is pressed.
7. A stored value of `javascript:alert(1)` or anything but `light`/`dark` is ignored.
8. With script off, the control isn't in the accessibility tree and the system setting still works.
9. Keyboard: Tab reaches the group once; arrows change the choice; each has a ring in both styles.
10. A theme with no dark variation: no control rendered, no CSS added, no script loaded.
11. Print preview is light on a dark choice.
12. axe-core zero violations at 1280 and 390 in both styles on each of the supported themes that have one.
13. Contrast is measured on the hero's text and buttons in dark, over a white picture and a black one.
14. The page source contains no hard-coded `<style>` or `<script>` block from the plugin.
15. Uninstall removes the option.

## Out of scope

- Making a dark style for a theme that doesn't have one.
- Per-page or per-block schemes, scheduled schemes (dark after sunset).
- Custom colors and picking a third style.
- Syncing the choice between a visitor's devices; that would need an account.

## Open questions

1. **For xram:** which of the seven themes in the catalog have a dark variation?  If it's two or three, the switch is a feature of those themes only, and the guide should say so; if it's none, this plugin waits.
2. **Builder to verify first, before writing anything else:** how to get a theme variation's stylesheet, scoped, from PHP.  I believe `WP_Theme_JSON_Resolver::get_style_variations()` returns the variations and `WP_Theme_JSON::get_stylesheet()` can produce CSS, but I don't know that either is public, stable, or able to scope selectors.  If this doesn't hold, the fallback is mapping only the dark variation's *color palette* custom properties, which covers less but is simpler.
