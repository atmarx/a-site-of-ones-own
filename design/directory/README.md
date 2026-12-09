# The directory of sites, drawn

`index.html` is the drawing for the page `build-directory` makes: every launched site on a host, departments under their colleges.  It is one file with its styles inside it, no script, and nothing fetched from anywhere.  Open it in a browser.

The colleges, the one-line descriptions and the people named in it are stand-ins.  On a host the tree of units is the host's own, a site's line is the one its group wrote, and the name is the one the host holds for the site's owner.

## What is on the page

- **A band** in the institution's colour, running to a deeper shade of it: the institution's logo if the host has one, the page's name, its one line, and a count.  Under it, one short capital label per college with the number of sites in it; each jumps to its college.
- **A college** is a section with a ruled heading.  **A department** is a small capital label with its sites beside it, and above them on a narrow screen.
- **A site is a card:** its name, its line, and a hairline over `PI: <name>` at the foot.  The whole card is the link.  The card carries no stripe of colour; colour comes to it when it is pointed at or focused.
- **The foot** has the way to the guide and a switch: System, Light, Dark.

## The two settings it takes

Both are the institution's to give, and neither is in this folder.

- **The colour:** one custom property, `--colour`, with `--colour-deep` at half of each of its channels.  It is the same setting the guide's design takes, and it must hold white words (4.5 to 1), as there.  With none given it is the gentle blue here.
- **The logo:** an `<img class="crest" alt="" width="76">` before the name.  With none set nothing is drawn; the comment in `index.html` marks the place.

## The switch has no script, and what that costs

The three choices are radio buttons, and the stylesheet reads them with `:has()`.  The page stays a page with no script on it.  The cost is that **the choice is not remembered**: it lasts until the page is loaded again, and a college's own page starts from System.  Remembering it takes a few lines of script and a place in the browser to keep it.  A browser without `:has()` is shown no switch and follows the system, as before.

## Where the host keeps pictures

The drawing above is the whole page on a host that keeps no pictures of its sites, which is how a host starts.  Where it does keep them, the card does not change.  A fuller card comes up over it on hover or keyboard focus: the picture, the name, the line, the PI and the site's address.  Its styles are in `index.html` under `.peek`; the markup goes inside the card's link, after the PI:

```html
<span class="peek" aria-hidden="true">
  <img src="…" alt="" width="640" height="400" loading="lazy" decoding="async">
  <span class="name">…</span><span class="line">…</span><span class="pi">PI: …</span><span class="host">…</span>
</span>
```

- It is hidden from a screen reader because it repeats the card it sits on.
- It appears only where there is a pointer that can hover, so a phone never shows it; a tap goes to the site.
- A site with no usable picture gets `<span class="tile">` with its own name in the picture's place.

## A card with something missing

- **No line:** the name stands alone over the hairline.
- **No PI known:** no hairline and no line under it.  Nothing is printed in its place, and an address is never printed as a name.
- **A site placed straight under a college:** it comes first in its college, with no department label beside it.

## Seen, and not

Seen as a file in one browser at 1280 and 390 wide, light and dark, with the switch worked both ways and the fuller card raised by pointer and by keyboard.  Not seen as built by `build-directory`, on a host, in a second browser, or with a screen reader.
