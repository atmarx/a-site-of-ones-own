# Starter Queries for the Host's Signals

One query per alert worth having, for a Log Analytics workspace that receives this host's logs (see "Host logs" in the [template's README](../README.md)).  What each signal means, what is ordinary, and what to do first is in [the guide for the people watching them](../../../playbook/signals.md).

| File | Fires when | Suggested use |
|---|---|---|
| `changed-from-a-dashboard.kql` | A role, account, plugin, theme or code change was made by hand in a site's dashboard | Alert on any result.  The one to set up first. |
| `administrator-given.kql` | Any account is made an Administrator | Alert on any result; confirm with the hosting team |
| `found-in-a-sites-files.kql` | The nightly look found scripts among uploads, changed files, a linked folder, a changed settings file or code in a session file | Alert on any result |
| `code-changed-outside-the-nightly-hour.kql` | Code was installed or updated from the host outside the hours you give it | Alert, once you have set the hours |
| `shut-outs-in-an-hour.kql` | Several addresses were shut out of signing in within an hour | Alert above the threshold in the query |
| `contact-form-closed.kql` | A site's contact form reached its hourly ceiling | Daily digest |
| `taken-off-and-trying.kql` | Someone taken off a site signed in to it and was turned away | Daily digest |
| `signed-in-as-the-host-account.kql` | Someone signed in under the address of the host's own account and was turned away | Alert on any result |
| `terms-accepted-by-version.kql` | Never; it counts | A report for whoever owns your terms |
| `host-access.kql` | Someone signed in to the host itself over SSH, or used sudo | A report, or an alert outside working hours |

Each file stands alone: paste it into a log search or an alert rule.  They share their first five lines, which pick out the platform's lines and open the JSON.

**None of these has been run against a workspace.**  They are written to the `Syslog` table's documented columns.  Run each one by hand, with a signal you made yourself on a test site, before you trust an alert built on it.

Two things the workspace's owner should know:

- A line carries an `id` and no names or addresses.  The hosting team holds the rest for thirty days and looks it up by that id.
- A site that has been broken into can stop sending.  `found-in-a-sites-files.kql` is the one that does not depend on the site.
