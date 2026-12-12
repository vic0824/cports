# Nonux's own boot services (decision D-18b). The files are those of the
# services/ directory of the Nonux repository, of which this cports is a
# submodule: "files" is a link to it (D-33).
from cbuild.util import layout as _layout

pkgname = "nonux-services"
pkgver = "0.1.0"
pkgrel = 3
depends = [
    "chimerautils",
    "dinit",
    "dinit-chimera",
    "e2fsprogs",
    # /bin/modprobe, which the kernel runs (CONFIG_MODPROBE_PATH)
    "kmod",
    "mdadm",
    "nyagetty",
    "sd-tools",
    "shadow",
    "udev",
    "util-linux-mount",
]
pkgdesc = "Nonux boot services"
license = "BSD-2-Clause"
url = "https://github.com/vic0824/-Nonux"
options = ["etcfiles", "!splitdinit"]
# provided by dinit
broken_symlinks = ["usr/bin/init"]

if not _layout.merged():
    broken = "only for the Nonux layout (CBUILD_TARGET_PREFIX=/)"


def install(self):
    fp = self.files_path
    if not (fp / "dinit.d").is_dir():
        self.error(
            "files/ does not lead to the services of the Nonux repository",
            hint="build from the cports submodule of the Nonux repository",
        )
    for f in sorted((fp / "dinit.d").iterdir()):
        self.install_service(f, enable=(f.name == "getty-tty1"))
    # optional storage layers (lvm2's lvm, D-36) link their service here;
    # fsck waits for them
    self.install_file(fp / "storage.d/.keep", "usr/lib/dinit.d/storage.d")
    self.install_file(fp / "dinit/environment", "etc/dinit")
    for f in sorted((fp / "sysctl.d").iterdir()):
        self.install_file(f, "usr/lib/sysctl.d")
    self.install_tmpfiles(fp / "tmpfiles.d/nonux-services.conf")
    for f in sorted((fp / "lib").iterdir()):
        self.install_file(f, "usr/lib/nonux-services", mode=0o755)
    # the kernel runs /bin/init by itself, with no init= option (D-31)
    self.install_dir("usr/bin")
    self.install_link("usr/bin/init", "dinit")
    # the license of the Nonux repository, next to services/
    self.install_license(fp / "../LICENSE")
