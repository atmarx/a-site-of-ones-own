#!/usr/bin/env bash
set -Eeuo pipefail

readonly STATE_DIR='/var/lib/research-web-hosting'
readonly STAGING_ROOT='/home/.virtualmin-data/backup-staging'
readonly LOCK_FILE='/run/lock/virtualmin-blob-backup.lock'

exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
  echo 'Another Virtualmin backup is already running.' >&2
  exit 1
fi

source /etc/research-web-hosting.conf
: "${BACKUP_STORAGE_ACCOUNT:?Missing BACKUP_STORAGE_ACCOUNT}"
: "${BACKUP_CONTAINER:?Missing BACKUP_CONTAINER}"

timestamp=$(date -u +'%Y/%m/%d/%Y%m%dT%H%M%SZ')
staging_directory="${STAGING_ROOT}/$(date -u +'%Y%m%dT%H%M%SZ')"
destination="https://${BACKUP_STORAGE_ACCOUNT}.blob.core.windows.net/${BACKUP_CONTAINER}/${timestamp}/"

install -d -m 0700 "${STATE_DIR}" "${STAGING_ROOT}"
rm -f "${STATE_DIR}/last-backup-failed"

on_error() {
  local exit_code=$?
  date --iso-8601=seconds > "${STATE_DIR}/last-backup-failed"
  echo "Virtualmin backup failed; staging retained at ${staging_directory}." >&2
  exit "${exit_code}"
}
trap on_error ERR

# ------------------------------------------------------------------- restic --
# When BACKUP_RESTIC is set, each site goes to an encrypted repository of its
# own, and the platform's backup-sites does the work.  Its opening comment
# says how; backup-key is where the key comes from.  Nothing below this block
# is reached then.  What is below is the older way: a full copy of every
# site, every night.
if [[ -n "${BACKUP_RESTIC:-}" ]]; then
  restic_runner='/opt/research-web-hosting/bin/backup-sites'
  if [[ "${BACKUP_RESTIC}" == /* ]]; then
    # A folder is a backup only if it is on another machine's disk.
    restic_source=$(findmnt -n -o SOURCE --target "${BACKUP_RESTIC}" 2>/dev/null || true)
    if [[ -z "${restic_source}" \
          || "${restic_source}" == "$(findmnt -n -o SOURCE --target /home)" \
          || "${restic_source}" == "$(findmnt -n -o SOURCE --target /)" ]]; then
      echo "BACKUP_RESTIC is a folder on this host's own disk, or is not there: ${BACKUP_RESTIC}" >&2
      false
    fi
  fi
  if [[ ! -x "${restic_runner}" ]]; then
    echo "BACKUP_RESTIC is set and the platform's tools are not installed: ${restic_runner} is missing." >&2
    false
  fi
  domain_output=$(virtualmin list-domains --name-only 2>/dev/null || true)
  if [[ -z "${domain_output//[[:space:]]/}" ]]; then
    date --iso-8601=seconds > "${STATE_DIR}/last-backup-empty"
    echo 'No Virtualmin domains exist yet; no backup was created.'
    exit 0
  fi
  # backup-sites says what went wrong in its own words; nothing is added here.
  restic_status=0
  "${restic_runner}" || restic_status=$?
  if (( restic_status != 0 )); then
    date --iso-8601=seconds > "${STATE_DIR}/last-backup-failed"
    exit "${restic_status}"
  fi
  date --iso-8601=seconds > "${STATE_DIR}/last-backup-success"
  rm -f "${STATE_DIR}/last-backup-failed" "${STATE_DIR}/last-backup-empty" "${STATE_DIR}/backup-not-configured"
  echo "Every site sent to its own repository under ${BACKUP_RESTIC}"
  exit 0
fi
# --------------------------------------------------------------- end restic --

domain_output=$(virtualmin list-domains --name-only 2>/dev/null || true)
if [[ -z "${domain_output//[[:space:]]/}" ]]; then
  date --iso-8601=seconds > "${STATE_DIR}/last-backup-empty"
  echo 'No Virtualmin domains exist yet; no backup was created.'
  exit 0
fi

install -d -m 0700 "${staging_directory}"
virtualmin backup-domain \
  --dest "${staging_directory}/" \
  --all-domains \
  --all-features \
  --newformat \
  --all-virtualmin

# The host's own settings: everything this platform keeps in /etc.  Virtualmin
# knows nothing about these files, so its backup leaves them out, and a host
# rebuilt without them has its sites back but not its sign-in service, its
# list of switched-off plugins, or any memory of how it was set up.  They ride
# along as one more file.  Two of them hold secrets; so does every site's
# archive.  Whoever can read the backups can read both.
settings_list=$(find /etc -maxdepth 1 -type f -name 'research-web-hosting*' -printf '%P\n' | sort)
if [[ -n "${settings_list}" ]]; then
  # shellcheck disable=SC2086
  tar -czf "${staging_directory}/host-settings.tar.gz" -C /etc ${settings_list}
  chmod 0600 "${staging_directory}/host-settings.tar.gz"
fi

export AZCOPY_AUTO_LOGIN_TYPE=MSI
azcopy copy "${staging_directory}" "${destination}" --recursive=true
azcopy list "${destination}"

case "${staging_directory}" in
  "${STAGING_ROOT}"/*)
    rm -rf -- "${staging_directory}"
    ;;
  *)
    echo "Unsafe staging path; refusing cleanup: ${staging_directory}" >&2
    exit 1
    ;;
esac

date --iso-8601=seconds > "${STATE_DIR}/last-backup-success"
rm -f "${STATE_DIR}/last-backup-failed" "${STATE_DIR}/last-backup-empty"
echo "Virtualmin backup uploaded to ${destination}"

