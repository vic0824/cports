from cbuild.util import layout as _layout

pkgname = "lvm2"
pkgver = "2.03.43"
pkgrel = 1
build_style = "gnu_configure"
configure_args = [
    "--enable-editline",
    "--enable-pkgconfig",
    "--enable-fsadm",
    "--enable-dmeventd",
    "--enable-cmdlib",
    "--enable-udev_sync",
    "--enable-udev_rules",
    "--enable-static_link",
    "--disable-selinux",
    "--with-symvers=no",
    "--with-thin=internal",
    "--with-thin-check=/usr/bin/thin_check",
    "--disable-thin_check_needs_check",
    "--with-thin-dump=/usr/bin/thin_dump",
    "--with-thin-repair=/usr/bin/thin_repair",
    "--with-thin-restore=/usr/bin/thin_restore",
    "--with-cache-check=/usr/bin/cache_check",
    "--disable-cache_check_needs_check",
    "--with-cache-dump=/usr/bin/cache_dump",
    "--with-cache-repair=/usr/bin/cache_repair",
    "--with-cache-restore=/usr/bin/cache_restore",
    "--with-dmeventd-path=/usr/bin/dmeventd",
    "--with-libexecdir=/usr/lib",
    "--with-usrsbindir=/usr/bin",
    "--with-udevdir=/usr/lib/udev/rules.d",
    "--with-default-pid-dir=/run",
    "--with-default-dm-run-dir=/run",
    "--with-default-run-dir=/run/lvm",
    "--with-default-locking-dir=/run/lock/lvm",
]
if _layout.merged():
    # no /usr (docs/hier.md): programs in /bin, lvm2's internal programs
    # in /lib/lvm2, the udev rules in /etc/udev/rules.d (D-35)
    configure_args = [
        a
        for a in configure_args
        if not a.startswith(
            (
                "--with-thin-",
                "--with-cache-",
                "--with-dmeventd-path=",
                "--with-libexecdir=",
                "--with-usrsbindir=",
                "--with-udevdir=",
            )
        )
    ]
    for _t in ["thin", "cache"]:
        for _c in ["check", "dump", "repair", "restore"]:
            configure_args += [f"--with-{_t}-{_c}=/bin/{_t}_{_c}"]
    configure_args += [
        "--with-dmeventd-path=/bin/dmeventd",
        # found by configure in the build root's /usr/bin otherwise
        "--with-vdo-format=/bin/vdoformat",
        "--with-libexecdir=/lib/lvm2",
        "--with-usrsbindir=/bin",
        "--with-udevdir=/etc/udev/rules.d",
        # lvm loads the device-mapper targets it needs (raid, thin, ...);
        # configure looks for modprobe in the build root, which has none
        "ac_cv_path_MODPROBE_CMD=/bin/modprobe",
    ]
configure_gen = []
make_dir = "."
hostmakedepends = ["gsed", "pkgconf", "bash"]
makedepends = [
    "dinit-chimera",
    "libaio-devel",
    "libaio-devel-static",
    "libatomic-chimera-devel-static",
    "libedit-devel",
    "libedit-devel-static",
    "linux-headers",
    "llvm-runtimes-devel-static",
    "musl-devel-static",
    "ncurses-devel",
    "ncurses-devel-static",
    "udev-devel",
    "udev-devel-static",
    "util-linux-blkid-devel",
    "util-linux-blkid-devel-static",
]
depends = ["bash", "jq", "nvme-cli", "ugetopt"]
if _layout.merged():
    # the bash scripts and what they run go to lvm2-scripts (below)
    depends = []
renames = ["lvm2-extra"]
pkgdesc = "Logical Volume Manager"
license = "GPL-2.0-only AND LGPL-2.1-only"
url = "https://sourceware.org/lvm2"
source = (
    f"https://mirrors.kernel.org/sourceware/lvm2/releases/LVM2.{pkgver}.tgz"
)
sha256 = "d87ec0dac9061f1fa58ebced5c6b1360c87d4c5cd7b455dc0ebe1d3f036920d7"
# the tests are full of scary gnuisms + don't work rootless
options = ["etcfiles", "!check"]
# otherwise we're in for a world of pain
exec_wrappers = [("/usr/bin/gsed", "sed")]

if not self.has_lto(force=True):
    # udev static library weirdness
    makedepends += ["libcap-devel-static"]
    configure_args += ["LIBS=-lcap"]


def pre_install(self):
    self.install_dir("usr/bin")
    self.install_link("usr/sbin", "bin")


def post_install(self):
    if _layout.merged():
        # dmeventd after the system is up (nonux-services) instead of
        # Chimera's targets; lvmetad is gone since lvm2 2.03; no initramfs
        # (D-22)
        self.install_service(self.template_path / "files-nonux/dmeventd")
        # lvm2 is optional (D-36): its own boot service, which fsck waits
        # for through the storage.d directory of nonux-services
        self.install_service(self.template_path / "files-nonux/lvm")
        self.install_dir("usr/lib/dinit.d/storage.d")
        self.install_link("usr/lib/dinit.d/storage.d/lvm", "../lvm")
        self.install_tmpfiles(self.files_path / "lvm2.conf")
        self.uninstall("usr/sbin")
        return

    self.install_service(self.files_path / "dmeventd")
    self.install_service(self.files_path / "lvmetad")
    self.install_tmpfiles(self.files_path / "lvm2.conf")

    self.install_initramfs(self.files_path / "dmsetup.hook", name="dmsetup")
    self.install_initramfs(self.files_path / "lvm2.hook", name="lvm2")

    self.uninstall("usr/sbin")


@split("devel")
def _(self):
    # rest ist tracked by udev
    self.depends += ["linux-headers"]
    self.renames = ["device-mapper-devel"]

    return [
        "usr/lib/pkgconfig/devmapper*.pc",
        "usr/include/libdevmapper*.h",
        "usr/include/lvm2cmd.h",
        "usr/lib/liblvm2cmd.so",
        "usr/lib/libdevmapper.so",
        "usr/lib/libdevmapper-event.so",
        "usr/lib/libdevmapper-event-lvm2.so",
        "usr/lib/*.a",
    ]


@split("scripts", _layout.merged())
def _(self):
    # Nonux keeps bash out of the base system: lvm2's bash scripts, and
    # jq, nvme-cli and getopt, which only they use, come with this package
    self.subdesc = "bash scripts"
    self.depends = [self.parent, "bash", "jq", "nvme-cli", "ugetopt"]

    files = []
    for f in [
        "blkdeactivate",
        "fsadm",
        "lvm_import_vdo",
        "lvmdump",
        "lvmpersist",
    ]:
        files += [f"usr/bin/{f}", f"usr/share/man/man8/{f}.8"]
    return [*files, "usr/lib/lvm2/lvresize_fs_helper"]


@split("static-bin")
def _(self):
    self.subdesc = "static binaries"

    return ["usr/bin/*.static"]


@split("dm")
def _(self):
    self.subdesc = "Device Mapper"
    self.renames = ["device-mapper"]

    files = [
        "usr/lib/dinit.d/dmeventd",
        "usr/bin/dm*",
        "usr/lib/libdevmapper*.so*",
        "usr/lib/liblvm2cmd.so.*",
        "usr/lib/device-mapper",
        "usr/lib/udev/rules.d/10-dm.rules",
        "usr/lib/udev/rules.d/13-dm-disk.rules",
        "usr/lib/udev/rules.d/95-dm-notify.rules",
        "usr/share/initramfs-tools/hooks/dmsetup",
        "usr/share/man/man8/dm*",
    ]
    if _layout.merged():
        files.remove("usr/share/initramfs-tools/hooks/dmsetup")
    return files
