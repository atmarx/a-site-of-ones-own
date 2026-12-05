#!/usr/bin/env bash
set -Euo pipefail

# Verify a bootstrapped host against the baseline in the host specification.
#
#   sudo ./verify.sh host                 on the VM: guest and storage checks
#   ./verify.sh ports <address>           from an administrator's machine
#   ./verify.sh ports <address> outside   from a machine that is NOT in ADMIN_SOURCE_CIDRS
#
# Add the word "edge" to either port check when the host sits behind a front
# door (WEB_SOURCE_CIDRS was set): the web ports must then be closed to you.
#
# Every check runs; the exit status is the number of failures.

failures=0
pass() { printf 'ok    %s\n' "$1"; }
fail() { printf 'FAIL  %s\n' "$1"; failures=$((failures + 1)); }
note() { printf 'note  %s\n' "$1"; }
check() {
  local label=$1
  shift
  if "$@" >/dev/null 2>&1; then pass "${label}"; else fail "${label}"; fi
}

verify_host() {
  if [[ ${EUID} -ne 0 ]]; then
    echo 'Host checks need root (sudo).' >&2
    exit 2
  fi
  local state=/var/lib/research-web-hosting
  local service home_line listener data_disk data_partition

  check 'bootstrap completed' test -f "${state}/bootstrap-complete"
  check 'no bootstrap failure marker' test ! -f "${state}/bootstrap-failed"

  if [[ $(getenforce 2>/dev/null) == Permissive ]]; then
    pass 'SELinux is Permissive (the documented Virtualmin baseline)'
  else
    fail "SELinux is $(getenforce 2>/dev/null || echo unknown), expected Permissive"
  fi

  home_line=$(findmnt -rn -o SOURCE,FSTYPE,OPTIONS /home || true)
  if [[ "${home_line}" == */vg_webdata-lv_webdata\ xfs\ * ]]; then
    pass '/home is XFS on vg_webdata/lv_webdata'
  else
    fail "/home is not the expected data volume: ${home_line:-not mounted}"
  fi
  if [[ "${home_line}" == *usrquota* && "${home_line}" == *grpquota* ]]; then
    pass 'user and group quotas are active on /home'
  else
    fail 'user and group quotas are not active on /home'
  fi
  check 'MariaDB data is bind-mounted from the data volume' mountpoint -q /var/lib/mysql
  check 'data volume ownership marker present' test -f /home/.research-web-hosting-volume

  data_disk=''
  if [[ -r /etc/research-web-hosting.conf ]]; then
    data_disk=$(sed -n 's/^DATA_DISK=//p' /etc/research-web-hosting.conf)
  fi
  if [[ -n "${data_disk}" && -b "${data_disk}" ]]; then
    data_disk=$(readlink -f "${data_disk}")
    if [[ "${data_disk}" =~ [0-9]$ ]]; then data_partition="${data_disk}p1"; else data_partition="${data_disk}1"; fi
    if [[ $(pvs --noheadings -o vg_name "${data_partition}" 2>/dev/null | xargs) == vg_webdata ]]; then
      pass "the configured data disk (${data_disk}) backs vg_webdata"
    else
      fail "the configured data disk (${data_disk}) does not back vg_webdata"
    fi
  else
    fail 'the configured data disk is missing or not a block device'
  fi

  check 'Virtualmin GPL virtual-server module installed' rpm -q webmin-virtual-server
  check 'Virtualmin Nginx modules installed' rpm -q webmin-virtualmin-nginx webmin-virtualmin-nginx-ssl
  check 'nginx configuration is valid' nginx -t

  for service in nginx mariadb php-fpm webmin nftables; do
    check "service active: ${service}" systemctl is-active --quiet "${service}"
  done
  check 'nftables loads at boot' systemctl is-enabled --quiet nftables.service
  # A failed unit is how a broken nightly job shows itself, so the list has to
  # be empty when all is well, or nobody will look at it.
  local failed_units
  failed_units=$(systemctl --failed --no-legend --plain 2>/dev/null | awk '{ print $1 }' | paste -sd' ' || true)
  if [[ -n "${failed_units}" ]]; then
    fail "units in a failed state: ${failed_units}"
  else
    pass 'no unit is in a failed state'
  fi
  check 'the guest firewall table is loaded' nft list table inet research_web_hosting
  # Capture first, then search.  With pipefail, a search that stops reading at
  # its first match can make the command feeding it look like it failed.
  local tables input_chain listeners
  if tables=$(nft list tables 2>/dev/null); then
    if grep -q 'webmin_profile' <<< "${tables}"; then
      fail "Virtualmin's wide-open hosting firewall profile is loaded"
    else
      pass "Virtualmin's hosting firewall profile is not loaded"
    fi
  else
    fail 'the firewall tables could not be listed'
  fi
  input_chain=$(nft list chain inet research_web_hosting input 2>/dev/null || true)
  if grep -q 'policy drop' <<< "${input_chain}"; then
    pass 'inbound traffic is dropped unless a rule admits it'
  else
    fail 'the inbound firewall chain does not default to drop'
  fi
  for service in httpd.service cockpit.service cockpit.socket postfix dovecot named proftpd spamassassin spamd clamd; do
    if systemctl is-active --quiet "${service}"; then
      fail "unwanted service is active: ${service}"
    fi
  done
  pass 'no mail, DNS, FTP, Apache or Cockpit service is active'

  if listeners=$(ss -lntup); then
    if grep -Eq ':(21|25|53|110|143|465|587|993|995|9090)[[:space:]]' <<< "${listeners}"; then
      fail 'an unwanted service port is listening'
    else
      pass 'no unwanted service port is listening'
    fi
  else
    fail 'listening ports could not be listed'
  fi

  while IFS= read -r listener; do
    case "${listener}" in
      127.*:3306|'[::1]':3306) ;;
      *) fail "MariaDB is listening beyond loopback: ${listener}" ;;
    esac
  done < <(ss -H -lnt 'sport = :3306' | awk '{ print $4 }')
  pass 'MariaDB listener check ran'

  check 'sshd refuses passwords' bash -c "sshd -T | grep -qx 'passwordauthentication no'"
  check 'sshd refuses root' bash -c "sshd -T | grep -qx 'permitrootlogin no'"
  check 'web server answers on loopback' curl --silent --output /dev/null --max-time 10 http://127.0.0.1/
  check 'Virtualmin panel answers on loopback' timeout 5 bash -c '</dev/tcp/127.0.0.1/10000'
  check 'disk-growth service enabled' systemctl is-enabled --quiet grow-research-web-data.service

  if [[ -f "${state}/backup-not-configured" ]]; then
    fail 'NO OFF-HOST BACKUP IS CONFIGURED (no destination was given at bootstrap)'
  else
    check 'nightly backup timer enabled' systemctl is-enabled --quiet virtualmin-offhost-backup.timer
    if [[ -f "${state}/last-backup-failed" ]]; then
      fail "the last backup failed at $(cat "${state}/last-backup-failed")"
    elif [[ -f "${state}/last-backup-success" ]]; then
      pass "last successful backup: $(cat "${state}/last-backup-success")"
    else
      note 'no backup has run yet'
    fi
  fi

  note "$(grep -E '^PRETTY_NAME=' /etc/os-release | cut -d= -f2- | tr -d '"'), kernel $(uname -r)"
  note "sites on this host: $(virtualmin list-domains --no-alias --name-only 2>/dev/null | grep -c . || true)"
}

port_open() {
  timeout "${3:-4}" bash -c "</dev/tcp/$1/$2" >/dev/null 2>&1
}

verify_ports() {
  local address=${1:-}
  local vantage=${2:-admin}
  local placement=${3:-}
  local port expected
  if [[ "${vantage}" == edge ]]; then
    vantage=admin
    placement=edge
  fi
  if [[ -z "${address}" ]]; then
    echo 'Usage: verify.sh ports <address> [outside] [edge]' >&2
    exit 2
  fi
  # From an administrator's network SSH and the panel answer.  From anywhere
  # else, only the web ports do.
  local -A wanted=([25]=closed [53]=closed [80]=open [443]=open [3306]=closed [9090]=closed)
  if [[ "${vantage}" == outside ]]; then
    wanted[22]=closed
    wanted[10000]=closed
  else
    wanted[22]=open
    wanted[10000]=open
  fi
  if [[ "${placement}" == edge ]]; then
    wanted[80]=closed
    wanted[443]=closed
  fi
  for port in 22 25 53 80 443 3306 9090 10000; do
    expected=${wanted[${port}]}
    if port_open "${address}" "${port}"; then
      if [[ "${expected}" == open ]]; then pass "TCP ${port} reachable"; else fail "TCP ${port} is reachable and should not be"; fi
    else
      if [[ "${expected}" == closed ]]; then
        pass "TCP ${port} blocked"
      elif [[ "${port}" == 443 ]]; then
        fail 'TCP 443 is not reachable and should be (expected on a host with no sites yet: nothing listens there until the first one exists)'
      else
        fail "TCP ${port} is not reachable and should be"
      fi
    fi
  done
}

case "${1:-}" in
  host) verify_host ;;
  ports) verify_ports "${2:-}" "${3:-admin}" "${4:-}" ;;
  *)
    sed -n '4,13p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac

if (( failures > 0 )); then
  printf '\n%d check(s) failed.\n' "${failures}"
else
  printf '\nAll checks passed.\n'
fi
exit "${failures}"
