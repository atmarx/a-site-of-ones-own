# sooo-email-shield: the email shield

**In one line:** email addresses in a page's content are written out as character codes, so the simplest harvesters miss them.  People see, click and hear them as ever.  No script.

| | |
|---|---|
| Slug | `sooo-email-shield` |
| Size | About 110 lines of PHP |
| Script | None |

## Problem

A group's Contact and People pages carry real addresses, and the simplest scrapers read a page's text for anything shaped like `name@example.edu`.  Within months the group's mailbox gets junk.  The usual cures break things: JavaScript decoders show nothing to anyone without script, images of addresses fail every screen reader, and "name at example dot edu" can't be clicked.

## What a visitor sees

Nothing different.  Every address reads as an address, clicks to open a mail program, and a screen reader says it as it says any address.  The browser decodes the codes before it shows, speaks or links anything.

## What the site owner sees

Nothing.  There's no setting and no screen.  The readme states what it does and doesn't.

## Settings

None.  Shielding every page costs nothing and a setting would only be a way to forget a page.  A developer filter, `sooo_email_shield_enabled`, defaults to true.

## Data stored

None.  **Uninstall:** nothing to remove.  Saved content is never changed; the codes exist only in the output.

## How it's built

```
sooo-email-shield/
  sooo-email-shield.php        header, hooks                     ~30
  includes/shield.php          the filter, two patterns          ~70
  uninstall.php (empty note), readme.txt
```

- **Hooks:** `the_content` (late, after blocks and shortcodes have printed their output) and `render_block_core/template-part`, so an address in the footer is covered once, as a whole.  Not applied in the editor.
- **What changes:** an address in running text, and the address in a `mailto:` link's `href`.  WordPress's own `antispambot()` turns each character into a numeric or hexadecimal entity at random.  The `mailto:` word is left in the clear; the address after it is encoded.
- **What isn't touched:** anything inside `script`, `style`, `textarea`, `code` or `pre`; attribute values other than a mailto `href`; text already encoded; the REST response's `raw` content.
- **How:** the output is split into tags and text; the shield works only on text and on `href`s.  Not one regex over the whole page.  Cheap early exit if the string has no `@`.

## Accessibility

- **1.1.1, 1.3.1, 4.1.2:** the accessibility tree is made from the decoded page, so a link's name, role and the text read the same as without the shield.  The test proves it.
- **2.4.4:** a link's words aren't altered.
- **1.4.1:** link styling untouched.
- It uses no images of text, no CSS tricks that reverse text, no `aria-hidden` games: those are the methods that break assistive technology, and they're excluded on purpose.

## Privacy and security

- **Reads and writes:** each page's HTML on its way out.  **Sends:** nothing.
- **Capability:** none; visitors need nothing, and the plugin takes no input.
- **Escaping:** it only turns characters of an address into entities; `esc_attr`/`esc_html` rules for the page are unaffected.  Each address is validated with `is_email()` before it's encoded, so a stray `@` in text isn't touched.
- **The honest limit, in the readme:** entity codes stop the simplest harvesters, the ones that read the raw page source for patterns.  A harvester that decodes entities, or loads the page like a browser, still finds the address.  This lowers the volume; it doesn't promise silence.  For full protection, use a contact form, which is why the platform offers one.

## Acceptance tests

1. A page whose content has `mailto:` link and bare address: the raw HTTP response contains neither `name@example.edu` nor the string `example.edu` in a recognizable address pattern.
2. In a browser, the link's `href` property is exactly `mailto:name@example.edu`; its `textContent` is the address.
3. The accessibility tree reports the same link name and text as on a page with the plugin off (Playwright `accessibility.snapshot` or `toMatchAriaSnapshot`).
4. Clicking the link attempts the mailto navigation (assert the `href`, and that the click isn't intercepted).
5. An address inside `<code>` or `<pre>` is left alone.
6. A footer address in a template part is shielded; the address in the people block's output (Labmates) is shielded.
7. `sooo@` alone, `a@b` and `foo@@bar` aren't changed, and nothing is turned into broken markup.
8. A second pass over already shielded text changes nothing.
9. The saved `post_content`, and the REST `raw` field, still contain the plain address.
10. `sooo_email_shield_enabled` returning false turns it all off.
11. A page with no `@` costs no more than a string search (profile it).
12. axe-core zero violations; Plugin Check clean.

## Out of scope

- A contact form (the platform's job, not this plugin's).
- Hiding addresses in images, PDFs, metadata, or the RSS feed's raw item.
- JavaScript decoding.  Excluded by design: it fails visitors with no script and adds a script to read.

## Open questions

1. **For xram:** is a protection that stops only simple harvesters worth shipping?  I think yes, because it's free and invisible, but the readme must say its limit in plain words, and the guide page that explains it shouldn't promise more.
2. **Builder to verify:** that `antispambot()`'s random choice per call is acceptable with full-page caching (the cached page keeps one encoding, which is fine), and that it encodes cleanly for non-ASCII local parts; if not, a small encoder of our own replaces it.
