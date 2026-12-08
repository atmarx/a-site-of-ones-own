# Bring-Your-Own-VM Reference Implementation (Proxmox)

The platform in the [playbook](../../playbook/index.md) is a Rocky Linux VM, an address, and some DNS.  Azure was simply where it was first built.  This template is the same host with the Azure-only parts taken out: it runs on Proxmox VE, and on anything else that can hand you a Rocky VM with a second disk — Azure Local, OpenStack, VMware, a spare server.

The [host specification](../azure/host-specification.md) remains the architecture document and the acceptance contract.  Read it first.  Everything it says about the guest applies here unchanged; this page covers only what differs.

> **Status: proven once, December 2026.**  A Proxmox VE guest running Rocky Linux 10.3 was bootstrapped with these scripts to Virtualmin 8.3, passed `verify.sh`, was rebooted, and passed again.  The backup script has since been run on that host over SFTP against a local test server: seven sites backed up, copied, counted, and an old run pruned.  It has since run against a real remote account on another machine: an SFTP-only, chrooted account that refuses a shell.  Seven sites and Virtualmin's own settings, 481 MiB in 35 files, were copied in 72 seconds, and one site's archive fetched back was the same size and intact.  A whole host has since been rebuilt from that far copy on an empty VM, in 13 minutes; see [Rebuilding a host from its backups](#rebuilding-a-host-from-its-backups).  Not yet done: a run from the timer with nobody watching, the mounted-directory path, and growing the data disk.

## What Azure was doing, and what does it here

Only five things in the Azure template were Azure's.  Everything else was already plain Rocky.

| In Azure | Here |
|---|---|
| Bicep creates the VM, disks and network | You create the VM by hand or with your own tooling, to the shape below |
| The data disk is found by its Azure LUN path | You name the disk's stable path in the settings file |
| Backups go to Blob Storage with AzCopy and the VM's managed identity | Backups go to a directory mounted from another machine |
| A network security group is the outer firewall | The guest firewall is the only one this template configures; add your own outer layer |
| `deploy.ps1` and `verify.ps1` drive the VM through the Azure CLI | You copy three scripts to the VM and run them over SSH |

## The VM

| | |
|---|---|
| Operating system | Rocky Linux 10, minimal install, nothing else on it.  Virtualmin's installer expects a clean host. |
| Size | 2 vCPU and 8 GB of memory is the tested starting point |
| OS disk | 32 GB |
| Data disk | A second, separate virtual disk, 64 GB to start, left completely raw.  It becomes `/home` and holds MariaDB. |
| Network | One address.  TCP 80 and 443 reachable by your audience; 22 and 10000 reachable only by administrators. |
| Account | One sudo user with an SSH public key already in `authorized_keys` |

Keep the two disks separate.  The data disk is the service; the OS disk is replaceable.  The bootstrap will re-attach an existing data disk to a rebuilt VM, and it refuses to touch a disk holding anything it did not put there.

## The guest firewall

Virtualmin 8 removes firewalld and installs nftables with a "hosting" profile that admits mail, DNS, FTP, SSH and the control panel from every address.  This host runs none of the first three and wants the last two closed to the world, so the bootstrap replaces that profile outright.  `/etc/sysconfig/nftables.conf` becomes the whole guest firewall: web traffic from anywhere, SSH and the panel from the networks you named, everything else dropped.  The file Virtualmin wrote is kept beside the bootstrap's state as `nftables.conf.before-bootstrap`.

If you later manage the firewall through Webmin's own screens, you are editing that same file.  `verify.sh` fails if the wide profile ever comes back.

## DNS and certificates

Each site needs a name that resolves to it.  The service design calls for one explicit record per site and no wildcard, so that every published name is a decision someone made.  A wildcard under a lab domain is a reasonable shortcut for a test host and a poor one for production.

Who holds the certificates is a choice with two supported answers, set out in [Certificates: who holds them](../../playbook/certificates-and-front-doors.md).  If this host is reachable from the internet on port 80, it can hold its own from Let's Encrypt.  If it sits behind a reverse proxy or load balancer, that holds them, the host keeps self-signed certificates for the hop, and you should set `WEB_SOURCE_CIDRS` so only the proxy can reach the web ports.  The host this template was proven on runs the second way.

## Bring it up

1. Build the VM.  Log in as your sudo user and find the data disk's stable name:

   ```bash
   ls -l /dev/disk/by-id/
   ```

2. On your own machine, copy `bootstrap/bootstrap.env.example` to `bootstrap.env` and fill it in.  Include the address you connect from in `ADMIN_SOURCE_CIDRS`; the bootstrap closes SSH to everyone else.

3. Copy the `bootstrap/` directory to the VM and start it:

   ```bash
   scp -r bootstrap/ admin@HOST:
   ssh admin@HOST 'sudo ./bootstrap/virtualmin-bootstrap.sh ./bootstrap/bootstrap.env'
   ```

   The script installs itself as a one-time system service and returns at once.  The real work takes a while, most of it the Virtualmin install.  Watch it:

   ```bash
   ssh admin@HOST 'sudo tail -f /var/log/research-web-hosting-bootstrap.log'
   ```

   It ends by writing `/var/lib/research-web-hosting/bootstrap-complete`.  On failure it writes `bootstrap-failed` beside it and keeps the log.  Running it again is safe: finished work is detected and skipped, and a completed host refuses a second install.

4. Verify, from the VM and then from outside it:

   ```bash
   scp scripts/verify.sh admin@HOST:
   ssh admin@HOST 'sudo ./verify.sh host'
   ./scripts/verify.sh ports HOST_ADDRESS
   ```

   Run the port check a second time from a machine outside your administrator networks, adding the word `outside`.  From there SSH and the panel must be closed.  If you set `WEB_SOURCE_CIDRS`, add the word `edge` to both: the web ports must then be closed to you as well.

   On a host with no sites yet, the port check reports 443 as unreachable.  Nothing listens there until the first site exists.

## First handoff

1. Set the admin user's Webmin password over SSH and enable Webmin two-factor.
2. Complete the Virtualmin post-install wizard and run Check Configuration.
3. Point the first site names at the VM, install the platform tooling and create those sites with it, following [First sites](../../playbook/first-sites.md).  Do not add sites in Virtualmin by hand: a site made that way has none of the platform's rules on it.
4. Take a backup and restore it somewhere before any real site moves in.

Then fill in the [acceptance record](../azure/acceptance-record-template.md) and work the [launch gates](../../playbook/governance-and-launch-gates.md).

## Rebuilding a host from its backups

> **Rehearsed once, December 2026.**  An empty VM became a working copy of the reference host, from the off-host backup alone, in 13 minutes 13 seconds.  That is seven small sites and 482 MB.  The table below says where the time went; yours will differ, and the two steps that grow with the size of the host are marked.

This is the whole of the availability story: one host, and a way to stand up another from what it sent away the night before.  With a second VM to spare, the same steps run on a schedule give you [a second host, kept cold](../../playbook/a-second-host.md).  Up to a day of edits is lost.  Readers are without the sites for as long as this takes.

1. Make a new VM and run the bootstrap, exactly as for a first host.  The filled-in settings file from the first time is not in the backup; keep a copy with your team's notes, or fill in the nine lines again.
2. Give it a way to read the backups.  The backup key is deliberately not in the backup it unlocks: make a new one and have the far end accept it, or restore the old one from wherever your team keeps such things.  Start this at the same moment as step 1.  It is the one step that waits on another person, and on the rehearsal it was the slowest thing that happened.
3. Fetch the newest run from the backup destination into a directory on the data disk.
4. Put the platform's settings back: `tar -xzf host-settings.tar.gz -C /etc`.  That archive holds every `research-web-hosting*` file from `/etc`: how the host was prepared, the sign-in service's details, the list of switched-off plugins, the list of sites on hold.
5. Install the platform directory and run `host-prepare` with no options.  It reads the settings just restored.
6. Restore the sites: `virtualmin restore-domain --source DIRECTORY/ --all-domains --all-features`.
7. Run `host-prepare` once more, then `site-enforce --all`.  The second `host-prepare` starts the watch on sign-in attempts, which had no site logs to watch the first time.  `site-enforce` puts right the three things a restore brings back wrong: each site's PHP worker limits, who owns its rules file, and, on a host that holds certificates from an authority, the certificates above each site's own, which the restore leaves out.  Each restored site is left with one folder beside its rules, `wp-content/mu-plugins.set-aside.DATE`: the rules folder as the restore brought it back, owned by the site.  `site-enforce` never deletes something a site's account owns, because on any other day that folder would be evidence.  After a restore it is only a stale copy, and can be removed as the site's own account.
8. Check the new host before any name points at it.  `list-sites` shows what came back.  `curl --resolve NAME:443:NEW-ADDRESS https://NAME/` asks a site for its front page there, and `dev/identity/prove-browser.py https://NAME --person ID --expect in --at NEW-ADDRESS` signs a person in there, in a real browser.
9. Point the names at the new host, or the front door at its address.

**If the backups are restic repositories** (`BACKUP_RESTIC`), steps 3 to 6 change, and you need the recovery sheet that `backup-key mint` printed.  This order has been followed for a whole host on an empty VM, once; what it took is below the first table.

- Before step 3: put the platform directory in `/opt/research-web-hosting`, install restic (`dnf install restic`; the bootstrap does it if `BACKUP_RESTIC` was in its settings), and put the key back: `sudo /opt/research-web-hosting/bin/backup-key install`.  It asks for the key and for the check printed under it.
- Step 3 is `sudo /opt/research-web-hosting/bin/backup-fetch --all --to /home/.virtualmin-data/restore`.  It fetches the host's settings first, then every site the host's own list names.  The list itself is read and not left in the folder, because the control panel stops at any file there that is not a backup.
- Steps 4 to 6 are as written, with that folder as DIRECTORY.
- Remove the folder afterwards.  It holds every site's passwords and keys in the clear.

If the old host is still alive, the new one is its twin: the same sign-in secrets, the same database passwords, the same backup destination.  Do not let both run.  Leave the new host's backup timer off (`systemctl disable --now virtualmin-offhost-backup.timer`) until the old one is gone, and give the new host a key that can only read the backups, so that a mistake on it cannot damage them.  `backup-fetch` writes nothing where the backups are kept, for that reason.  Not yet seen with an account that can really only read: the changelog says what was tried.  When the old host is gone and this one takes over, give it a key that can write and turn its timer on; `backup-sites` carries on in the same repositories, with nothing to set up.  That was seen once, on a rebuilt rehearsal host: each repository gained an eighth backup beside the first host's seven, checked, and each WordPress site sent most of what its repository already held again (about 32 MB), as any restored site does on its first night.

What the rehearsal took, with one person doing something else at the same time:

| Step | Took | Grows with size |
|---|---|---|
| Bootstrap | 4 min 22 s | no |
| A new backup key accepted at the far end | about 6½ min, through a person | no |
| Fetch the newest run | 6 s | yes |
| Settings back, `host-prepare` | 13 s | no |
| Restore every site | 2 min 6 s | yes |
| `site-enforce --all` | 57 s | with the number of sites |
| **Empty VM to every site answering** | **13 min 13 s** | |

The steps themselves add up to about eight minutes.  The rest was waiting for the key, and not watching.  Not counted: making the VM, and moving the names.

**The same with restic repositories, rehearsed once, December 2026.**  Three small sites, 262 MB fetched, onto an empty VM, with nothing carried over from the old host but what was at the far end and the recovery sheet.

| Step | Took | Grows with size |
|---|---|---|
| Bootstrap | 4 min 47 s | no |
| Platform directory in place, backup timer off, a new backup key made | 31 s | no |
| The new backup key accepted at the far end | about 2 min of work, through two people | no |
| The key from the recovery sheet typed in (`backup-key install`) | a person, with the sheet | no |
| Fetch the host's settings and every site | 11 s | yes |
| Settings back, `host-prepare` | 13 s | no |
| Restore every site | 40 s | yes |
| `host-prepare` again, `site-enforce --all` | 29 s | with the number of sites |
| **The steps themselves** | **6 min 51 s** | |
| **Key typed in to every site answering** | **2 min 11 s** | |

On the clock it was eight hours, because it was started at night and the two steps that need a person waited until morning.  That is the honest shape of it: the machine's part is minutes, and the rebuild is as fast as the people holding the sheet and the far end can be reached.

Compared with the old host afterwards, by checksum and not by eye: every file in each site's web folder, six database tables per WordPress site, the accounts, the plugin list, the certificate each site serves, each front page's answer, and the platform's settings files.  All the same.  The one difference is the one step 7 describes: a `mu-plugins.set-aside.DATE` folder in each WordPress site.

What that rehearsal found, fixed since: the fetched folder held the list of sites as a plain file, and the control panel refused the whole folder because of it.  Restoring each site by its own file worked, and `backup-fetch` no longer leaves the list there.

**What a person had to know**, since the bootstrap's filled-in settings file is in no backup: the host's name, the administrator's account, the networks administrators come from, the data disk's path (read from the new VM), and where the backups are.  The last is printed on the recovery sheet.  Keep the rest beside it.

Not rehearsed with restic: a person signing in to a restored site, more than three sites, and a host whose old self is really gone.

What the first rehearsal showed:

- **Every site's certificate and key come back.**  The rebuilt host served the same certificates as the old one.  Those were self-signed, one certificate to a site, and what was compared was that one.  On a host that holds certificates from an authority, a restored site's own certificate comes back and the ones above it do not, until `site-enforce` has run (step 7).  That was found later on another host, and this comparison would not have caught it: it looked at the first certificate served and did not count them.
- **Sites on campus sign-in need nothing more.**  Each site's credential comes back inside its own configuration file, and the sign-in service still knows it.  An owner signed in on the rebuilt host with one click, and another site's owner was turned away from it.
- **Three faults, fixed, and since re-run on an empty machine.**  A freshly bootstrapped host called itself "degraded" because of a helper the panel's installer starts too early.  The after-boot check ran the moment it was switched on, before any site existed, and failed.  The watch on sign-in attempts did not start until `host-prepare` was run a second time.  On a second empty VM, bootstrapped and then taken through [First sites](../../playbook/first-sites.md), none of the three came back: the helper was running, the watch started with the first site, and after a restart the check waited its few minutes and passed.  That run found a fourth of the same family: the installer leaves a failed unit behind for a site it has already deleted, and the host calls itself "degraded" until its first restart.  The bootstrap now clears a failed unit whose file no longer exists.  That VM was then destroyed and made again, and the fixed bootstrap run on it from nothing: the host came up "running" with no failed unit and nobody's hand on it.

**When a rehearsal passes, write the day down on the host whose backups it proved:** `echo 2026-12-07 | sudo tee /etc/research-web-hosting-restore-proven`.  The nightly backup carries that date in the record it leaves, so that whatever tells an owner their site is backed up can also say when a restore was last seen to work.  Nothing checks the date; it is your word.

**Disk limits, tried on a throwaway site in December 2026.**  A site filled to its limit is backed up whole: the control panel's working files are root's and are not charged to the site.  It restores whole too, and ends a little over its limit, as it was.  **Each site's own limit comes back with the site.**  The limit a *new* site is given does not: that is the control panel's plan, it is kept in the panel's own settings archive (`virtualmin.tar.gz`), and nothing in the steps above restores that archive.  A rebuilt host hands new sites the panel's default again until someone sets it.  Restoring only that part (`virtualmin restore-domain --source DIRECTORY/virtualmin.tar.gz --virtualmin templates`) brought a changed plan back on the host it was taken from; it has not been tried on a rebuilt one.

What the backup does not hold: the backup key (and, with restic, the key that opens the repositories, which is on the recovery sheet and nowhere else off the host), the bootstrap settings file, anything a person changed by hand outside a site's home and the files above, and the operating system itself, which the bootstrap rebuilds.

## What you now own that Azure was carrying

- **Off-host backups.**  Besides every site and Virtualmin's own settings, each run carries `host-settings.tar.gz`: the platform's files from `/etc`, which Virtualmin does not know about and a rebuilt host needs.  Three kinds of destination are supported; set one.  `BACKUP_RESTIC` is a place for restic to keep one encrypted repository per site, sending only what changed each night: `sftp:user@host:/path`, or a folder mounted from another machine.  It needs the platform tooling and a backup key, and [the tooling's notes](../../platform/README.md) say how both work and what has been proven.  The other two send a full copy of every site every night.  `BACKUP_DIRECTORY` is a mount from another machine; the backup script checks every night that it really is one, and fails loudly if the share has dropped — otherwise it would fill the data disk with copies that protect nothing.  `BACKUP_SFTP` is an account on another machine, written `user@host:/path`; the script uses only file transfer, never a remote shell, so it works against an account locked to SFTP inside a chroot, which is the kind of account a backup target ought to hand out.  Either way the backup is made locally, copied, counted at the far end, and only then is the local copy removed and anything older than the retention period pruned.  A host bootstrapped with no destination comes up, and fails verification until you give it one.
- **Whole-VM recovery.**  Hypervisor snapshots or your own VM backup, on your own schedule.
- **The outer firewall.**  The guest firewall alone admits web traffic from anywhere and administrators from the networks you named.  Most sites will want a second layer in front.
- **Patching.**  Azure Update Manager has no equivalent here, so the platform can do it: `host-prepare --os-updates on` applies security updates nightly and restarts the host in a weekly window only when something needs it.  See `bin/host-patch` in the [platform notes](../../platform/README.md).  Leave it off if your own tooling already patches the host.
- **Monitoring.**  Bring your own.

## Growing the data disk

Enlarge the virtual disk in the hypervisor, then either reboot or run:

```bash
sudo systemctl start grow-research-web-data.service
```

The service extends the partition, the volume and the filesystem, and does nothing if there is nothing to grow.
