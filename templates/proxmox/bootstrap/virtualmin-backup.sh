#!/usr/bin/env bash
set -Eeuo pipefail

# Nightly Virtualmin backup to a directory that lives on another machine:
# an NFS export, an SMB share, or any mount that is not this VM's own disk.

readonly STATE_DIR='/var/lib/research-web-hosting'
readonly STAGING_ROOT='/home/.virtualmin-data/backup-staging'
readonly LOCK_FILE='/run/lock/virtualmin-offhost-backup.lock'

exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
  echo 'Another Virtualmin backup is already running.' >&2
  exit 1
fi

BACKUP_DIRECTORY=''
BACKUP_RETENTION_DAYS='30'
source /etc/research-web-hosting.conf
: "${BACKUP_DIRECTORY:?Missing BACKUP_DIRECTORY in /etc/research-web-hosting.conf}"

run_stamp=$(date -u +'%Y%m%dT%H%M%SZ')
staging_directory="${STAGING_ROOT}/${run_stamp}"
destination="${BACKUP_DIRECTORY%/}/${run_stamp}"

install -d -m 0700 "${STATE_DIR}" "${STAGING_ROOT}"
rm -f "${STATE_DIR}/last-backup-failed"

on_error() {
  local exit_code=$?
  date --iso-8601=seconds > "${STATE_DIR}/last-backup-failed"
  echo "Virtualmin backup failed; any staging is retained under ${STAGING_ROOT}." >&2
  exit "${exit_code}"
}
trap on_error ERR

# If the share is not mounted, the directory is just a folder on the data disk.
# Writing there would look like a backup and protect nothing.
if ! mountpoint -q "${BACKUP_DIRECTORY}"; then
  echo "BACKUP_DIRECTORY is not a mounted filesystem: ${BACKUP_DIRECTORY}" >&2
  false
fi
backup_source=$(findmnt -n -o SOURCE --target "${BACKUP_DIRECTORY}")
home_source=$(findmnt -n -o SOURCE --target /home)
root_source=$(findmnt -n -o SOURCE --target /)
if [[ "${backup_source}" == "${home_source}" || "${backup_source}" == "${root_source}" ]]; then
  echo "BACKUP_DIRECTORY is on this host's own disk (${backup_source}); that is not an off-host backup." >&2
  false
fi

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

install -d -m 0700 "${destination}"
rsync -a --checksum "${staging_directory}/" "${destination}/"

staged_count=$(find "${staging_directory}" -type f | wc -l)
copied_count=$(find "${destination}" -type f | wc -l)
if [[ "${staged_count}" -eq 0 || "${staged_count}" -ne "${copied_count}" ]]; then
  echo "Backup copy is incomplete: ${staged_count} staged, ${copied_count} at ${destination}." >&2
  false
fi
ls -l "${destination}"

case "${staging_directory}" in
  "${STAGING_ROOT}"/*)
    rm -rf -- "${staging_directory}"
    ;;
  *)
    echo "Unsafe staging path; refusing cleanup: ${staging_directory}" >&2
    false
    ;;
esac

# Prune only directories this script names, and only after tonight's copy is
# known good.  Zero keeps everything.
if [[ "${BACKUP_RETENTION_DAYS}" =~ ^[0-9]+$ ]] && (( BACKUP_RETENTION_DAYS > 0 )); then
  find "${BACKUP_DIRECTORY%/}" -mindepth 1 -maxdepth 1 -type d \
    -name '20[0-9][0-9][0-9][0-9][0-9][0-9]T[0-9][0-9][0-9][0-9][0-9][0-9]Z' \
    -mtime "+${BACKUP_RETENTION_DAYS}" -print -exec rm -rf -- {} +
fi

date --iso-8601=seconds > "${STATE_DIR}/last-backup-success"
rm -f "${STATE_DIR}/last-backup-failed" "${STATE_DIR}/last-backup-empty"
echo "Virtualmin backup copied to ${destination}"
