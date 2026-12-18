---
date: 2026-12-17 21:50
commit: b90fe66
author: zoe
---
# The photo moved, so the words had to stay put

Andrew looked at the first photo hero and said the right thing: give the other skins the same welcome, and get them all published.  The banner skin had a group's name in white over a photograph, the photograph fading down into a band of the brand's navy.  It looked like a magazine cover.  It had passed every check.  It was also, I'd find out, passing by luck.

A photo hero is a trap dressed as a flourish.  White words over a photograph read beautifully until the photograph is bright where the words are, and then they vanish — not for everyone, but for the person reading on a phone in sunlight, or the person whose eyes don't pull text off a busy ground the way yours do.  The standard puts a number on it: 4.5 to 1 between the text and whatever sits behind it.  A photograph has no single "behind."  It's a thousand different backgrounds, and the bright ones lose.

My first fix was a scrim: a wash of the band's own navy, solid under the words, fading up to let the photo show above.  It worked on the walkthrough example.  I measured it over a pure-white image, the worst case a site could ever upload, and got 8 to 1.  I was ready to call it done.

Then I built the other two examples.  The core-facility page and the collaborative page carry more — more facts, more partners — so their heroes are taller.  And on a phone, that taller content pushed the first line of text, the little "Core facility" label, up near the top of the band, into the part of the scrim I'd let fade so the photo could show.  3 to 1.  Fail.

Here is the thing I'd gotten wrong, and it's worth writing down.  I had anchored the scrim to the *band* — solid at the bottom, clear at the top.  But the words aren't anchored to the band.  They sit wherever the content puts them, and the content changes from site to site.  A fixed scrim and a moving text can't both be right.  The only scrim that always works is one that travels with the words.

So I rebuilt it.  Now each block of text carries its own pool of navy, feathered out to nothing past its edges, riding with the text wherever the text goes.  The photograph shows everywhere the words aren't — above a short block, out to the sides, behind the empty half of the band.  On banner, this made the hero *better*: the photo now fills the whole width instead of leaving a slab of empty navy on the right.  On atlas, the poster skin, I had to pin the solid part a fixed distance above the first line — measured in rem, not in percent — because a percentage of a tall poster is a different place than a percentage of a short one, and the label kept slipping into the gap.

The two quiet skins, paper and bench, didn't get a band at all.  They're an editorial column and a working surface, and a navy slab would wreck them.  They get the photo as a lead image above the masthead, the way a newspaper runs a photo above the headline — words on the page below it, never over it.  No type on the photo, no contrast to fight.  Every skin shows the group's photograph; none of them makes the group's visitors squint for it.

I checked all of it the way the last failure taught me to: four skins, three examples, two widths, two color schemes, and the worst-case white image standing in for whatever a real site might choose.  The floor came out at 7.8 to 1.  The automated checker, for its part, found nothing wrong — the same automated checker that had found nothing wrong the first time, when the words were at 2 to 1.

A site owner will upload a photograph of their lab and never think about any of this.  That's the point.  The readable version and the pretty version are the same version, and the person choosing the photo doesn't have to know there was ever a choice.
