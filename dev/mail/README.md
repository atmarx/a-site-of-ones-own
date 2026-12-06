# Development mail sink

A [Mailpit](https://mailpit.axllent.org/) that accepts SMTP and delivers
nothing.  It is how a development host proves the platform's mail works
without sending anything to anyone: messages leave the host through its one
configured relay, and land here in a web inbox.

**Why a sink and not a relay.**  The development cast's addresses are on a
domain that is not ours.  Delivering to them would mean mail to strangers,
or bounces.  What a development deployment has to prove is that the relay
setting works, that sites cannot send unless allowed, and that the
platform's own messages read right.  A sink proves all three.

## Run it

```sh
SMTP_BIND=0.0.0.0:2525 UI_BIND=0.0.0.0:8312 ALLOWED_HOSTS=mail.example.test \
  docker compose up -d
```

Or put those in a `.env` beside this file.  None of them is a secret.

- **SMTP** on `SMTP_BIND`: plain, no authentication.  Anything that can
  reach the port can put a message in the inbox, so it stays on the LAN.
- **Inbox** on `UI_BIND`: behind your proxy, LAN only.  It has no sign-in
  of its own; whoever can open it can read every message, including any
  link the platform mails out.
- Messages are kept seven days, at most two thousand (`MAX_AGE`,
  `MAX_MESSAGES`).

## Point a host at it

The host's relay setting is `<sink address>:2525`, plain SMTP:

```sh
sudo /opt/research-web-hosting/bin/host-prepare --mail-relay <sink address>:2525 --mail-from platform@example.test
sudo /opt/research-web-hosting/bin/send-mail --check
```

Then `send-mail --to someone@example.test --subject "..."` with a message on standard input, and look in the inbox.  At a real
deployment the same setting names the campus relay or a mail service, and
the From address is whatever that relay allows.

## Prove it

From the host that will send:

```sh
python3 - <<'PY'
import smtplib
from email.message import EmailMessage
m = EmailMessage()
m["From"] = "platform@example.test"; m["To"] = "someone@example.test"
m["Subject"] = "sink test"; m.set_content("If you can read this, the relay setting works.")
smtplib.SMTP("SINK-ADDRESS", 2525, timeout=10).send_message(m)
PY
```

Then look in the inbox, or ask its API: `GET /api/v1/messages`.

## Not proven here

- Delivery to a real mailbox.  That is the relay at a real deployment.
- SPF, DKIM and DMARC.  A sink checks none of them.
