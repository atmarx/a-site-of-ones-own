#!/bin/sh
# How big are the WordPress sites on this Linux machine?
#
#     sudo ./wordpress-site-sizes.sh /var/www        (or wherever they live)
#     sudo ./wordpress-site-sizes.sh /home 4         (look four folders down)
#
# For someone deciding whether this platform fits the sites they host today.
# It finds each WordPress install under a folder by its wp-config.php, adds up
# its files, and says how much of that is uploads.  It reads sizes and names
# only.  It opens no file, changes nothing, and sends nothing anywhere.
#
# It writes one line per site to wordpress-site-sizes.csv in the current
# folder and prints a summary.  Needs GNU find and du, which any ordinary
# Linux has.  Sizes are what the files hold, not the room they take on disk.
#
# A site whose wp-config.php was moved above its web folder is measured from
# where that file is.  A WordPress inside another WordPress's folder is
# counted twice: once alone, once as part of the outer one.
#
# The CSV names each site's folder.  If you share the numbers, the names can
# stay with you.
#
# On a host that already runs this platform you do not need this: list-sites
# shows what each site uses beside its limit.

set -eu

root=${1:?"Say where the sites live: $0 FOLDER [DEPTH]"}
depth=${2:-3}
out=wordpress-site-sizes.csv

megabytes() {
    # The bytes held by every file under each folder given, as whole MB.
    find "$@" -type f -printf '%s\n' 2>/dev/null | awk '{ sum += $1 } END { printf "%d", (sum + 524288) / 1048576 }'
}

echo 'Site,TotalMB,UploadsMB,Files,Over64MB,BiggestMB' > "$out"

find "$root" -maxdepth "$((depth + 1))" -type f -name wp-config.php 2>/dev/null | sort | while IFS= read -r config; do
    site=$(dirname "$config")
    uploads=$site/wp-content/uploads
    total=$(megabytes "$site")
    files=$(find "$site" -type f 2>/dev/null | wc -l)
    if [ -d "$uploads" ]; then
        up=$(megabytes "$uploads")
        over=$(find "$uploads" -type f -size +64M 2>/dev/null | wc -l)
        biggest=$(find "$uploads" -type f -printf '%s\n' 2>/dev/null | sort -n | tail -1 | awk '{ printf "%d", ($1 + 524288) / 1048576 }')
    else
        up=0 over=0 biggest=0
    fi
    # A folder name with a comma or a quote in it would break the file.
    name=$(basename "$site" | tr ',"' '__')
    echo "$name,$total,$up,$files,$over,${biggest:-0}" >> "$out"
done

sites=$(($(wc -l < "$out") - 1))
if [ "$sites" -eq 0 ]; then
    echo "No wp-config.php found under $root within $depth folders.  Try a larger depth." >&2
    rm -f "$out"
    exit 1
fi

tail -n +2 "$out" | sort -t, -k2,2n | awk -F, '
    { total[NR] = $2; all += $2; uploads += $3
      if ($2 > 1024) over1++; if ($2 > 2048) over2++; if ($5 > 0) big++ }
    END {
        median = total[int((NR - 1) / 2) + 1]
        place = int(0.9 * NR); if (place < 0.9 * NR) place++
        printf "%d sites, %d MB in all, %d MB of it uploads.\n", NR, all, uploads
        printf "Half are at or under %d MB.  Nine in ten are at or under %d MB.  The largest is %d MB.\n", median, total[place], total[NR]
        printf "Over 1 GB: %d.  Over 2 GB: %d.  With an upload over 64 MB: %d.\n", over1, over2, big
    }'
echo "One line per site is in $out."
