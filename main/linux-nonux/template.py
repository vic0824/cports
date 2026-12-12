# Nonux kernel: Chimera's linux-lts with the changes in files/nonux.config
# (no initramfs, D-22 in the Nonux repository). Keep pkgver and sha256
# equal to main/linux-lts; the patches are linux-lts's (patches is a link).
from cbuild.util import layout as _layout

pkgname = "linux-nonux"
pkgver = "6.18.62"
pkgrel = 2
archs = ["x86_64"]
build_style = "linux_kernel"
# SPLIT_DBG=0: no debug package; modules are stripped and System.map and
# the unstripped vmlinux are not installed
configure_args = ["FLAVOR=nonux", f"RELEASE={pkgrel}", "SPLIT_DBG=0"]
make_dir = "build"
make_install_env = {"ZSTD_CLEVEL": "9"}
hostmakedepends = ["base-kernel-devel"]
pkgdesc = f"Linux kernel {pkgver[0 : pkgver.rfind('.')]}.x for Nonux"
license = "GPL-2.0-only"
url = "https://kernel.org"
source = f"https://cdn.kernel.org/pub/linux/kernel/v{pkgver[0]}.x/linux-{pkgver}.tar.xz"
sha256 = "490a7aedf1b355c565d3a6c05333ccccb5da82064eca46b590448a7099d7d651"
# no meaningful checking to be done
options = [
    "!ci",
    "!check",
    "!debug",
    "!strip",
    "!scanrundeps",
    "!scanshlibs",
    "!lto",
    "textrels",
    "execstack",
    "foreignelf",  # vdso32
]

if not _layout.merged():
    broken = "only for the layout without /usr (CBUILD_TARGET_PREFIX=/)"

# Chimera's configuration that files/nonux.config changes
_base_config = "linux-lts/files/config-x86_64.generic"
# linux-lts's pkgrel this package follows: Chimera bumps it when it changes
# the patches, which reach this package through the link; then bump pkgrel
# here too (tools/tests/test_kernel_config.py in the Nonux repository)
_lts_pkgrel = 0


def _parse_config(self, path):
    """CONFIG_ name -> line, for the setting lines of a kernel config."""
    opts = {}
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if line.startswith("CONFIG_") and "=" in line:
            name = line.partition("=")[0]
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            name = line[2:-11]
        elif line and (not line.startswith("#") or "CONFIG_" in line):
            # also "#CONFIG_X is not set" and the like, which would
            # otherwise be ignored as comments
            self.error(f"{path.name}:{n}: not a config line: {line}")
        else:
            continue
        if not name.isidentifier():
            self.error(f"{path.name}:{n}: bad option name: {line}")
        if name in opts:
            self.error(f"{path.name}:{n}: {name} is set twice")
        opts[name] = line
    return opts


def configure(self):
    from cbuild.util import linux

    base = self.template_path.parent / _base_config
    want = _parse_config(self, self.files_path / "nonux.config")
    have = _parse_config(self, base)
    names = {line: name for name, line in have.items()}
    lines = []
    for line in base.read_text().splitlines():
        name = names.get(line)
        lines.append(want.get(name, line) if name else line)
    lines += [want[n] for n in want if n not in have]
    (self.cwd / "config-x86_64").write_text("\n".join(lines) + "\n")

    # An option that becomes visible because of a change here (such as
    # DM_INIT once BLK_DEV_DM=y) is not in Chimera's config: oldconfig would
    # ask for it on a terminal and take its default without one, so the
    # laptop and GitHub could differ. Kconfig lists such options; each one
    # must be answered in files/nonux.config.
    scratch = self.cwd / "nonux-newconfig"
    scratch.mkdir()
    (scratch / ".config").write_text("\n".join(lines) + "\n")
    out = self.do(
        "make",
        "-s",
        "ARCH=x86",
        "LLVM=1",
        f"O={scratch.name}",
        "listnewconfig",
        capture_output=True,
    ).stdout.decode()
    self.rm(scratch, recursive=True)
    new = [ln for ln in out.splitlines() if ln.startswith("CONFIG_")]
    if new:
        self.error(
            "Kconfig would ask about: " + ", ".join(new),
            hint="set them in files/nonux.config",
        )

    linux.configure(self, self.configure_args, env=self.configure_env)

    # Kconfig drops a setting whose dependencies are not met; a driver that
    # silently becomes a module again would only show at boot
    got = _parse_config(self, self.cwd / self.make_dir / ".config")
    # (a symbol whose dependencies are unmet is left out of .config, which
    # is fine when it was to be "not set")
    lost = [want[n] for n in want if got.get(n, f"# {n} is not set") != want[n]]
    if lost:
        self.error(
            "Kconfig did not keep: " + ", ".join(lost),
            hint="fix files/nonux.config (a dependency is missing)",
        )


def install(self):
    env = {"CBUILD_BYPASS_STRIP_WRAPPER": "1"}
    env.update(self.make_env)
    env.update(self.make_install_env)
    self.do("chimera-buildkernel", "install", self.chroot_destdir, env=env)

    # chimera-buildkernel writes into usr/ whatever the layout; the paths
    # below are the real ones in the destdir, not translated
    dest = self.destdir.parent / self.pkgname
    mods = list((dest / "usr/lib/modules").iterdir())
    if len(mods) != 1:
        self.error(f"expected one kernel in usr/lib/modules, found {mods}")
    kdir = mods[0]
    if not (kdir / "modules.dep").is_file():
        self.error("depmod did not run at install time")
    # The modules are installed as they are, with the depmod files made at
    # build time: no apk-dist copy and no base-kernel scripts (D-29).
    # The headers for out-of-tree modules are not shipped yet, and with them
    # goes the module signing key made by this build (signing is not forced).
    (kdir / "build").unlink()
    self.rm(dest / "usr/src", recursive=True)
    (dest / "lib/modules").mkdir(parents=True)
    self.mv(kdir, dest / "lib/modules")
    for d in ["usr/lib/modules", "usr/lib", "usr"]:
        # fails if chimera-buildkernel installed anything else
        (dest / d).rmdir()
