from cbuild.util import layout as _layout

pkgname = "chimerautils"
pkgver = "15.1.2"
pkgrel = 4
build_style = "meson"
configure_args = [
    f"--libexecdir={_layout.path('lib/chimerautils')}",
    "-Dchimera_realpath=enabled",
]
hostmakedepends = ["flex", "byacc", "meson", "pkgconf"]
makedepends = [
    "acl-devel",
    "bzip2-devel",
    "libedit-devel",
    "libxo-devel",
    "musl-bsd-headers",
    "ncurses-devel",
    "openssl4-devel",
    "xz-devel",
    "zlib-ng-compat-devel",
]
# depend on llvm-runtimes to pull in post-transition layout
# since the provider versions are the same as libcxx etc
depends = ["base-files", "debianutils", "llvm-runtimes"]
if _layout.merged():
    # its shared libraries come from nonux-libcxx, found by soname (D-40)
    depends.remove("llvm-runtimes")
# compat
provides = [
    self.with_pkgver("musl-fts"),
    self.with_pkgver("musl-rpmatch"),
]
pkgdesc = "Chimera Linux userland"
license = "BSD-2-Clause"
url = "https://github.com/chimera-linux/chimerautils"
source = f"{url}/archive/refs/tags/v{pkgver}.tar.gz"
sha256 = "b03e279e0e291968852094ec2946329ac450c863eda909bed0b8a2e1baf884fe"
hardening = ["vis", "cfi"]
# no test suite
options = ["bootstrap", "!check"]

if self.stage > 0:
    makedepends += ["linux-headers", "zstd-devel"]
    configure_args += ["-Dtiny=enabled"]
    # don't bother in stage 0
    depends += [
        "cmd:systemd-tmpfiles!sd-tools",
        "cmd:systemd-sysusers!sd-tools",
    ]
else:
    makedepends += ["libxo-devel-static"]
    configure_args += ["-Dzstd=disabled"]


def init_configure(self):
    if self.stage > 0:
        return

    spath = str(self.bldroot_path / "usr/lib")

    # since meson translates all `-lfoo` into absolute paths to libraries,
    # and pkg-config's libdir is set to /usr/lib in this case, fool it
    # into giving out the correct paths to make meson happy
    self.env["PKG_CONFIG_LIBCRYPTO_LIBDIR"] = spath
    self.env["PKG_CONFIG_LIBEDIT_LIBDIR"] = spath


def post_install(self):
    # license
    self.install_license("LICENSE")
    # less
    self.uninstall("usr/bin/zless")
    self.uninstall("usr/share/man/man1/zless.1")
    # tiny tools
    tdest = "usr/lib/chimerautils/tiny"
    self.install_dir(tdest)
    for f in (self.destdir / "usr/bin").glob("*.tiny"):
        self.mv(f, self.destdir / tdest / f.stem)
    # etc files, handled with tmpfiles; moved before anything else goes
    # to /etc, since without /usr the tmpfiles.d and shells.d are there
    self.install_dir("usr/share/chimerautils")
    for f in (self.destdir / "etc").iterdir():
        self.mv(f, self.destdir / "usr/share/chimerautils")
    self.install_tmpfiles(_tmpfiles(self, "chimerautils.conf"))
    self.install_tmpfiles(
        _tmpfiles(self, "chimerautils-extra.conf"), name="chimerautils-extra"
    )
    # base shell
    self.install_shell(_layout.path("bin/sh"))


def _tmpfiles(self, name):
    src = self.files_path / name
    if not _layout.merged():
        return src
    # the copies of the /etc files are in /share/chimerautils
    out = self.cwd / "nonux" / name
    out.parent.mkdir(exist_ok=True)
    text = src.read_text().replace(" /usr/share/", " /share/")
    if name == "chimerautils-extra.conf":
        # tip and cu lock the serial line there; nothing else makes it
        text += "\n# lock files of tip and cu\nd /run/lock 1777 root root -\n"
    out.write_text(text)
    return out


@split("devel-man")
def _(self):
    # former conflicts with fts/rpmatch manpages
    self.replaces = ["man-pages-devel<6.9.1-r3"]
    return ["usr/share/man/man3"]


@split("devel")
def _(self):
    # compat
    self.provides = [
        self.with_pkgver("musl-fts-devel"),
        self.with_pkgver("musl-rpmatch-devel"),
    ]
    # explicitly non-lto
    self.options = ["ltostrip", "!splitstatic"]
    return self.default_devel()


@split("extra")
def _(self):
    self.subdesc = "additional tools"
    self.depends = [self.parent]

    return [
        "cmd:calendar",
        "cmd:cal",
        "cmd:compress",
        "cmd:cu",
        "cmd:ee",
        "cmd:ex",
        "cmd:fetch",
        "cmd:gencat",
        "cmd:indent",
        "cmd:locate*",
        "cmd:m4",
        "cmd:nc",
        "cmd:ncal",
        "cmd:nex",
        "cmd:nvi",
        "cmd:nview",
        "cmd:patch",
        "cmd:telnet",
        "cmd:tip",
        "cmd:uncompress",
        "cmd:vi",
        "cmd:view",
        "man:remote.5",
        "man:locate.updatedb.8",
        "man:updatedb.8",
        "usr/lib/chimerautils/locate.*",
        "usr/lib/tmpfiles.d/chimerautils-extra.conf",
        "usr/share/chimerautils/locate.rc",
        "usr/share/vi",
    ]
