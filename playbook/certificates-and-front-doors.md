# Certificates: Who Holds Them

Every site needs a certificate a visitor's browser will trust.  There are two places it can live, and which one you use is decided by what your institution's network will let you do, not by preference.  The platform supports both.  Pick one per host, say so when you prepare the host, and write the choice into your acceptance record.

## The two arrangements

| | The host holds them | A front door holds them |
|---|---|---|
| Shape | Visitors reach the host directly.  Each site has its own certificate on it. | A reverse proxy or load balancer answers visitors, holds the certificates, and passes requests to the host over an encrypted hop. |
| Certificates | One per site from Let's Encrypt, requested by the host when the site is created and renewed by it. | Whatever the front door uses: per-site, or one wildcard. |
| Needs | TCP 80 on every site's name reachable from the public internet, permanently. | A front door you run or are given, and its address. |
| The host's own certificates | The real ones. | Self-signed, one per site.  They are never seen by a visitor; they keep the hop from the front door encrypted. |
| Prepare the host with | `host-prepare --tls host` | `host-prepare --tls edge --front-door ADDRESS` |
| Proven on | The Azure reference deployment | The Proxmox reference deployment |

Neither is the "real" design with the other as a compromise.  A public cloud VM with its own address suits the first.  A campus that puts everything behind a load balancer, or a host on a private network, can only do the second.

## When the host holds them

This is the arrangement the [host specification](../templates/azure/host-specification.md) describes.  Each site gets an explicit DNS record, and `new-site` asks Let's Encrypt for a certificate over HTTP-01 as its last step.  If the request fails — almost always because the name does not reach the host yet — the site is still created, with a self-signed certificate, and the command prints the one line to run once DNS is right.

`new-site` doing this has been seen on a host built from these pages: three sites, each trusted when asked for with certificate checking on, and one renewed by hand afterwards.  A renewal the control panel makes by itself, weeks later, has not been waited for.

**After a restore, run `site-enforce`.**  The control panel's restore brings back a site's certificate and key and leaves out the certificates that stand above them.  The site answers, and a browser that checks properly refuses it; some browsers fetch the missing one themselves, so it can look fine from your own desk.  `site-enforce` finds this on any site and puts it right, nightly and whenever you run it.  To test a site the way a strict client sees it: `curl -sS -o /dev/null https://SITE/` from another machine, which fails if anything is missing.

What you are accepting: the host holds a private key for every site and an account with the certificate authority.  For a host whose whole job is serving those sites, that is ordinary.  If your security office would rather certificates lived on a device they already manage, that is the other arrangement.

Wildcard certificates are not available this way.  They need DNS-01, which means giving something the ability to write to your DNS zone by API.  Many campus networking teams will not grant that, and they are not wrong.

## When a front door holds them

The host never requests a certificate and never needs to be reachable from the internet.  Three things have to be true, and `host-prepare` and the template's firewall settings take care of each.

**The host must learn the visitor's real address.**  Every request arrives from the front door.  Unless the web server is told to trust the front door's word for who the visitor is, every log line names the proxy, and anything that blocks an address after repeated failed logins will block the proxy — which is everyone.  `--front-door` sets this.  Name only proxies you control: whoever is listed is believed.

**The hop stays encrypted.**  The front door connects to the host over HTTPS, to the self-signed certificate, without verifying it.  WordPress therefore sees an encrypted request natively and needs no special handling, and passwords are not sent in the clear across your internal network.  Do not "simplify" this to plain HTTP on the inside.

**Nothing else can reach the sites.**  Set `WEB_SOURCE_CIDRS` in the bootstrap settings to the front door's address, and the host's firewall admits web traffic from there alone.  Otherwise anyone on the internal network can walk around the front door and whatever it enforces.

The front door has to pass three things through unchanged: the `Host` header as the visitor typed it, `X-Forwarded-For`, and the server name in the TLS handshake.  The host picks the site by name.

**The front door must not cache what a signed-in person was sent.**  A site on hold shows its owners their own files and shows visitors none of them, and the host marks those answers as not to be stored.  A front door that caches anyway could hand an owner's copy to a visitor.  If yours caches at all, leave out any request that carries a cookie and honour `Cache-Control: no-store`.  Checked on the reference host, through its front door: on a held site an owner's stylesheet, a plugin's file and the front page each arrived marked `no-store, private`, and so did the holding page a visitor got.

What you are accepting: a second system in the path of every site.  It is one more thing to patch, it can see all traffic, and when it is down every site is down.  In exchange, the host holds nothing a certificate authority issued, new sites need no inbound path from the internet, and a site can later move to a different host without its address changing.

A front door is also the only sensible place for a web application firewall, if your institution wants one.  The host does not carry one and should not.  What the host does on its own, in either arrangement, is refuse the requests that are never legitimate and slow down password guessing; that covers most of what is actually thrown at a WordPress site.  What a firewall in front adds is time: cover between the day a plugin vulnerability is published and the day your patch lands.  If you add one, run it in detection-only mode first.  General-purpose rule sets are known for rejecting ordinary saves from the editor, which sends HTML for a living.

## Names that are not sites

Whichever arrangement you use, decide what happens to a request for a name the host does not know.  Left alone, the web server hands it to the first site on the address, and a research group's homepage answers for a stranger's domain.  `host-prepare` installs a default that refuses such requests outright.  Behind a front door the visitor sees the proxy's error page; directly, the connection is simply closed.

## Changing your mind

A host can be moved from one arrangement to the other: run `host-prepare` with the new setting, adjust the firewall, and request or drop certificates site by site.  It has not been rehearsed.  Treat it as a small migration, not a switch.
