#!/bin/sh

export PATH=/bin

for x in "$@"; do
    case "$x" in
        *rules.d*)
            if [ -S /run/udev/control ]; then
                    /bin/udevadm control --reload || :
            fi
            ;;
        *hwdb.d*)
            echo "Updating udev hwdb..."
            /bin/udev-hwdb update || :
            ;;
    esac
done
