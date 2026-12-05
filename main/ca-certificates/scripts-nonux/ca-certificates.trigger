#!/bin/sh

# Nonux version of ../ca-certificates.trigger, for the prefix-less layout

# pre-create emptydirs if needed
/bin/systemd-tmpfiles --create /etc/tmpfiles.d/ca-certificates.conf

# don't fail if it fails
/bin/update-ca-certificates || :
