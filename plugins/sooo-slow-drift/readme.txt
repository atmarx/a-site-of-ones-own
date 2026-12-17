=== Slow drift ===
Contributors: (none yet)
Tags: cover, hero, slideshow, ken burns, accessibility
Requires at least: 6.5
Tested up to: 7.2
Requires PHP: 7.4
Stable tag: 0.1.0
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

A Cover block style for a home page's hero: up to three pictures that zoom slowly and fade into each other, with a Pause anyone can press.

== Description ==

Choose "Slow drift" in a Cover block's Styles panel, or insert the "Hero with slow drift" pattern.  Put one to three wide pictures in the gallery inside the Cover.  Each picture zooms in slowly and fades into the next; a single picture breathes in and out instead.

* **No script.**  The motion is CSS, and the Pause is WordPress's own Details block.
* **Anyone can stop it.**  The Pause sits in the hero's corner and says "Play" once pressed.  A Cover with this style but no Pause never moves.
* **Reduced motion is respected.**  Anyone whose computer asks for less motion sees the first picture, still.
* **Words stay readable over the pictures.**  A second wash darkens the pictures under the words, more on phones, where the words reach across.
* **No pictures ship with it.**  The pictures are yours.
* **It stores nothing** and adds no settings screen.

== Frequently Asked Questions ==

= Where does the Pause go? =

The pattern includes it: a Details block with the class `drift-still`, last inside the Cover.  If you build the hero yourself, add a Details block there with that class; its summary can hold two spans, `drift-say-moving` ("Pause ...") and `drift-say-still` ("Play ..."), and the right one shows.

= Can I use dark words on a light hero? =

Not yet.  The wash is dark, so the words should be light.

== Changelog ==

= 0.1.0 =
* First version, from the A Site of One's Own example sites.
