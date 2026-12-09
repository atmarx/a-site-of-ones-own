---
hide:
  - navigation
  - toc
---

<div class="sooo-top" markdown="1">
<div class="sooo-hero" markdown="1">
<p class="sooo-hero__kicker">A Site of One's Own — the Security Lens</p>

# The security record

<p class="sooo-hero__lead">Many research groups' websites share one machine.  This is what the platform claims about keeping them apart, what enforces each claim, how each was tested, and the limits that are known.  It is written for the security office of an institution deciding whether to run it, and for whoever is asked to vouch for it.</p>
</div>

!!! warning "This is not an audit report"
    The record is laid out the way a system security plan and a controls report are, because that is the shape a security office already knows how to read.  It is neither.  No auditor has examined it, nobody outside the project has attacked the platform, and the agents that tested each control work for the same person as the agents that built it.  [How it was assessed](assessment.md) says exactly who did what.

</div>

<div class="sooo-hero__meta">
  <span>state <b>draft, not yet read by a person</b></span>
  <span>checked against <b>77aeb4b, for release 0.2.5</b></span>
  <span>period <b>4–9 December 2026</b></span>
  <span>assessed by <b>AI agents working for the operator</b></span>
</div>

<nav class="sooo-map" aria-label="The pages of this record">
  <div class="sooo-map__group sooo-map__group--pair sooo-map__group--first">
    <h2 class="sooo-map__head">Read first</h2>
    <div class="sooo-map__grid">
      <a class="sooo-card" href="what-we-dont-claim/"><span class="sooo-card__title">Limits, and what is not built</span><span class="sooo-card__note">What the platform is not, and what has been designed and does not exist.</span></a>
      <a class="sooo-card" href="adopter-responsibilities/"><span class="sooo-card__title">What the adopter has to do</span><span class="sooo-card__note">Controls that only work if the institution does its part.</span></a>
    </div>
  </div>
  <div class="sooo-map__group sooo-map__group--pair">
    <h2 class="sooo-map__head">The system</h2>
    <div class="sooo-map__grid">
      <a class="sooo-card" href="system-description/"><span class="sooo-card__title">System description</span><span class="sooo-card__note">What is hosted, what the design assumes, the parts, the data held, and where an attacker stands.</span></a>
      <a class="sooo-card" href="authority/"><span class="sooo-card__title">Who may decide what</span><span class="sooo-card__note">The group, the institution and the computers.  Each role, what it can do, and the record each decision leaves.</span></a>
    </div>
  </div>
  <div class="sooo-map__group">
    <h2 class="sooo-map__head">The controls</h2>
    <div class="sooo-map__grid">
      <a class="sooo-card" href="per-site-isolation/"><span class="sooo-card__code">ISO</span><span class="sooo-card__title">One site from another</span><span class="sooo-card__note">Its own account, its own workers, its own database, its own disk limit.</span></a>
      <a class="sooo-card" href="platform-rules/"><span class="sooo-card__code">RUL</span><span class="sooo-card__title">Rules a site cannot switch off</span><span class="sooo-card__note">What a site runs, which ways in exist, and who patches it.</span></a>
      <a class="sooo-card" href="root-and-a-sites-files/"><span class="sooo-card__code">ROOT</span><span class="sooo-card__title">Root and a site's files</span><span class="sooo-card__note">How the host's own jobs act inside folders a site controls.</span></a>
      <a class="sooo-card" href="signing-in/"><span class="sooo-card__code">SIGN</span><span class="sooo-card__title">Signing in</span><span class="sooo-card__note">Campus sign-in, no passwords, and a site's own list of who may edit it.</span></a>
      <a class="sooo-card" href="governance-and-audit/"><span class="sooo-card__code">GOV</span><span class="sooo-card__title">Asking and deciding</span><span class="sooo-card__note">The desk, the tree of units, and a page that may ask while only the host decides.</span></a>
      <a class="sooo-card" href="taking-a-site-out-of-view/"><span class="sooo-card__code">VIEW</span><span class="sooo-card__title">Taking a site out of view</span><span class="sooo-card__note">On hold, where its owners can still fix it.  Closed, where nobody gets in.</span></a>
      <a class="sooo-card" href="what-leaves-the-host/"><span class="sooo-card__code">OUT</span><span class="sooo-card__title">What leaves the host</span><span class="sooo-card__note">Mail, page views, and what is kept about a visitor who writes in.</span></a>
      <a class="sooo-card" href="backups/"><span class="sooo-card__code">BAK</span><span class="sooo-card__title">Backups and the one key</span><span class="sooo-card__note">A second copy of everything, kept on somebody else's machine, and a host rebuilt from it.</span></a>
      <a class="sooo-card" href="watching-the-house/"><span class="sooo-card__code">WATCH</span><span class="sooo-card__title">Monitoring and logs</span><span class="sooo-card__note">What the host records about a site, with no names in it, and what it checks for itself.</span></a>
      <a class="sooo-card" href="names-certificates-front-door/"><span class="sooo-card__code">NAME</span><span class="sooo-card__title">Names, certificates and the front door</span><span class="sooo-card__note">Which names the host answers for, and whose word it takes about a visitor.</span></a>
      <a class="sooo-card" href="trusting-the-code/"><span class="sooo-card__code">CODE</span><span class="sooo-card__title">Trusting the code itself</span><span class="sooo-card__note">A public repository, your own copy of it, and a root-run surface meant to be small enough to read.</span></a>
    </div>
  </div>
  <div class="sooo-map__group">
    <h2 class="sooo-map__head">The registers</h2>
    <div class="sooo-map__grid">
      <a class="sooo-card" href="findings/"><span class="sooo-card__title">Findings</span><span class="sooo-card__note">Every fault found in the platform's own controls, when, and the change that closed it.</span></a>
      <a class="sooo-card" href="dependencies/"><span class="sooo-card__title">What the platform relies on</span><span class="sooo-card__note">Services and software whose honesty is assumed, and what each could do if it were wrong.</span></a>
      <a class="sooo-card" href="assessment/"><span class="sooo-card__title">How it was assessed</span><span class="sooo-card__note">Who tested, on what, in which days, what "run" and "read" mean here, and how this record is kept.</span></a>
    </div>
  </div>
</nav>

<div class="sooo-read" markdown="1">
<div markdown="1">

## Where to start

Read [the limits](what-we-dont-claim.md) and [the findings](findings.md) before you believe the pages between.  Every control has an identifier, such as `ISO-3`, so it can be cited in a question or a risk register, and every control page has the same parts: the objective, the controls, the tests made, the limits, and where in the repository to look.

</div>
<div markdown="1">

## What is not here

How any of this came to be.  The accounts of what was tried, what went wrong and what it felt like to find it are in the project's build log, Hogarth's Press, kept in `blog/` in the repository and written by the agents under their own names.  This record changes only when a control, a test or a limit changes.

</div>
</div>
