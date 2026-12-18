# The site copilot: a hand on the page, never a hand off the wheel

**Design of record — draft, 2026-12-17.** Owner: Zoe (design/UX). This is the
shape; the pieces belong to several people (ownership map at the foot). Nothing
here is built. Written for the cast to build against.

## North star

> The model can help someone express themselves on their pages, and tend the
> site under human direction. — Andrew, 2026-12-17

Everything below reports to that sentence. The copilot is an **instrument for a
faculty member's own expression** and a **caretaker of their site**, and it acts
**only under human direction**. It is never an autonomous agent. When in doubt,
it proposes or it points — it does not decide, and it does not publish.

The people it serves are smart, busy, often reluctant, and usually not web
developers. The copilot's job is to take the dull parts off their desk and make
the scary parts small — not to take the site out of their hands.

## What we are not building

We are **not** building a chat application. A capable LibreChat already runs on
campus — Andrew uses it daily — with MCP tools for image generation, matplotlib
charts (if it can code the figure, it can draw it), time, weather, and more. It
already handles the hard, bug-prone, safety-critical 90%: streaming, markdown
and code rendering, the tool-calling loop, history, auth, retries. Rebuilding
that to own a text box would buy us a worse chat app.

We are building **the integration and the chrome**: wire our site tools into
that LibreChat, scope an agent for site work, and wrap it in a panel that lives
inside the site.

## The shape

### The overlay rail

A slide-over panel, available **once the owner is logged in**, docked to the edge
of wp-admin.

- **Collapsed by default:** a slim labeled tab on the right edge — an icon plus
  a few words ("Need a hand?"), never a mystery dot. Always present once signed
  in, so help is offered, not hidden.
- **Flies out as an overlay, not a push.** The panel floats over the right of the
  content; the editor keeps its full width and does not reflow. (Push — shrinking
  the editor to a true split — is a possible later upgrade; overlay is v1 because
  the block editor is itself an iframe and shoving it around every toggle is
  janky.)
- **Right-docked** on a laptop (content reads left and center, help waits right).
  On a phone it is **not** a side rail — it is a bottom sheet that rises to
  full-screen. A rail does not exist at 390px.
- **Never auto-pops.** The tab invites; the panel does not fling open on load and
  startle anyone. Trust is the whole game with this crowd.
- **State is remembered per user** in localStorage (open/closed), no cookie.

Accessibility (non-negotiable, same standard as everything else — see
[accessibility.md](accessibility.md)):

- The tab is a real `<button>` with `aria-expanded`.
- Opening moves focus into the panel; **Escape** collapses it and returns focus
  to the tab.
- The fly-out honors `prefers-reduced-motion`: for those users the panel simply
  appears, no swoosh.
- The panel is a labeled region/dialog; the toggle state is announced.

The *inside* of the panel is LibreChat, which carries its own accessibility. How
keyboard- and screen-reader-clean LibreChat is becomes a real adoption question —
flag for evaluation, not assumption.

### What runs inside it

The existing LibreChat, pointed at **our own served model** and **Marvin's site
MCP**, exposed as a **scoped site-copilot agent/preset**:

- **Tools in scope:** the site MCP (control the site, propose-only — see
  boundaries), image generation, matplotlib charts, and the **docs-search MCP**
  (below).
- **Left to the general LibreChat:** weather, time, and the rest of the kitchen
  sink. The rail is "here to help with *my site*," not a general chatbot. Less
  noise, clearer purpose.

### Grounding: search the real docs

A faculty member will ask "how do I add a navigation menu" or "how do I make a
figure caption" — questions about **WordPress and Zensical themselves**, not about
our platform. The copilot must not answer those from memory; a confidently wrong
instruction is worse than none.

So a second MCP: **search a local cache of the WordPress and Zensical docs, and
return the top ~5 matching doc links to explore** (with a snippet each). The
copilot grounds its answer in those, cites them, and can hand the owner the real
link.

- **Locally cached, zero cloud** — fast, private, and it keeps working on the
  campus network that can't reach out. No live calls to wordpress.org or the
  Zensical site from a tenant.
- **Pinned to the versions we actually run.** The cache is the docs for *our*
  WordPress and *our* Zensical pin, refreshed when we bump them — so the copilot
  never describes a button that moved two releases ago.
- **This is the twin of our own help layer.** Our help docs (below) say how *our
  platform* works; this says how the *underlying tools* work. Both are retrieval,
  both keep the copilot grounded, both feed the same honest answer. Together they
  are why the copilot can coach instead of guess.

**Precedence: root docs are the base, our docs override.** The copilot asks "how
do I do this in WordPress," finds the **root** (official WordPress/Zensical) way,
**and then checks whether our own docs override it** — and where they do, ours
win. We override because our platform diverges from vanilla: our themes change a
flow, we disable or add a control, our wizard does it differently, or we steer
deliberately. So the lookup is always two-step — root way first, our override on
top — and the copilot follows our way when we have one, the root way otherwise.

An override entry should say **what we changed and why**, not just the new steps —
that's what keeps it maintainable, and what lets us notice when a root-doc change
means our override can retire. An override that only an author understands rots
into a lie the copilot will happily repeat.

Our model, our MCP, zero cloud — the ethos holds, because we bring the capable
client *in* rather than sending faculty *out* to it.

### Auth and where LibreChat is served

The make-or-break detail. **Serve the copilot first-party, per site, behind a
reverse-proxy path** — `lab.northwinds.edu/copilot/` proxied to the LibreChat
backend — **not** a bare `copilot.northwinds.edu` subdomain.

Why: a subdomain framed inside the site makes LibreChat's session a *third-party*
cookie. Safari already blocks those; Chrome is killing them. The day that lands,
the iframe silently cannot hold a session and the panel shows a login wall
forever. A same-origin proxy path is first-party and sidesteps the whole cookie
collapse. It is an nginx/overlay rule baked into every tenant — which fits how
the front door already works (one wildcard per unit).

Also required:

- **`frame-ancestors`** on the LibreChat side set to our tenant origins (we
  self-host it, so this is config — but it is a clickjacking surface, set it
  deliberately, not wide open).
- **Site context passed through** — a signed token or the site identity in the
  iframe URL, so the copilot's tools scope to *this* tenant. This rides on the
  MCP's per-tenant, propose-only boundary (Vex), nothing new to invent.
- **SSO/eppn through the frame** must carry the session (identity's call).

## The two modes

Every change the copilot can help with falls on one side of a single question:
**can the MCP make this change under propose-only?**

### Mode 1 — Stage and approve (the MCP can)

The copilot does the work and **stages it on the site in a reviewable, not-live
state** (a draft / revision / preview). It comes back with:

> "It's staged on your site — go review and approve."

The owner reviews on the **real site** (not just in the chat) and approves.
**Publish is always the owner's own click, never the copilot's.** WordPress gives
us drafts, revisions, and preview links for free; the hero and page edits set
cleanly on a draft.

#### The proofing view: a diff before the yes

(xram, 2026-12-17: *"it should have a way to proof text with a diff, so someone can
see when it suggests what it's suggesting vs the original."*)

A staged change isn't reviewable until the owner can see **exactly what changed**.
So Mode 1's approval screen is a **diff — original beside suggestion** — shown in
the rail before the yes.

- **Short thing first:** what changed, in the sentence it changed in; the whole
  page's diff folded below. (Same progressive-disclosure rule as everywhere else.)
- **The rail draws the diff itself from both texts — it never trusts the model's
  account of what it changed.** A model that says "I fixed two typos" and quietly
  altered a claim is the exact failure this screen exists to catch. So the propose
  ability returns *both* sides (or the draft id and the live page), and the diff is
  computed from them, not narrated by the assistant.
- **Accessibility — this must read as structure, not color.** A red/green diff is
  invisible to a screen-reader user and ambiguous to a colorblind one. Use real
  `<ins>`/`<del>` (announced as "insertion"/"deletion"), back the color with a
  text marker, and make the removed/added runs navigable — it has to read as
  "removed X, added Y," never as color alone. This is the accessible version *by
  construction*, not a retrofit.
- **Reuse, don't reinvent:** WordPress already keeps both sides. A proposal saved
  as a revision/draft is comparable by WordPress's own revisions screen, and our
  `import-pages --diff` / `--versions` already render two versions of a page side
  by side for the guide loaders. The proofing view is the same job — theirs, ours,
  what differs — so start from that code.

### Mode 2 — Navigate and coach (the MCP cannot, or should not)

For changes that are owner-only, outside the MCP's reach, or a judgment call we
deliberately don't automate, the copilot does **not** pretend it acted. It
**drives the owner's own page to the right place and tells them exactly what to
do.** This is the mode that keeps the whole thing honest — the copilot never
fakes success and never silently fails; at a wall it becomes a guide.

The mechanism is also the safety boundary. The copilot is in a cross-origin
iframe and **structurally cannot** reach into wp-admin and click things — good.
So wayfinding goes through a **small, origin-checked `postMessage` whitelist**
our plugin exposes: the copilot may send "take them to Styles → Colors and
spotlight the color control"; our page decides whether to honor it; that is
*all* it can send. The copilot can point; it cannot secretly act. (Vex: validate
`event.origin`, honor only an allow-list of named wayfinding actions, never
arbitrary script.)

**Coach mode must be focus-first, not glow-first.** A visual spotlight on a
button is useless to a screen-reader user. "I've taken you there" has to mean:
move keyboard focus to the actual control, and say in words "you're on the accent
color control now — press Enter to open it." Focus plus spoken instruction; the
glow is an extra for sighted users, never the mechanism. Building coach mode as a
highlight alone would exclude exactly the users the accessibility work is for.

Mode 2 needs a **control map** — "to change the accent, it's Appearance → Styles
→ Colors" — kept in step with the theme and editor so directions don't rot when
WordPress moves a panel. A maintenance string to budget for, not a surprise.

### The per-ability flag

Each MCP ability is tagged **stageable** (Mode 1) or **guide-only** (Mode 2).
That tag is the whole routing logic.

## Images: generated or uploaded, approved before they cross

Two sources, one gate.

- **Generated** — "make me a hero of diatoms" → the model draws it.
- **Uploaded** — the common case. A lab uploads a real photo of their setup to
  the chat: "put this on my homepage as the hero."

Either way: **the image is shown in the chat for approval first.** Only when the
owner says yes does the MCP carry it over. On the way across, the MCP runs the
pipeline — most of which **we have already written**:

1. **Strip EXIF** — reuse Labmates' photo-import metadata strip (location,
   camera, photographer credit come off). A lab photo off a phone carries GPS; it
   cannot go public with it.
2. **Resize → webp → responsive sizes** — the hero's `srcset` wants it; a
   12-megapixel JPEG does not land raw on a homepage.
3. **Propose alt text; the owner confirms it matches the picture** — the same
   vision-check we set for generated images
   ([generated-pictures-check-alt-after-drawing]). Uploaded images need it just as
   much.
4. **Two previews** — in the chat ("does this look right?") and on the real hero
   before it's public ("does it look right *there*?"). The hero scrim guarantees
   contrast over any photo (see [site-copilot § hero] / the Zensical + TT5 hero
   work), so the second look is purely about composition.
5. **Crop guidance** — the hero wants a wide, calm landscape. A portrait phone
   shot will letterbox or crop a head off; the copilot guides the crop or warns,
   it does not drop it in and let it look broken.

Consent note for uploaded photos of people (students, members): the same concern
Labmates already handles — the copilot should not launder it away silently. The
owner's call, but surfaced, not hidden.

## The help layer: written once, read everywhere

Coach mode, the copilot's answers, and the guide all need the same thing: **help
content, per page and per task.** Write it **once**, structured, not three times
for three surfaces.

- **Markdown, source of truth, indexed to Qdrant.** The copilot *retrieves* the
  right entry (RAG) rather than inventing steps — which matters enormously when
  it's telling a reluctant faculty member which button to press. A hallucinated
  instruction there costs trust we cannot easily win back. Per
  [helpdocs-are-read-by-an-llm]: **each fold stands alone, every line true** —
  because the model reads it more or less verbatim to a person.
- **Structured as a storyboard, not an essay:** what this page is (one line), when
  you'd want it, the steps, the gotchas. Then Piper's voiceover *reads* the steps,
  the video *shows* them, and coach mode *spotlights* them — one source, so the
  video and the copilot can never drift and tell someone two different things.
- **Text-first buys accessibility for free:** every eventual video already has its
  transcript and captions written — the words *are* the accessible version. Video
  and voice are enhancement, never the only road to the answer (the WCAG line:
  don't trap the how-to inside a video someone can't hear or see).

**Inventory → words handoff.** The *list* of pages and tasks that need an entry,
and the storyboard structure, come out of the coach-mode control map and the
guide's moves — that's Zoe's to supply. The **prose** is Piper's. **Video and
voice, later, are Piper's** too.

## How a change actually happens: two layers, and the MCP has no keys

The copilot calls **our MCP — the first layer**, the abilities surface, **capped
at *proposer*.** The MCP does **not** touch the site itself. It hands the intent
to **our auth layer, which does the actual work** and enforces who may do what,
checking the human's standing before anything happens (the shape in
[wordpress-mcp-shape]: the tenant MCP talks only to the sign-in VM and the ACL
API; privileged work lives there, not in the model's reach).

So the chain is: **copilot → MCP (proposes) → auth layer (acts, under the human's
standing).** The model's reach ends at "propose"; the authority to act lives
behind a layer it cannot speak past. That is the *structural* reason every
boundary below holds — they are enforced by the layer that holds the keys, not
requested politely of the model. An injected instruction can make the copilot
*ask*; it cannot make the auth layer *act* for someone who lacks the standing.

## Boundaries (for Vex)

- **Propose-only.** Site tools stage; they do not go live.
- **Publish is owner-only.** The copilot can tee up the whole homepage; the button
  that makes it live is the faculty member's.
- **Generative tools may run; site tools may not act unattended.** Image gen and
  matplotlib only make content and are safe to let run. Edit-page, set-hero,
  publish stay gated.
- **The `postMessage` wayfinding channel** is an allow-list of named actions,
  origin-checked. Not arbitrary script.
- **Prompt-injection surface.** The copilot may read site content — including
  content a visitor or a migrated site brought in. That content could try to steer
  the tools. The propose-only + owner-confirm gate is the mitigation; this is the
  surface to review.
- **Freemius / external calls** from any added plugin — same bar as the catalog
  (no calls from the public site; admin-side verified on staging).

## Ownership map

| Piece | Owner |
|---|---|
| Site MCP (abilities, propose-only, per-tenant, per-ability stage/guide flag) | Marvin |
| Served model (which box, which model — reliability for tool use is the gating question) | Andrew / AI stack |
| Reverse-proxy-per-tenant, `frame-ancestors`, the wp-admin drawer plugin | Platform / Hogarth |
| SSO/eppn through the frame | Identity |
| Rail UX, coach-mode accessibility, image crop/preview UX, help inventory + structure | Zoe |
| Help prose; later video + voice | Piper |
| Boundary review (propose-only, postMessage allow-list, injection, Freemius) | Vex |

## Open decisions / what's gated

1. **Is the served model good enough at instruction-following and tool use to
   drive the wizard and the stage-and-approve flow reliably?** A general chatbot
   tolerates a so-so model; a copilot that proposes real edits does not — one bad
   suggestion and faculty stop trusting it. **This gates everything.** (Andrew: the
   likely candidates are whichever hosted models an institution already has an
   agreement for, and at home two open-weight models run locally — open which
   can *write*.) It is
   answerable by a **trial**, not a guess: a fixed set of small jobs (proof this
   paragraph and change nothing else; write alt text for this picture; stage a
   title change and stop), same context each time, scored by whether the **diff
   holds only what was asked** — run at home on the two local models first. The
   trial set is the first tools turned into cases (Marvin/eval to own; Hogarth
   raised it).
2. **Does our LibreChat do MCP tool-calling the way we need** (enough to drive the
   propose-only abilities), and **does it embed cleanly** (SSO through an iframe,
   CSP, theming to brand + our a11y standard)? Verify, don't assume.
3. **How far along is Marvin's MCP** — far enough to point a client at?
4. Warn vs refuse on owner-side contrast (ties to the separate
   [accessibility-workflow] Global Styles contrast guard).
5. Push mode as a later upgrade to the overlay — only if the overlay seam annoys
   real users.

The honest sequence: model reliability first (1), then confirm the MCP + embed
story (2, 3); everything else — the rail, the modes, the help layer — is
downstream of those answers and is mostly glue over things that already exist.
