#!/usr/bin/env bash
set -Eeuo pipefail

# Nightly Virtualmin backup to somewhere that is not this machine.  Three
# kinds of somewhere are supported; set one in /etc/research-web-hosting.conf.
#
#   BACKUP_RESTIC      a place restic keeps encrypted repositories, one for
#                      each site: sftp:user@host:/path, azure:container:/path,
#                      or a folder mounted from another machine.  Only what
#                      changed is sent each night.  Needs the platform's tools
#                      and a backup key (backup-key mint).  With sftp, the
#                      key in BACKUP_SFTP_KEY is the one used.
#
#   BACKUP_DIRECTORY   a directory mounted from another machine: NFS, SMB, or
#                      any mount that is not this VM's own disk.
#
#   BACKUP_SFTP        user@host:/path on a machine that accepts SFTP, with
#                      BACKUP_SFTP_KEY naming the private key to use.  Only
#                      the file-transfer protocol is used, never a remote
#                      shell, so it works against an account that is locked
#                      to SFTP inside a chroot.  That is the kind of account
#                      a backup target ought to hand out.
#
# With the last two the backup is made locally first, copied, counted at the
# far end, and only then is the local copy removed and anything old pruned.

readonly STATE_DIR='/var/lib/research-web-hosting'
readonly STAGING_ROOT='/home/.virtualmin-data/backup-staging'
readonly LOCK_FILE='/run/lock/virtualmin-offhost-backup.lock'
readonly STAMP_PATTERN='^20[0-9]{6}T[0-9]{6}Z$'

exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
  echo 'Another Virtualmin backup is already running.' >&2
  exit 1
fi

BACKUP_DIRECTORY=''
BACKUP_SFTP=''
BACKUP_RESTIC=''
BACKUP_SFTP_KEY='/root/.ssh/id_backup_ed25519'
BACKUP_RETENTION_DAYS='30'
source /etc/research-web-hosting.conf
destinations=0
for destination_setting in "${BACKUP_DIRECTORY}" "${BACKUP_SFTP}" "${BACKUP_RESTIC}"; do
  if [[ -n "${destination_setting}" ]]; then
    destinations=$((destinations + 1))
  fi
done
if (( destinations == 0 )); then
  echo 'No backup destination is set: BACKUP_RESTIC, BACKUP_DIRECTORY or BACKUP_SFTP in /etc/research-web-hosting.conf.' >&2
  exit 1
fi
if (( destinations > 1 )); then
  echo 'More than one of BACKUP_RESTIC, BACKUP_DIRECTORY and BACKUP_SFTP is set.  Choose one.' >&2
  exit 1
fi

run_stamp=$(date -u +'%Y%m%dT%H%M%SZ')
staging_directory="${STAGING_ROOT}/${run_stamp}"

install -d -m 0700 "${STATE_DIR}" "${STAGING_ROOT}"
rm -f "${STATE_DIR}/last-backup-failed"

on_error() {
  local exit_code=$?
  date --iso-8601=seconds > "${STATE_DIR}/last-backup-failed"
  echo "Virtualmin backup failed; any staging is retained under ${STAGING_ROOT}." >&2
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

# ------------------------------------------------------------- SFTP helpers --

sftp_target=''
sftp_path=''
if [[ -n "${BACKUP_SFTP}" ]]; then
  if [[ ! "${BACKUP_SFTP}" =~ ^([A-Za-z0-9._-]+@[A-Za-z0-9._-]+):(/[A-Za-z0-9._/-]*)$ ]]; then
    echo "BACKUP_SFTP must look like user@host:/path, not: ${BACKUP_SFTP}" >&2
    false
  fi
  sftp_target=${BASH_REMATCH[1]}
  sftp_path=${BASH_REMATCH[2]%/}
fi

# Run a batch of SFTP commands read from standard input.
# RWH_SFTP_COMMAND replaces the connection for testing against a local
# sftp-server; it is not a setting for production use.
sftp_batch() {
  if [[ -n "${RWH_SFTP_COMMAND:-}" ]]; then
    # shellcheck disable=SC2086
    ${RWH_SFTP_COMMAND} -b -
  else
    sftp -q -i "${BACKUP_SFTP_KEY}" \
      -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes \
      -b - "${sftp_target}"
  fi
}

# List the names in a remote directory, one per line.  Empty if it is empty.
sftp_names() {
  printf 'ls -1 %s\n' "$1" | sftp_batch 2>/dev/null | grep -v '^sftp> ' | sed 's|.*/||' || true
}

# ------------------------------------------------------- is it really remote --

if [[ -n "${BACKUP_DIRECTORY}" ]]; then
  # If the share is not mounted, the directory is just a folder on the data
  # disk.  Writing there would look like a backup and protect nothing.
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
else
  if [[ -z "${RWH_SFTP_COMMAND:-}" && ! -r "${BACKUP_SFTP_KEY}" ]]; then
    echo "The backup key is missing: ${BACKUP_SFTP_KEY}" >&2
    false
  fi
  # Find out the far end is there before spending ten minutes on a backup.
  if ! printf 'ls -1 %s\n' "${sftp_path:-/}" | sftp_batch >/dev/null 2>&1; then
    echo "Cannot list ${sftp_path:-/} on ${sftp_target} over SFTP." >&2
    false
  fi
fi

# ------------------------------------------------------------ make the backup --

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

staged_count=$(find "${staging_directory}" -type f | wc -l)
if [[ "${staged_count}" -eq 0 ]]; then
  echo 'The backup produced no files.' >&2
  false
fi

# ---------------------------------------------------------------- copy it out --

if [[ -n "${BACKUP_DIRECTORY}" ]]; then
  destination="${BACKUP_DIRECTORY%/}/${run_stamp}"
  install -d -m 0700 "${destination}"
  rsync -a --checksum "${staging_directory}/" "${destination}/"
  copied_count=$(find "${destination}" -type f | wc -l)
else
  destination="${sftp_target}:${sftp_path}/${run_stamp}"
  {
    printf 'mkdir %s/%s\n' "${sftp_path}" "${run_stamp}"
    find "${staging_directory}" -maxdepth 1 -type f -print0 | sort -z | while IFS= read -r -d '' file; do
      printf 'put "%s" "%s/%s/%s"\n' "${file}" "${sftp_path}" "${run_stamp}" "$(basename -- "${file}")"
    done
  } | sftp_batch >/dev/null
  copied_count=$(sftp_names "${sftp_path}/${run_stamp}" | grep -c . || true)
fi

if [[ "${staged_count}" -ne "${copied_count}" ]]; then
  echo "Backup copy is incomplete: ${staged_count} staged, ${copied_count} at ${destination}." >&2
  false
fi

case "${staging_directory}" in
  "${STAGING_ROOT}"/*)
    rm -rf -- "${staging_directory}"
    ;;
  *)
    echo "Unsafe staging path; refusing cleanup: ${staging_directory}" >&2
    false
    ;;
esac

# ---------------------------------------------------------------------- prune --
# Only runs this script named, only after tonight's copy is known good, and
# never tonight's.  Zero keeps everything.

if [[ "${BACKUP_RETENTION_DAYS}" =~ ^[0-9]+$ ]] && (( BACKUP_RETENTION_DAYS > 0 )); then
  cutoff=$(date -u -d "${BACKUP_RETENTION_DAYS} days ago" +'%Y%m%dT%H%M%SZ')
  if [[ -n "${BACKUP_DIRECTORY}" ]]; then
    mapfile -t runs < <(find "${BACKUP_DIRECTORY%/}" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort)
  else
    mapfile -t runs < <(sftp_names "${sftp_path:-/}" | sort)
  fi
  for run in "${runs[@]}"; do
    # A run's name is its date, so age is read from the name, not from a
    # timestamp the far end may not preserve.
    if [[ ! "${run}" =~ ${STAMP_PATTERN} || "${run}" == "${run_stamp}" || ! "${run}" < "${cutoff}" ]]; then
      continue
    fi
    echo "Pruning ${run}"
    if [[ -n "${BACKUP_DIRECTORY}" ]]; then
      rm -rf -- "${BACKUP_DIRECTORY%/}/${run}"
    else
      # SFTP has no recursive delete.  A run is a flat folder of files, so
      # remove each file and then the folder.
      {
        sftp_names "${sftp_path}/${run}" | while IFS= read -r name; do
          [[ -n "${name}" ]] && printf 'rm "%s/%s/%s"\n' "${sftp_path}" "${run}" "${name}"
        done
        printf 'rmdir %s/%s\n' "${sftp_path}" "${run}"
      } | sftp_batch >/dev/null
    fi
  done
fi

date --iso-8601=seconds > "${STATE_DIR}/last-backup-success"
rm -f "${STATE_DIR}/last-backup-failed" "${STATE_DIR}/last-backup-empty" "${STATE_DIR}/backup-not-configured"
echo "Virtualmin backup copied to ${destination} (${copied_count} files)"
