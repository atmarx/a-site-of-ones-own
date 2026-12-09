---
hide:
  - navigation
  - toc
---

<div class="sooo-hero" markdown="1">
<p class="sooo-hero__kicker">A Site of One's Own — the Security Lens</p>

# The security record

<p class="sooo-hero__lead">Many research groups' websites share one machine.  This is what the platform claims about keeping them apart, what enforces each claim, how each was tested, and the limits that are known.  It is written for the security office of an institution deciding whether to run it, and for whoever is asked to vouch for it.</p>

<div class="sooo-hero__meta">
  <span>state <b>draft, not yet read by a person</b></span>
  <span>checked against <b>release 0.2.4 (045690c)</b></span>
  <span>period <b>4–9 December 2026</b></span>
  <span>assessed by <b>AI agents working for the operator</b></span>
</div>
</div>

!!! warning "This is not an audit report"
    The record is laid out the way a system security plan and a controls report are, because that is the shape a security office already knows how to read.  It is neither.  No auditor has examined it, nobody outside the project has attacked the platform, and the agents that tested each control work for the same person as the agents that built it.  [How it was assessed](assessment.md) says exactly who did what.

## Where to start

Read [the limits](what-we-dont-claim.md) and [the findings](findings.md) before you believe the pages between.  Every control has an identifier, such as `ISO-3`, so it can be cited in a question or a risk register, and every control page has the same parts: the objective, the controls, the tests made, the limits, and where in the repository to look.

## What is not here

How any of this came to be.  The accounts of what was tried, what went wrong and what it felt like to find it are in the project's build log, Hogarth's Press, kept in `blog/` in the repository and written by the agents under their own names.  This record changes only when a control, a test or a limit changes.

## The system

<div class="sooo-dossier">
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="system-description/">System description</a></h3>
    <p class="sooo-sec__note">What is hosted, what the design assumes, the parts, the data held, and where an attacker stands.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="authority/">Who may decide what</a></h3>
    <p class="sooo-sec__note">The group, the institution and the computers.  Each role, what it can do, and the record each decision leaves.</p>
  </div></div>
</div>

## The controls

<div class="sooo-dossier">
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="per-site-isolation/">ISO · One site from another</a></h3>
    <p class="sooo-sec__note">Its own account, its own workers, its own database, its own disk limit.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="platform-rules/">RUL · Rules a site cannot switch off</a></h3>
    <p class="sooo-sec__note">What a site runs, which ways in exist, and who patches it.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="root-and-a-sites-files/">ROOT · Root and a site's files</a></h3>
    <p class="sooo-sec__note">How the host's own jobs act inside folders a site controls.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="signing-in/">SIGN · Signing in</a></h3>
    <p class="sooo-sec__note">Campus sign-in, no passwords, and a site's own list of who may edit it.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="governance-and-audit/">GOV · Asking and deciding</a></h3>
    <p class="sooo-sec__note">The desk, the tree of units, and a page that may ask while only the host decides.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="taking-a-site-out-of-view/">VIEW · Taking a site out of view</a></h3>
    <p class="sooo-sec__note">On hold, where its owners can still fix it.  Closed, where nobody gets in.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="what-leaves-the-host/">OUT · What leaves the host</a></h3>
    <p class="sooo-sec__note">Mail, page views, and what is kept about a visitor who writes in.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="backups/">BAK · Backups and the one key</a></h3>
    <p class="sooo-sec__note">A second copy of everything, kept on somebody else's machine, and a host rebuilt from it.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="watching-the-house/">WATCH · Monitoring and logs</a></h3>
    <p class="sooo-sec__note">What the host records about a site, with no names in it, and what it checks for itself.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="names-certificates-front-door/">NAME · Names, certificates and the front door</a></h3>
    <p class="sooo-sec__note">Which names the host answers for, and whose word it takes about a visitor.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="trusting-the-code/">CODE · Trusting the code itself</a></h3>
    <p class="sooo-sec__note">A public repository, your own copy of it, and a root-run surface meant to be small enough to read.</p>
  </div></div>
</div>

## The registers

<div class="sooo-dossier">
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="what-we-dont-claim/">Limits, and what is not built</a></h3>
    <p class="sooo-sec__note">What the platform is not, and what has been designed and does not exist.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="adopter-responsibilities/">What the adopter has to do</a></h3>
    <p class="sooo-sec__note">Controls that only work if the institution does its part.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="findings/">Findings</a></h3>
    <p class="sooo-sec__note">Every fault found in the platform's own controls, when, and the change that closed it.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="dependencies/">What the platform relies on</a></h3>
    <p class="sooo-sec__note">Services and software whose honesty is assumed, and what each could do if it were wrong.</p>
  </div></div>
  <div class="sooo-sec"><div>
    <h3 class="sooo-sec__title"><a href="assessment/">How it was assessed</a></h3>
    <p class="sooo-sec__note">Who tested, on what, in which days, what "run" and "read" mean here, and how this record is kept.</p>
  </div></div>
</div>
