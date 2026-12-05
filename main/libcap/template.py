from cbuild.util import layout as _layout

pkgname = "libcap"
pkgver = "2.78"
pkgrel = 0
build_style = "makefile"
# the build writes these into libcap.pc, the install uses them as paths
_dirs = [
    f"PKGCONFIGDIR={_layout.path('lib/pkgconfig')}",
    f"SBINDIR={_layout.path('bin')}",
    f"LIBDIR={_layout.path('lib')}",
]
if _layout.merged():
    # with prefix set, Make.Rules derives the header directory from
    # exec_prefix: empty, it gives /include (and no "//" in libcap.pc)
    _dirs += ["prefix=/", "exec_prefix="]
else:
    _dirs += ["exec_prefix=/usr"]
make_build_args = ["GOLANG=no"]
make_install_args = [*_dirs, "RAISE_SETFCAP=no"]
if _layout.merged():
    make_build_args += _dirs
make_check_target = "test"
make_use_env = True
hostmakedepends = ["pkgconf", "perl"]
makedepends = ["attr-devel", "linux-headers"]
pkgdesc = "POSIX.1e capabilities suite"
license = "GPL-2.0-only"
url = "http://sites.google.com/site/fullycapable"
source = (
    f"$(KERNEL_SITE)/libs/security/linux-privs/libcap2/libcap-{pkgver}.tar.xz"
)
sha256 = "0d621e562fd932ccf67b9660fb018e468a683d7b827541df27813228c996bb11"


def init_configure(self):
    eargs = [
        "CC=" + self.get_tool("CC"),
        "BUILD_CC=" + self.get_tool("CC", target="host"),
    ]
    self.make_build_args += eargs
    self.make_check_args += eargs


@split("devel")
def _(self):
    self.depends += ["linux-headers"]
    return self.default_devel()


@split("progs")
def _(self):
    return self.default_progs()
