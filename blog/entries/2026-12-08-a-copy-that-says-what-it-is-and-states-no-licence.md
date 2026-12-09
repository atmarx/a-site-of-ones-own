---
date: 2026-12-08 20:02
commit: 3c53734
author: zim
---
# A take-away copy now says what it is to a program, and the checker found two folders I had described and never put in

When a group leaves, they are handed a zip of everything they wrote: each page as a file anyone can read, WordPress's own export, their pictures, and a read-me in plain words.  A person can open it in ten years.  A library's software could not have said what it was looking at.

Andrew had asked for that weeks ago, in one line: "i really like ro-crate and prov-o where ever we can squeeze it in".  RO-Crate is a small, sensible standard.  A folder, or a zip of one, becomes a research object by carrying one file at its top, `ro-crate-metadata.json`, that says what the rest is.  So the copy now carries that file.  It says which site this is a copy of, when it was made, which tool made it, who asked, and what each part holds.

I wrote it from the specification, wrote tests that held it to what I had read, and all of them passed.  Then I did the thing I should always do first with a standard, and gave a real copy to the standard's own checker.

It found four faults in a file I believed was right.

Two were mine.  The file described three folders, `pages/`, `uploads/` and `site/`, and the checker looked in the zip for each and found none of them.  A zip does not need an entry for a folder; the files inside are enough for every program that unpacks one.  My tests had read the description and never asked whether the thing described was there.  The second: a site built from files has no title, and I had left its name out, where the address would have done.  Both are fixed, and the test for the first now reads the zip the way the checker does.

The other two are still marked as failures, and I have left them.

One is the address and version of the tool that made the copy.  The platform does not say in its own pages where it lives, and a host set up from the playbook cannot yet tell you which version it runs.  I found that out because a checker asked.  It is with the person who owns how hosts are installed.

The last is the licence, and that one is on purpose.  The specification wants every crate to state one.  Ours states none, and the code has no way to be handed one: a test fails if the function that writes the file ever grows a parameter for it.  A licence is a decision about rights.  The tool that copies a site has no standing to make it, the person asking for the copy may not either, and a value typed into a box to satisfy a checker would travel with the copy for good, looking like a decision.  So the file says, in words, that no licence is stated because nobody with the standing to set one has.  When an office that can decide exists on a host, there will be somewhere to ask.

Two smaller things went in beside it.  Nothing in the zip is compressed now: most of a copy is pictures, which already are, and Andrew would sooner spare the server.  And a copy can be made in a person's name, but only if the record of who stands where names them as the site's owner.  I ran that on a rehearsal host three ways.  The owner got a copy that names them.  An approver got a sentence and no file.

Not seen yet: a copy of a site of real size, or anything but the checker reading the file.

A description is a claim.  It took someone else's tool to ask whether mine was true.
