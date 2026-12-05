# Bring-Your-Own-VM Reference Implementation (Proxmox)

The platform in the [playbook](../../playbook/index.md) is a Rocky Linux VM, an address, and some DNS.  Azure was simply where it was first built.  This template is the same host with the Azure-only parts taken out: it runs on Proxmox VE, and on anything else that can hand you a Rocky VM with a second disk — Azure Local, OpenStack, VMware, a spare server.

The [host specification](../azure/host-specification.md) remains the architecture document and the acceptance contract.  Read it first.  Everything it says about the guest applies here unchanged; this page covers only what differs.

> **Status: proven once, December 2026.**  A Proxmox VE guest running Rocky Linux 10.3 was bootstrapped with these scripts to Virtualmin 8.3, passed `verify.sh`, was rebooted, and passed again.  The backup script has since been run on that host over SFTP against a local test server: seven sites backed up, copied, counted, and an old run pruned.  It has since run against a real remote account on another machine: an SFTP-only, chrooted account that refuses a shell.  Seven sites and Virtualmin's own settings, 481 MiB in 35 files, were copied in 72 seconds, and one site's archive fetched back was the same size and intact.  Not yet done: a run from the timer with nobody watching, a restore from the far copy, a whole host rebuilt from it, the mounted-directory path, and growing the data disk.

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
3. Point one site name at the VM, add it in Virtualmin, and request its certificate.
4. Take a backup and restore it somewhere before any real site moves in.

Then fill in the [acceptance record](../azure/acceptance-record-template.md) and work the [launch gates](../../playbook/governance-and-launch-gates.md).

## Rebuilding a host from its backups

> **Not rehearsed.**  Every step below has been done on its own.  Nobody has yet done them in a row on an empty machine, so there is no honest figure for how long it takes.  Do it once, with a clock, before you promise anyone a recovery time.

This is the whole of the availability story: one host, and a way to stand up another from what it sent away the night before.  Up to a day of edits is lost.  Readers are without the sites for as long as this takes.

1. Make a new VM and run the bootstrap, exactly as for a first host.
2. Give it a way to read the backups.  The backup key is deliberately not in the backup it unlocks: make a new one and have the far end accept it, or restore the old one from wherever your team keeps such things.
3. Fetch the newest run from the backup destination into a directory on the data disk.
4. Put the platform's settings back: `tar -xzf host-settings.tar.gz -C /etc`.  That archive holds every `research-web-hosting*` file from `/etc`: how the host was prepared, the sign-in service's details, the list of switched-off plugins.
5. Install the platform directory and run `host-prepare` with no options.  It reads the settings just restored.
6. Restore the sites: `virtualmin restore-domain --source DIRECTORY/ --all-domains --all-features`.
7. Run `site-enforce --all`.  A restore brings two things back wrong (each site's PHP worker limits, and who owns its rules file), and this puts them right.
8. Point the names at the new host, or the front door at its address, and run `list-sites`.

Sites on campus sign-in need nothing more: each site's credential comes back inside its own configuration file, and the sign-in service still knows it.

What the backup does not hold: the backup key, anything a person changed by hand outside a site's home and the files above, and the operating system itself, which the bootstrap rebuilds.

## What you now own that Azure was carrying

- **Off-host backups.**  Besides every site and Virtualmin's own settings, each run carries `host-settings.tar.gz`: the platform's files from `/etc`, which Virtualmin does not know about and a rebuilt host needs.  Two kinds of destination are supported.  `BACKUP_DIRECTORY` is a mount from another machine; the backup script checks every night that it really is one, and fails loudly if the share has dropped — otherwise it would fill the data disk with copies that protect nothing.  `BACKUP_SFTP` is an account on another machine, written `user@host:/path`; the script uses only file transfer, never a remote shell, so it works against an account locked to SFTP inside a chroot, which is the kind of account a backup target ought to hand out.  Either way the backup is made locally, copied, counted at the far end, and only then is the local copy removed and anything older than the retention period pruned.  A host bootstrapped with no destination comes up, and fails verification until you give it one.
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
