# Development log collector

A stand-in for the place an institution's security team keeps host logs.  On
Azure that place is their Log Analytics workspace, fed by the Azure Monitor
Agent and a collection rule they own.  This collector exists so the hosts'
side can be proven before then: the same lines, chosen by the same rule,
arriving somewhere off the host.

It is not part of what an institution deploys.  A campus with a central
syslog server of its own can use `forward.conf` as the shape of the rule.

## What a host sends

`forward.conf` is the whole rule, and it is deliberately short:

| Facility | Level | What it is |
|---|---|---|
| `local5` | notice and above | The platform's own events: role changes, plugins and themes switched, code installed, accounts deleted, terms accepted, a contact form closing for the hour.  They carry no names; the root-only audit log on the host keeps those, for thirty days. |
| `auth`, `authpriv` | info and above | Sign-ins to the host and use of `sudo`. |
| `daemon` | warning and above | Services in trouble. |

Not sent, on purpose:

- **Web access logs.**  They carry every visitor's address.  Sending them is a privacy decision for the institution, not a default.
- **Anything about what a signed-in person reads or writes.**  The platform watches the house, not the people.

## How it is protected

- **TLS both ways.**  The host checks the collector's certificate name before sending; the collector refuses any sender without a certificate signed by its own CA.
- **The CA is the collector's own** and signs nothing else.  Its key never leaves the collector's directory.
- **Each host makes its own key**, which never leaves the host.  Only the signing request and the certificate travel (`enroll`).
- **A second lock:** an address not in `LOG_SENDERS` is dropped even with a valid certificate.
- **Not root.**  The collector runs as the account that owns its directory, on an unprivileged port.
- **Nothing lost in an outage.**  Lines travel over RELP, which waits for the collector to acknowledge each one, and the host queues up to 64 MB on disk while the collector is unreachable.  Plain TCP syslog was tried first and lost the lines written in the few seconds before the sender noticed the collector had stopped; RELP was then tested the same way.

## Run it

```sh
LOG_BIND=ADDRESS:6514 LOG_SENDERS="HOST_ADDRESS ..." ./up
```

`up` makes the CA, the collector's certificate and the sender list on first
run, and remembers its settings in `.env` (nothing secret in it).  Run it
again, with or without new settings, to change the sender list.

Then, from a machine that can reach both by SSH:

```sh
./enroll SENDER_SSH COLLECTOR_SSH COLLECTOR_DIR COLLECTOR_ADDRESS NAME
```

`enroll` installs `rsyslog-relp` on the host, has the host make its key,
signs its request, installs the certificates and the rule, checks rsyslog's
configuration, and restarts it.

Lines land in `data/SENDER_ADDRESS/YYYY-MM-DD.log`, one file per host per
day, in UTC.

## Not proven here

- **The Azure Monitor Agent itself.**  This is the same rule in a different carrier.  The agent gets proven on a real Azure deployment.
- **Retention.**  Nothing here deletes old files.  The lines are short and few; delete by hand.
- **Revocation.**  There is no revocation list.  To shut a host out, remove its address from `LOG_SENDERS`; to shut them all out, remake the CA.
