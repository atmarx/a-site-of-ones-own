# Azure Reference Implementation

This is a complete, deployable Azure implementation of the hosting platform described in the [playbook](../../playbook/index.md): a direct-to-VM Virtualmin GPL host for research group websites.  The authoritative architecture, acceptance criteria, and operational contract live in the [host specification](host-specification.md) — read it before deploying.

The deployment deliberately has no Front Door, Application Gateway, reverse proxy, load balancer, private campus route, mail stack, DNS server, or FTP server.

Virtualmin is installed as a minimal LEMP stack: Nginx, PHP-FPM, and MariaDB.  Apache is not an active service.  Nginx has no per-directory `.htaccess` facility, so redirects, rewrites, access controls, and plugin-specific web server directives must be reviewed and managed in the Nginx virtual-server configuration.

> **Changed December 2026, and not yet run on Azure.**  The Virtualmin installer now delivers version 8, which removes firewalld and installs nftables.  The bootstrap's firewall step was rewritten to match, by carrying over the step proven on the [Proxmox template](../proxmox/README.md): one nftables table that is the whole guest firewall.  Nobody has deployed this template since the change.  The first person who does should run `scripts/verify.ps1` and read the firewall with `nft list ruleset` before trusting it.  Hosts built before the change still run firewalld and are not touched by this.

## Resources

- One isolated VNet/subnet and one NSG.
- One static Standard public IPv4 address and accelerated NIC.
- One `Standard_D2as_v7` Rocky Linux 10 VM with a 32 GiB OS managed disk.
- One detachable 64 GiB data managed disk at LUN 0.
- One GRS storage account and private Blob container for off-host backups.
- A system-assigned VM identity, container-scoped Blob role, and deletion locks.
- Optionally, the Azure Monitor Agent and one data collection rule, when you name a Log Analytics workspace.  See [Host logs](#host-logs).

The data disk is GPT + LVM + XFS.  It mounts at `/home`; MariaDB uses a bind mount from that volume.  The boot-time growth service extends the partition, PV, LV, and XFS filesystem after `dataDiskSizeGB` is increased in Azure.

Boot diagnostics uses Azure-managed storage.  The deployment's GRS storage account is only for private Virtualmin backups.  Centralized logs are off unless you name a workspace; see [Host logs](#host-logs).  Guest update assessment uses native Azure Update Manager through the Azure Linux VM Agent.  Do not install the Azure Arc Connected Machine agent on this Azure VM; Arc is the onboarding path for non-Azure hosts.

Virtualmin's Enterprise Linux installer leaves SELinux in Permissive mode.  The bootstrap retains SELinux labels (including the relocated MariaDB context) and audit visibility.  Enforcing mode requires a separately tested policy baseline and is not silently enabled by this deployment.

## Host logs

By default this template sends the host's logs nowhere.  Give it the resource ID of a Log Analytics workspace (`-LogAnalyticsWorkspaceId`, or `logAnalyticsWorkspaceId` in a parameters file) and it adds three things: the Azure Monitor Agent on the VM, one data collection rule, and the rule's attachment to the VM.

**It does not make the workspace.**  The workspace, how long it keeps things, and whether they go on to a SIEM belong to whoever watches your institution's logs.  The rule is created in this resource group, in the workspace's region (`-LogAnalyticsWorkspaceLocation` when that is not the VM's; a rule has to sit beside its destination).

What the rule sends is the house, and not the people in it:

| Sent | From | Why |
|---|---|---|
| SSH sign-ins and `sudo` | `auth` and `authpriv`, Info and above | The hosting team's own access to the host is what a security team most needs to see. |
| Trouble from system services | `daemon`, Warning and above | |
| The platform's event lines | `local5`, Notice and above | One line per thing worth a look: a role given or taken, an account deleted, a plugin or theme switched, code changed, terms accepted, a contact form closed for the hour; what the nightly look at each site's files found; an address shut out of signing in.  Each names the event, and the site where there is one, and no person and no address.  [What each means and what to do](../../playbook/signals.md), with a starter query for each in [`queries/`](queries/). |

What it never sends:

- **Web access logs.**  They hold every visitor's network address.  Sending them is a privacy decision for your security and privacy people together, and your privacy notice would have to say so.  It would be a second data source in the rule and a table of its own in the workspace; this template does not offer it.
- **Who did it, or from where.**  The names behind a role change, and the address behind a shut-out, stay in the host's own audit log, readable by root only and kept thirty days.  Each line sent carries an `id`; an investigation asks the hosting team for the kept line with that id.
- **The `user` facility.**  Do not add it to the rule.  A site's own lines pass through it on their way to being checked, and the copy with names is among them.
- **Anything a person does inside a signed-in session.**

What you might expect and will not find, because the platform does not write it to the system log today: sites put on hold or released, the nightly jobs' results (those go to the metrics exporter), and what the nightly check of each site's rules put right.

Ingestion is billed by volume.  The platform's own lines are a handful a day; `auth` on a host whose SSH port is limited to your networks is small.

**Not deployed.**  The resource shapes follow Microsoft's documentation as read in December 2026: the agent supports Rocky Linux 10 from version 1.44, a rule must be in its workspace's region, and syslog collection needs rsyslog, which a host built from this template runs.  Nobody has compiled or deployed this part of the template.  Run the validation below first, and expect the identity that deploys to need whatever your security team requires before a rule may point at their workspace.

## Prerequisites

1. Install Azure CLI and sign in to your Azure tenant.
2. Create (or choose) a resource group, and use an identity that can deploy resources, role assignments, and locks in it.
3. Supply an OpenSSH public key such as `$HOME\.ssh\id_ed25519.pub`.
4. Determine the public NAT egress CIDR(s) from which SSH and Virtualmin will be administered.  Private, reserved, documentation-only, and `0.0.0.0/0` CIDRs are rejected by the deployment wrapper.

The Rocky image is pinned to the official Community Gallery image `RESF-Rocky-10-x86_64-LVM/10.2.20260525` in public gallery `rocky-dc1c6aa6-905b-4d9c-9577-63ccc28c482a`.  This avoids a commercial Marketplace plan and any tenant Private Marketplace approval path.

## Validate

From this directory, run:

```powershell
.\scripts\deploy.ps1 `
  -SubscriptionId 'REPLACE_WITH_SUBSCRIPTION_ID' `
  -ResourceGroupName 'REPLACE_WITH_RESOURCE_GROUP' `
  -SshPublicKeyPath "$HOME\.ssh\id_ed25519.pub" `
  -AdminSourceCidrs @('REPLACE_WITH_PUBLIC_NAT_IP/32')
```

This builds Bicep, validates it against Azure Resource Manager, and prints a `what-if`.  It changes no resources.

## Deploy

After reviewing the `what-if`, repeat the command with `-Deploy`:

```powershell
.\scripts\deploy.ps1 `
  -SubscriptionId 'REPLACE_WITH_SUBSCRIPTION_ID' `
  -ResourceGroupName 'REPLACE_WITH_RESOURCE_GROUP' `
  -SshPublicKeyPath "$HOME\.ssh\id_ed25519.pub" `
  -AdminSourceCidrs @('REPLACE_WITH_PUBLIC_NAT_IP/32') `
  -Deploy
```

The wrapper waits up to 90 minutes for Virtualmin bootstrap, runs guest and network verification, and prints the SSH command and Virtualmin URL.  A failed bootstrap retains its log at `/var/log/research-web-hosting-bootstrap.log` and does not write the completion marker.

## Rebuilding a Host That Already Exists

The bootstrap reaches the VM as custom data, and Azure does not let a single VM's custom data be changed after the VM is created ([Microsoft's note on this](https://learn.microsoft.com/en-us/azure/virtual-machines/custom-data)).  So a host deployed from an older copy of this template cannot be given a newer bootstrap by deploying again, and reimaging it in place will not pick one up.

To start a host over on the current template:

1. Delete the VM and its OS disk.  Leave the public IP, the network, and the storage account: the template finds them by name, and every DNS record that points at the address stays right.
2. Decide what happens to the data disk before you deploy.  The bootstrap formats only an empty disk and stops at one with anything on it, on purpose.  To keep the sites, do not use this procedure: restore them onto the new host from the backups instead.  To start clean, wipe the old disk deliberately or delete it and let the template make a new one.  The deletion locks on the disk and the address have to be lifted for either, and put back afterwards.
3. Run the `what-if`, then deploy, exactly as for a first host.

This has not been rehearsed on Azure.  The equivalent on the bring-your-own-VM template has: [a whole host rebuilt from its backups](../proxmox/README.md#rebuilding-a-host-from-its-backups).

## First Handoff

1. Set the admin user's Webmin password over SSH and enable Webmin MFA.
2. Complete the Virtualmin post-install wizard and run Check Configuration.
3. Create one explicit domain `A` record pointing to the deployment's public IP.
4. Install the platform tooling and create the first sites with it, following [First sites](../../playbook/first-sites.md).  Do not add sites in Virtualmin by hand: a site made that way has none of the platform's rules on it.
5. Test a backup and restore before onboarding customer sites.

**Backups with restic: the script is ready for them, and the place to keep them is a file share that a person makes.**  The backup script this template installs hands over to the platform's `backup-sites` when `BACKUP_RESTIC` is set, exactly as the bring-your-own-VM script does.  The container this template makes is not the place: it has a rule that deletes any blob 400 days after it was last changed, and a restic repository writes each of its files once and never changes it, so that rule would in time delete data that live backups still need, silently, until a restore failed.  A file share has no such rule.  Mount one on the VM, set `BACKUP_RESTIC` to a folder on it, install restic, and make the host's key with `backup-key mint`.  The script checks every night that the folder really is on another machine's disk, so a share that has dropped is a failure and not a quiet copy onto the VM's own.

That has been seen once on a staging host on Azure, by the person who ran it: restic backing up into the mounted share, and a test site restored from it and right afterwards.  The share there is mounted with the storage account's key, with soft delete on and a delete lock set.  **Not seen there:** a restored site compared with the original by checksum, a whole host rebuilt from the share, or the recovery sheet used.  The same shape has been through two nights, a prune, a full read-back and a restore on a rehearsal host elsewhere, over SMB; [the tooling's notes](../../platform/README.md) say what that found, including a kernel package a stock image needed before it could mount a share.  The template does not make the share or mount it.

Two things to settle when you do.

**What the VM can do to the share.**  A share mounted with the storage account's key puts that key on the VM, and Microsoft's documentation says what the key is: complete access to the data in the account.  So whoever takes the VM can delete every backup on the share, and the usual guards do less than their names suggest.  Read from that documentation in December 2026, and not tried:

- *Soft delete* works on a whole share.  A deleted share can be brought back for the retention period, seven days unless you set more.  It does not bring back a file deleted inside a share, or a snapshot deleted on its own.
- *A delete lock* stops the account, and a share, being deleted through the management side.  It does not stop a client changing or deleting file data, and it does not stop a share being deleted with the account's key.  Soft delete is what covers that.
- *Share snapshots* do bring back files, and a mount of the share cannot write to them.  They are still data in the account.  The backup service puts a lease on the snapshots it takes, which the documentation describes as a guard against accidents.
- *A vaulted backup of the share*, kept by the backup service outside the account, is the one the documentation describes as still there if the source is deleted or compromised.

So soft delete and a lock are worth having and are not enough alone.  Scheduled snapshots cover a mistake, such as a bad prune.  A vaulted backup, or a second copy pulled by another machine, is what covers a VM that has been taken.  None of the last three has been set up or tried by this project.

**What a rebuilt VM needs.**  Whatever mounts the share is one more thing no backup holds.  With the account's key that is the key itself, which the storage account will show again to whoever administers it; the recovery sheet has a blank for where it is kept.  Changing the key unmounts the share on every host that used the old one.

The other way, restic writing straight to Blob Storage with the VM's identity, needs a second container with no deletion rule and the VM's identity given "Storage Blob Data Contributor" on it.  The tools are written for it and it has never been run.  Until `BACKUP_RESTIC` is set, this host backs up the way it always has, with AzCopy.

Port 80 must remain publicly reachable for HTTP-01 and redirect traffic.  SSH and TCP 10000 remain restricted to the supplied administrator CIDRs.

After deployment, record the outcome using the [acceptance record template](acceptance-record-template.md).
