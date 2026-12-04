#!/bin/sh

# Nonux version of ../base-shells.trigger: shells are registered only in
# /etc/shells.d (H-10), and the shells are in /bin.

export PATH=/bin

set -e

# remove old shells db
rm -f /etc/shells /etc/shells.tmp
# none exist
[ -d "/etc/shells.d" ] || exit 0

echo "Regenerating /etc/shells..."

for shell in /etc/shells.d/*; do
    shp="$(readlink $shell || :)"
    if [ -n "$shp" -a -x "$shp" ]; then
        case "$shp" in
            /*)
                echo "${shp}" >> /etc/shells.tmp
                ;;
        esac
    fi
done

[ -f /etc/shells.tmp ] || exit 0
sort -u /etc/shells.tmp > /etc/shells
rm -f /etc/shells.tmp

:
