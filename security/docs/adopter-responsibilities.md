# What the adopter has to do

**Checked against** `045690c` · 9 December 2026

A control that needs a person is only as good as that person's Tuesday.  These are the things the platform cannot do for the institution that installs it.  Where one is left undone, the controls named beside it do not hold, and in most cases nothing on any site will say so.

The readiness check, `launch-check`, reports several of these every time it runs.  It is marked where it does.

| ID | The adopter has to | Or else | Reported by the readiness check |
|---|---|---|---|
| ADO-1 | **Guard root on the host:** named people, approved networks, a second factor | Nothing in this record holds; root is not defended against (P-8) | No |
| ADO-2 | **Keep the host's own packages patched** beyond what the host does itself: it applies security fixes nightly and restarts weekly (RUL-15); anything else waiting is counted and left for a person.  It takes fixes as the distribution ships them, which can be days after the software's own release (RUL-L15) | The step from one site to another needs a second flaw, and an unpatched host supplies it (ISO-L2) | No |
| ADO-3 | **Give the host a way to tell somebody** when a nightly job fails or stops | A failure is in a log and nowhere else (WATCH-L4); the sites stop being patched and nothing says so (RUL-L4) | Yes |
| ADO-4 | **Have somebody read what the host reports,** including a site nearing its disk limit | A full site stays up and goes unpatched (ISO-L3) | No |
| ADO-5 | **Give the host its terms of use and privacy notice** | Nobody is asked to accept anything (RUL-L3) | Yes |
| ADO-6 | **Say how long a contact form's messages are kept,** and say the same number in the privacy notice | Messages are kept until somebody deletes them (OUT-15) | Yes |
| ADO-7 | **Put a copy of the backup key somewhere that is not the host,** and confirm it | Every night's backup ends as a failure; and if the confirmation is given without the copy, the backups cannot be opened on the day they are needed (BAK-L2) | Yes, the confirmation; not the copy |
| ADO-8 | **Write down what a rebuild needs that the key sheet does not carry** | A rebuild waits on somebody's memory (BAK-L5) | No |
| ADO-9 | **Take people off a site by name** when they leave | They keep their access; leaving the institution removes nobody (SIGN-L3) | No |
| ADO-10 | **Decide who gets a desk account, who is named on which unit, and who may ask for a hold** | The desk enforces a decision nobody made (GOV-L2, GOV-L3) | Partly: an unexpected Administrator is reported |
| ADO-11 | **Name as a front door only a proxy the institution controls,** and see that it does not keep copies it is told not to | The host believes it about every visitor (NAME-L2, NAME-L3) | No |
| ADO-12 | **Approve each site's name and make its DNS record** | Nothing; this is the control (NAME-1) | No |
| ADO-13 | **Decide whether signals are shipped anywhere, and who sees them there** | They stay on the host (WATCH-8) | No |
| ADO-14 | **Ask the log shipper what it does with a line it cannot send** | "Nothing is lost" is not known (WATCH-L5) | No |
| ADO-15 | **Compare the counting script's checksum with the release that was installed,** on the day of the first copy and whenever a new one is accepted | A script that was already wrong is believed (OUT-L4) | No |
| ADO-16 | **Read the code once, and then the difference between two pins,** in the institution's own copy | The institution runs what arrived, not what it read (CODE-1, CODE-L1) | No |
| ADO-17 | **Keep anything private, embargoed or regulated off the platform** | The design's first assumption is gone (A-1) | No |
| ADO-18 | **Review a plugin or theme before it enters the catalog,** and act when one in it has a published flaw | A flaw in one is a flaw in every site that runs it | Partly: a published flaw is reported nightly |
| ADO-19 | **Decide how wide the desk's door is before opening it.**  "Anyone" means anyone the sign-in service knows, which on a federation is everyone the federation knows | Strangers to the institution can sign in and ask for a site (GOV-17, GOV-L8) | Yes: it says how wide the setting is |
| ADO-20 | **Run the nightly check by hand after every restore,** as the rebuild steps say | A restored site can be served without its whole certificate until the night (NAME-9, BAK-L10) | No |
| ADO-21 | **Put every site's people on record,** including sites made before the record existed | The nightly comparison does not look at a site with nobody on record (GOV-19, GOV-L9) | No |
