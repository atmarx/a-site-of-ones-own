#!/usr/bin/env bash
set -Eeuo pipefail

# Provider-neutral bootstrap for a Rocky Linux VM with one raw data disk.
# Proven on Proxmox VE; nothing below asks the hypervisor for anything.
#
#   sudo ./virtualmin-bootstrap.sh ./bootstrap.env
#
# The first run copies this script, its two helpers and the settings file into
# place, then hands the work to a systemd unit so it survives the SSH session.

readonly STATE_DIR='/var/lib/research-web-hosting'
readonly SETTINGS_FILE="${STATE_DIR}/bootstrap.env"
readonly LOG_FILE='/var/log/research-web-hosting-bootstrap.log'
readonly COMPLETE_MARKER="${STATE_DIR}/bootstrap-complete"
readonly FAILED_MARKER="${STATE_DIR}/bootstrap-failed"
readonly SERVICE_SCRIPT='/usr/local/sbin/research-web-hosting-bootstrap'

install_bootstrap_service() {
  local supplied_settings=${1:-}
  local source_directory
  local helper
  source_directory=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

  if [[ ${EUID} -ne 0 ]]; then
    echo 'Run this script as root (sudo).' >&2
    exit 1
  fi
  if [[ -z "${supplied_settings}" || ! -f "${supplied_settings}" ]]; then
    echo 'Usage: virtualmin-bootstrap.sh <settings file>   (see bootstrap.env.example)' >&2
    exit 1
  fi
  for helper in grow-data-disk.sh virtualmin-backup.sh; do
    if [[ ! -f "${source_directory}/${helper}" ]]; then
      echo "Missing helper beside this script: ${helper}" >&2
      exit 1
    fi
  done

  install -d -m 0700 "${STATE_DIR}"
  install -m 0600 "${supplied_settings}" "${SETTINGS_FILE}"
  install -m 0700 "$0" "${SERVICE_SCRIPT}"
  install -m 0700 "${source_directory}/grow-data-disk.sh" /usr/local/sbin/grow-research-web-data
  install -m 0700 "${source_directory}/virtualmin-backup.sh" /usr/local/sbin/backup-virtualmin-offhost

  cat > /etc/systemd/system/virtualmin-bootstrap.service <<'UNIT'
[Unit]
Description=Provision the Research Web Hosting Virtualmin server
Wants=network-online.target
After=network-online.target cloud-final.service

[Service]
Type=oneshot
Environment=RWH_BOOTSTRAP_SERVICE=1
ExecStart=/usr/local/sbin/research-web-hosting-bootstrap
RemainAfterExit=yes
TimeoutStartSec=90min

[Install]
WantedBy=multi-user.target
UNIT

  systemctl daemon-reload
  systemctl enable virtualmin-bootstrap.service
  systemctl start --no-block virtualmin-bootstrap.service
}

if [[ "${RWH_BOOTSTRAP_SERVICE:-0}" != '1' ]]; then
  install_bootstrap_service "${1:-}"
  echo 'Bootstrap started.  Follow it with:  sudo tail -f /var/log/research-web-hosting-bootstrap.log'
  exit 0
fi

install -d -m 0700 "${STATE_DIR}"
touch "${LOG_FILE}"
chmod 0600 "${LOG_FILE}"
exec > >(tee -a "${LOG_FILE}" | systemd-cat -t virtualmin-bootstrap) 2>&1

on_error() {
  local exit_code=$?
  printf 'Bootstrap failed at line %s with exit code %s\n' "${BASH_LINENO[0]}" "${exit_code}"
  date --iso-8601=seconds > "${FAILED_MARKER}"
  exit "${exit_code}"
}
trap on_error ERR

if [[ -f "${COMPLETE_MARKER}" ]]; then
  echo 'Bootstrap has already completed; refusing to reinstall Virtualmin.'
  exit 0
fi
rm -f "${FAILED_MARKER}"

require_expected_value() {
  local value=$1
  local label=$2
  if [[ -z "${value}" || "${value}" == REPLACE_WITH_* ]]; then
    echo "Missing deployment value in the settings file: ${label}" >&2
    return 1
  fi
}

HOST_FQDN=''
ADMIN_USERNAME=''
ADMIN_SOURCE_CIDRS=''
DATA_DISK=''
WEB_SOURCE_CIDRS=''
BACKUP_DIRECTORY=''
BACKUP_SFTP=''
BACKUP_RESTIC=''
BACKUP_SFTP_KEY='/root/.ssh/id_backup_ed25519'
BACKUP_RETENTION_DAYS='30'
# shellcheck source=/dev/null
source "${SETTINGS_FILE}"

require_expected_value "${HOST_FQDN}" HOST_FQDN
require_expected_value "${ADMIN_USERNAME}" ADMIN_USERNAME
require_expected_value "${ADMIN_SOURCE_CIDRS}" ADMIN_SOURCE_CIDRS
require_expected_value "${DATA_DISK}" DATA_DISK

# A name like /dev/sdb can move between boots.  Formatting the wrong disk is
# not recoverable, so only a stable udev path is accepted.
if [[ "${DATA_DISK}" != /dev/disk/by-id/* && "${DATA_DISK}" != /dev/disk/by-path/* ]]; then
  echo "DATA_DISK must be a stable path under /dev/disk/by-id or /dev/disk/by-path: ${DATA_DISK}" >&2
  exit 1
fi
if [[ ! "${BACKUP_RETENTION_DAYS}" =~ ^[0-9]+$ ]]; then
  echo "BACKUP_RETENTION_DAYS must be a whole number: ${BACKUP_RETENTION_DAYS}" >&2
  exit 1
fi

echo "Starting Virtualmin bootstrap for ${HOST_FQDN}"
date --iso-8601=seconds
cat /etc/os-release
uname -a

hostnamectl set-hostname "${HOST_FQDN}"
private_ipv4=$(ip -4 route get 1.1.1.1 | awk '{ for (i = 1; i <= NF; i++) if ($i == "src") { print $(i + 1); exit } }')
short_hostname=${HOST_FQDN%%.*}
if [[ -n "${private_ipv4}" ]] && ! grep -Fq "${HOST_FQDN}" /etc/hosts; then
  printf '%s %s %s\n' "${private_ipv4}" "${HOST_FQDN}" "${short_hostname}" >> /etc/hosts
fi

dnf install -y \
  cloud-utils-growpart \
  curl \
  jq \
  lvm2 \
  nvme-cli \
  parted \
  policycoreutils-python-utils \
  rsync \
  xfsprogs

udevadm settle

resolve_data_disk() {
  local attempt
  for attempt in $(seq 1 30); do
    if [[ -b "${DATA_DISK}" ]]; then
      readlink -f "${DATA_DISK}"
      return 0
    fi
    sleep 2
    udevadm trigger
    udevadm settle
  done
  echo "The data disk did not appear at ${DATA_DISK}." >&2
  return 1
}

data_disk=$(resolve_data_disk)
if [[ ! -b "${data_disk}" ]]; then
  echo "Resolved data disk path is not a block device: ${data_disk}" >&2
  exit 1
fi

# Refuse the disk the operating system is running from, whatever the settings
# file says.
root_source=$(findmnt -n -o SOURCE /)
root_disks=$(lsblk -n -s -o PATH,TYPE "${root_source}" | awk '$2 == "disk" { print $1 }')
if grep -Fxq "${data_disk}" <<< "${root_disks}"; then
  echo "DATA_DISK resolves to the operating system disk (${data_disk}); refusing to continue." >&2
  exit 1
fi

if [[ "${data_disk}" =~ [0-9]$ ]]; then
  data_partition="${data_disk}p1"
else
  data_partition="${data_disk}1"
fi

echo "The data disk resolves to ${data_disk}; expected partition is ${data_partition}"
lsblk -o NAME,PATH,SIZE,TYPE,FSTYPE,MOUNTPOINTS "${data_disk}"

new_data_volume=false
if [[ ! -b "${data_partition}" ]]; then
  if [[ $(lsblk -nr -o TYPE "${data_disk}" | grep -c '^part$' || true) -ne 0 ]]; then
    echo "The data disk has an unexpected partition layout; refusing to modify ${data_disk}." >&2
    exit 1
  fi
  # Captured first, then tested: with pipefail, a reader that stops at the
  # first line can make the whole pipeline look as if it found nothing, and
  # "found nothing" here means "safe to format".
  existing_signatures=$(wipefs --noheadings "${data_disk}")
  if [[ -n "${existing_signatures//[[:space:]]/}" ]]; then
    echo "The data disk contains an unexpected signature; refusing to format ${data_disk}." >&2
    wipefs "${data_disk}"
    exit 1
  fi

  parted --script --align optimal "${data_disk}" \
    mklabel gpt \
    mkpart primary 1MiB 100% \
    set 1 lvm on
  partprobe "${data_disk}"
  udevadm settle

  if [[ ! -b "${data_partition}" ]]; then
    echo "Partition ${data_partition} was not created." >&2
    exit 1
  fi

  pvcreate --yes "${data_partition}"
  vgcreate vg_webdata "${data_partition}"
  lvcreate --name lv_webdata --extents 100%FREE vg_webdata
  mkfs.xfs -L VM_DATA /dev/vg_webdata/lv_webdata
  new_data_volume=true
else
  existing_vg=$(pvs --noheadings -o vg_name "${data_partition}" 2>/dev/null | xargs || true)
  if [[ "${existing_vg}" != 'vg_webdata' ]]; then
    echo "Existing partition ${data_partition} is not the expected vg_webdata PV." >&2
    exit 1
  fi
  vgchange -ay vg_webdata
  if [[ ! -b /dev/vg_webdata/lv_webdata ]]; then
    echo 'Expected logical volume /dev/vg_webdata/lv_webdata is missing.' >&2
    exit 1
  fi
  if [[ $(blkid -s TYPE -o value /dev/vg_webdata/lv_webdata) != 'xfs' ]]; then
    echo 'Existing lv_webdata does not contain XFS; refusing to continue.' >&2
    exit 1
  fi
fi

temporary_mount='/mnt/research-web-hosting-data'
install -d -m 0755 "${temporary_mount}"
mount /dev/vg_webdata/lv_webdata "${temporary_mount}"

volume_marker="${temporary_mount}/.research-web-hosting-volume"
if [[ "${new_data_volume}" == true ]]; then
  rsync -aHAX /home/ "${temporary_mount}/"
  cat > "${volume_marker}" <<EOF
schema=1
volume_group=vg_webdata
logical_volume=lv_webdata
created=$(date --iso-8601=seconds)
EOF
  chmod 0600 "${volume_marker}"
elif [[ ! -f "${volume_marker}" ]]; then
  echo 'Existing data volume lacks the expected ownership marker; refusing to mount it.' >&2
  umount "${temporary_mount}"
  exit 1
fi

# Preserve the administrator's SSH access when attaching a known existing data disk
# to a replacement OS disk.
if [[ -d "/home/${ADMIN_USERNAME}" ]]; then
  install -d "${temporary_mount}/${ADMIN_USERNAME}"
  rsync -aHAX --ignore-existing "/home/${ADMIN_USERNAME}/" "${temporary_mount}/${ADMIN_USERNAME}/"
fi
umount "${temporary_mount}"

filesystem_uuid=$(blkid -s UUID -o value /dev/vg_webdata/lv_webdata)
if [[ -z "${filesystem_uuid}" ]]; then
  echo 'Unable to read the lv_webdata filesystem UUID.' >&2
  exit 1
fi

cp -a /etc/fstab "${STATE_DIR}/fstab.before-data-mount"
if ! grep -Eq "^[[:space:]]*UUID=${filesystem_uuid}[[:space:]]+/home[[:space:]]" /etc/fstab; then
  printf 'UUID=%s /home xfs defaults,noatime,uquota,gquota,nofail 0 0\n' "${filesystem_uuid}" >> /etc/fstab
fi
if ! mountpoint -q /home; then
  mount /home
fi

if [[ ! -f "/home/${ADMIN_USERNAME}/.ssh/authorized_keys" ]]; then
  echo 'Admin authorized_keys was not preserved on the data volume.' >&2
  exit 1
fi
chmod 0700 "/home/${ADMIN_USERNAME}/.ssh"
chmod 0600 "/home/${ADMIN_USERNAME}/.ssh/authorized_keys"
chown -R "${ADMIN_USERNAME}:${ADMIN_USERNAME}" "/home/${ADMIN_USERNAME}/.ssh"

install -d -m 0750 /home/.virtualmin-data/mysql
install -d -m 0755 /var/lib/mysql
mysql_bind_line='/home/.virtualmin-data/mysql /var/lib/mysql none bind,x-systemd.requires-mounts-for=/home,nofail 0 0'
if ! grep -Fqx "${mysql_bind_line}" /etc/fstab; then
  printf '%s\n' "${mysql_bind_line}" >> /etc/fstab
fi
if ! mountpoint -q /var/lib/mysql; then
  mount /var/lib/mysql
fi

semanage fcontext -a -t mysqld_db_t '/home/.virtualmin-data/mysql(/.*)?' 2>/dev/null || \
  semanage fcontext -m -t mysqld_db_t '/home/.virtualmin-data/mysql(/.*)?'
restorecon -RF /home
restorecon -RF /var/lib/mysql

findmnt /home
findmnt /var/lib/mysql
xfs_quota -x -c 'state' /home
mount_options=$(findmnt -n -o OPTIONS /home)
if [[ "${mount_options}" != *usrquota* || "${mount_options}" != *grpquota* ]]; then
  echo "XFS user/group quotas are not active on /home: ${mount_options}" >&2
  exit 1
fi

cat > /etc/ssh/sshd_config.d/60-research-web-hosting.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
EOF
sshd -t
systemctl reload sshd

if ! rpm -q webmin-virtual-server >/dev/null 2>&1; then
  virtualmin_installer='/root/virtualmin-install.sh'
  curl -fsSL https://download.virtualmin.com/virtualmin-install -o "${virtualmin_installer}"
  chmod 0700 "${virtualmin_installer}"
  sha256sum "${virtualmin_installer}" | tee "${STATE_DIR}/virtualmin-installer.sha256"
  /bin/sh "${virtualmin_installer}" \
    --bundle LEMP \
    --type mini \
    --branch stable \
    --hostname "${HOST_FQDN}" \
    --yes \
    --no-banner
else
  echo 'Virtualmin is already installed; the installer will not be rerun.'
fi

if ! rpm -q webmin-virtual-server >/dev/null 2>&1; then
  echo 'The Virtualmin GPL virtual-server module was not installed.' >&2
  exit 1
fi
if ! rpm -q webmin-virtualmin-nginx webmin-virtualmin-nginx-ssl >/dev/null 2>&1; then
  echo 'The Virtualmin Nginx website modules were not installed.' >&2
  exit 1
fi

# Virtualmin disables SELinux persistently on Enterprise Linux. Preserve its
# non-enforcing runtime expectation while retaining labels and audit visibility.
sed -ri 's/^SELINUX=.*/SELINUX=permissive/' /etc/selinux/config

for unwanted_service in \
  httpd.service \
  cockpit.service \
  cockpit.socket \
  postfix.service \
  dovecot.service \
  named.service \
  proftpd.service \
  spamassassin.service \
  spamd.service \
  clamd.service \
  clamav-daemon.service; do
  unit_listed=$(systemctl list-unit-files "${unwanted_service}" --no-legend 2>/dev/null || true)
  if [[ -n "${unit_listed//[[:space:]]/}" ]]; then
    systemctl disable --now "${unwanted_service}" || true
  fi
done

cat > /etc/my.cnf.d/90-research-web-hosting-bind.cnf <<'EOF'
[mysqld]
bind-address=127.0.0.1
EOF
systemctl restart mariadb

# Virtualmin 8 removes firewalld and installs nftables with a "hosting" profile
# that opens mail, DNS, FTP, SSH and the panel to every address.  This host runs
# none of the first three and admits the last two only from named networks, so
# the profile is replaced outright.  This file is the whole guest firewall.
admin_elements=''
IFS=',' read -r -a administrator_cidrs <<< "${ADMIN_SOURCE_CIDRS}"
for administrator_cidr in "${administrator_cidrs[@]}"; do
  if [[ ! "${administrator_cidr}" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}/[0-9]{1,2}$ ]]; then
    echo "Invalid IPv4 administrator CIDR: ${administrator_cidr}" >&2
    exit 1
  fi
  admin_elements+="${admin_elements:+, }${administrator_cidr}"
done

# Web traffic comes from anywhere unless the host sits behind a front door,
# in which case only the front door needs to reach it.
web_rule='tcp dport { 80, 443 } accept'
web_set=''
if [[ -n "${WEB_SOURCE_CIDRS}" ]]; then
  web_elements=''
  IFS=',' read -r -a web_cidrs <<< "${WEB_SOURCE_CIDRS}"
  for web_cidr in "${web_cidrs[@]}"; do
    if [[ ! "${web_cidr}" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}(/[0-9]{1,2})?$ ]]; then
      echo "Invalid IPv4 web source: ${web_cidr}" >&2
      exit 1
    fi
    web_elements+="${web_elements:+, }${web_cidr}"
  done
  web_rule='ip saddr @web_sources tcp dport { 80, 443 } accept'
  web_set="set web_sources {
		type ipv4_addr
		flags interval
		elements = { ${web_elements} }
	}
"
fi

if ! rpm -q nftables >/dev/null 2>&1; then
  dnf install -y nftables
fi
firewalld_listed=$(systemctl list-unit-files firewalld.service --no-legend 2>/dev/null || true)
if [[ -n "${firewalld_listed//[[:space:]]/}" ]]; then
  systemctl disable --now firewalld.service || true
fi

nftables_file='/etc/sysconfig/nftables.conf'
nftables_candidate="${STATE_DIR}/nftables.conf.candidate"
if [[ -f "${nftables_file}" && ! -f "${STATE_DIR}/nftables.conf.before-bootstrap" ]]; then
  cp -a "${nftables_file}" "${STATE_DIR}/nftables.conf.before-bootstrap"
fi
cat > "${nftables_candidate}" <<NFT
# Written by the Research Web Hosting bootstrap.  This is the whole guest
# firewall: web traffic (from anywhere, or only from the front door if one was
# named), SSH and the Virtualmin panel only from the administrator networks,
# everything else dropped.
flush ruleset

table inet research_web_hosting {
	set admin_sources {
		type ipv4_addr
		flags interval
		elements = { ${admin_elements} }
	}

	${web_set}
	chain input {
		type filter hook input priority filter; policy drop;
		ct state established,related accept
		ct state invalid drop
		iif "lo" accept
		meta l4proto { icmp, ipv6-icmp } accept
		${web_rule}
		ip saddr @admin_sources tcp dport { 22, 10000 } accept
		ip6 daddr fe80::/64 udp dport 546 accept
	}

	chain forward {
		type filter hook forward priority filter; policy drop;
	}

	chain output {
		type filter hook output priority filter; policy accept;
	}
}
NFT
# Check the file before it replaces anything; a syntax error here must not
# leave the host with no rules or the wrong ones.
nft --check --file "${nftables_candidate}"
install -m 0600 "${nftables_candidate}" "${nftables_file}"
rm -f "${nftables_candidate}"
systemctl enable nftables.service
nft --file "${nftables_file}"
systemctl restart nftables.service
if ! nft list table inet research_web_hosting >/dev/null; then
  echo 'The guest firewall table did not load.' >&2
  exit 1
fi
# Banning addresses needs a running fail2ban to re-create its own table after
# the flush above.
if systemctl is-enabled --quiet fail2ban.service 2>/dev/null; then
  systemctl restart fail2ban.service || true
fi

cat > /etc/research-web-hosting.conf <<SETTINGS
DATA_DISK=${DATA_DISK}
BACKUP_DIRECTORY=${BACKUP_DIRECTORY}
BACKUP_SFTP=${BACKUP_SFTP}
BACKUP_RESTIC=${BACKUP_RESTIC}
BACKUP_SFTP_KEY=${BACKUP_SFTP_KEY}
BACKUP_RETENTION_DAYS=${BACKUP_RETENTION_DAYS}
SETTINGS
chmod 0600 /etc/research-web-hosting.conf

cat > /etc/systemd/system/grow-research-web-data.service <<'UNIT'
[Unit]
Description=Grow the Research Web Hosting LVM data volume when its disk expands
After=local-fs.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/grow-research-web-data

[Install]
WantedBy=multi-user.target
UNIT

cat > /etc/systemd/system/virtualmin-offhost-backup.service <<'UNIT'
[Unit]
Description=Back up Virtualmin domains to the off-host backup directory
Wants=network-online.target
After=network-online.target remote-fs.target mariadb.service

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/backup-virtualmin-offhost
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=7
UNIT

cat > /etc/systemd/system/virtualmin-offhost-backup.timer <<'UNIT'
[Unit]
Description=Nightly Virtualmin backup schedule

[Timer]
OnCalendar=*-*-* 03:17:00
RandomizedDelaySec=30m
Persistent=true

[Install]
WantedBy=timers.target
UNIT

systemctl daemon-reload
systemctl enable grow-research-web-data.service

# Off-host backup is part of the contract, so its absence is recorded where the
# verification script and the acceptance record will both find it.
if [[ -n "${BACKUP_RESTIC}" ]]; then
  # restic comes from EPEL, which the panel's installer has switched on.
  dnf install -y restic
  restic version | tee "${STATE_DIR}/restic-version.txt"
fi
if [[ -n "${BACKUP_DIRECTORY}" || -n "${BACKUP_SFTP}" || -n "${BACKUP_RESTIC}" ]]; then
  systemctl enable --now virtualmin-offhost-backup.timer
  rm -f "${STATE_DIR}/backup-not-configured"
  if [[ -n "${BACKUP_RESTIC}" ]]; then
    echo 'BACKUP_RESTIC is set.  The nightly backup will fail until the platform tools are installed'
    echo 'and this host has a backup key: sudo /opt/research-web-hosting/bin/backup-key mint'
  fi
else
  date --iso-8601=seconds > "${STATE_DIR}/backup-not-configured"
  echo 'WARNING: no backup destination was given.  No nightly backup is scheduled on this host.'
fi

nginx -t

for required_service in nginx mariadb php-fpm webmin nftables; do
  if ! systemctl is-active --quiet "${required_service}"; then
    echo "Required service is not active: ${required_service}" >&2
    systemctl status "${required_service}" --no-pager || true
    exit 1
  fi
done

for unwanted_service in httpd.service cockpit.service cockpit.socket postfix dovecot named proftpd spamassassin spamd clamd; do
  if systemctl is-active --quiet "${unwanted_service}"; then
    echo "Unwanted service is active: ${unwanted_service}" >&2
    exit 1
  fi
done

# Capture first, then search: with pipefail, a search that stops at its first
# match can make the pipeline look failed and this check look passed.
listening_sockets=$(ss -lntup)
if grep -Eq ':(21|25|53|110|143|465|587|993|995|9090)[[:space:]]' <<< "${listening_sockets}"; then
  echo 'An unwanted public-facing service port is listening.' >&2
  printf '%s\n' "${listening_sockets}"
  exit 1
fi

while IFS= read -r mariadb_listener; do
  case "${mariadb_listener}" in
    127.*:3306|'[::1]':3306)
      ;;
    *)
      echo "MariaDB is listening beyond loopback: ${mariadb_listener}" >&2
      ss -lntup
      exit 1
      ;;
  esac
done < <(ss -H -lnt 'sport = :3306' | awk '{ print $4 }')

virtualmin check-config | tee "${STATE_DIR}/virtualmin-check-config.log" || \
  echo 'Virtualmin reported a configuration warning; review the saved log during handoff.'

# The panel's installer starts one of its own helpers before the program the
# helper runs has been put in place, and leaves it marked as failed.  A host
# with any failed unit calls itself "degraded", which would have the
# after-boot check report a fault on a machine that has none.
if systemctl is-failed --quiet lookup-domain.service 2>/dev/null; then
  systemctl restart lookup-domain.service || true
fi

# The installer also makes and removes a site named for the host itself, and a
# helper unit of that site fails as it is stopped.  Its unit file is then
# deleted, and the failure stays on the books until the next restart.  A
# failed unit that no longer exists is not a fault anyone can act on, so it is
# cleared.  A failed unit that does exist is left alone to be seen.
while read -r failed_unit failed_load _; do
  if [[ "${failed_load}" == 'not-found' ]]; then
    systemctl reset-failed "${failed_unit}" || true
  fi
done < <(systemctl list-units --failed --all --no-legend --plain 2>/dev/null || true)

date --iso-8601=seconds > "${COMPLETE_MARKER}"
rm -f "${FAILED_MARKER}"
echo 'Research Web Hosting Virtualmin bootstrap completed successfully.'
