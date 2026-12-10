from cbuild.util import layout as _layout

pkgname = "libaio"
pkgver = "0.3.113"
pkgrel = 0
build_style = "makefile"
make_check_target = "partcheck"  # full check needs root, e2fsprogs, mount, etc
hostmakedepends = ["pkgconf"]
makedepends = ["linux-headers"]
checkdepends = ["bash"]
pkgdesc = "Linux-native asynchronous I/O facility"
license = "LGPL-2.1-or-later"
url = "https://pagure.io/libaio"
# pagure.io answers its archive links with HTTP 404 (9 December 2026);
# Debian's orig tarball is git archive of the libaio-0.3.113 tag, byte for
# byte (checked against a clone of pagure's repository)
source = f"https://deb.debian.org/debian/pool/main/liba/libaio/libaio_{pkgver}.orig.tar.gz"
sha256 = "2c44d1c5fd0d43752287c9ae1eb9c023f04ef848ea8d4aafa46e9aedb678200b"
hardening = ["!ssp"]
if _layout.merged():
    # the Makefile has its own lower-case prefix, /usr by default
    make_install_args = ["prefix="]


@split("devel")
def _(self):
    return self.default_devel()
