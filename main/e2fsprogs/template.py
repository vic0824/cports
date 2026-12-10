from cbuild.util import layout as _layout

pkgname = "e2fsprogs"
pkgver = "1.47.4"
pkgrel = 0
build_style = "gnu_configure"
configure_args = [
    "--enable-elf-shlibs",
    "--enable-e2initrd-helper",
    "--enable-fuse2fs",
    "--enable-symlink-build",
    "--enable-symlink-install",
    "--enable-relative-symlinks",
    "--disable-rpath",
    "--disable-fsck",
    "--disable-uuidd",
    "--disable-libuuid",
    "--disable-libblkid",
    "e2fsprogs_cv_struct_st_flags=no",
    "MKDIR_P=mkdir -p",  # install-sh is buggy: it only creates one directory
]
if _layout.merged():
    # one prefix for everything (docs/hier.md); no udev rules: Chimera
    # removes 64-ext4.rules, and 96-e2scrub.rules starts a systemd unit
    configure_args += ["--with-root-prefix=", "--without-udev-rules-dir"]
else:
    configure_args += ["--with-root-prefix=/usr"]
# breaks build entirely
configure_gen = []
make_install_args = ["-j1", "install-libs"]
hostmakedepends = ["pkgconf", "texinfo"]
makedepends = [
    "fuse-devel",
    "linux-headers",
    "udev-devel",
    "util-linux-blkid-devel",
    "util-linux-uuid-devel",
]
checkdepends = ["bzip2", "perl"]
pkgdesc = "Ext2/3/4 file system utilities"
license = "GPL-2.0-or-later AND LGPL-2.1-or-later"
url = "https://e2fsprogs.sourceforge.net"
source = f"$(KERNEL_SITE)/kernel/people/tytso/e2fsprogs/v{pkgver}/e2fsprogs-{pkgver}.tar.xz"
sha256 = "fd5bf388cbdbe006a3d3b318d983b2948382440acc85a87f1e7d108653e8db0b"
options = ["etcfiles"]


def init_configure(self):
    # causes udevrulesdir to cross sysroot prefix otherwise
    self.env["PKG_CONFIG_FDO_SYSROOT_RULES"] = "1"


def post_install(self):
    if _layout.merged():
        # e2scrub needs bash and LVM snapshots and is run by systemd or
        # cron; e2initrd_helper is for an initramfs, which Nonux does
        # not have (D-22)
        for f in ["e2scrub", "e2scrub_all"]:
            self.uninstall(f"usr/bin/{f}")
            self.uninstall(f"usr/share/man/man8/{f}.8")
        self.uninstall("etc/e2scrub.conf")
        self.uninstall("usr/lib/e2initrd_helper")
        return
    # prevents udisks automount
    self.uninstall("usr/lib/udev/rules.d/64-ext4.rules")


@split("devel")
def _(self):
    self.depends += makedepends

    return self.default_devel(
        extra=[
            "usr/bin/compile_et",
            "usr/bin/mk_cmds",
            "usr/share/man/man1/compile_et.1",
            "usr/share/man/man1/mk_cmds.1",
            "usr/share/et",
            "usr/share/ss",
        ]
    )


@split("libs")
def _(self):
    return self.default_libs()


@split("fuse")
def _(self):
    self.pkgdesc = "Ext2/3/4 FUSE driver"
    self.depends += ["fuse"]
    # transitional
    self.provides = [self.with_pkgver("fuse2fs")]

    return [
        "usr/bin/fuse2fs",
        "usr/share/man/man1/fuse2fs.1",
    ]
