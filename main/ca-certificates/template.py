from cbuild.util import layout as _layout

pkgname = "ca-certificates"
pkgver = "20261020"
pkgrel = 0
build_style = "makefile"
make_use_env = True
hostmakedepends = ["openssl3", "perl"]
makedepends = ["openssl3-devel"]
depends = ["debianutils", "openssl3"]
# replace the openssl implementation
provides = ["openssl-c_rehash=4"]
triggers = [
    "/usr/share/ca-certificates",
    "/etc/ssl/certs",
    "/etc/ca-certificates/update.d",
]
pkgdesc = "Common CA certificates for SSL/TLS"
license = "GPL-2.0-or-later AND MPL-2.0"
url = "https://gitlab.alpinelinux.org/alpine/ca-certificates"
source = f"{url}/-/archive/{pkgver}/ca-certificates-{pkgver}.tar.gz"
sha256 = "1b9fb5a2972d2ff452a7d9b46a11f40914e20181b702c61191d2f1171758058f"
compression = "deflate"
# no tests
options = ["!check"]


def pre_install(self):
    self.install_dir("usr/bin")
    self.install_link("usr/sbin", "bin")


def _nonux_relocate(self):
    # the Makefile installs to fixed /usr paths, which the destdir does not
    # translate: move them to the prefix-less layout
    raw = self.destdir.parent / self.pkgname / "usr"
    for sub, dest in [("bin", "bin"), ("sbin", "bin"), ("share", "share")]:
        if not (raw / sub).is_dir():
            continue
        self.install_dir(dest)
        for f in (raw / sub).iterdir():
            self.mv(f, self.destdir / dest)
        (raw / sub).rmdir()
    # usr/local only holds empty directories; anything else is unexpected
    self.rm(raw / "local", recursive=True, force=True)
    raw.rmdir()


def _nonux_text(self, src):
    # the same file with the paths of the prefix-less layout
    out = self.cwd / "nonux" / src.name
    out.parent.mkdir(exist_ok=True)
    out.write_text(src.read_text().replace("/usr/", "/"))
    out.chmod(src.stat().st_mode)
    return out


def post_install(self):
    files = {
        f: self.files_path / f for f in ("c_rehash.update", "tmpfiles.conf")
    }
    if _layout.merged():
        _nonux_relocate(self)
        files = {f: _nonux_text(self, p) for f, p in files.items()}

    cpath = self.destdir / "usr/share/ca-certificates"
    # static ca-certificates.conf
    with open(cpath / "ca-certificates.conf", "w") as ofile:
        for f in sorted(cpath.rglob("*.crt")):
            ofile.write(str(f.relative_to(cpath)))
            ofile.write("\n")

    self.install_file(
        files["c_rehash.update"],
        "usr/share/ca-certificates",
        mode=0o755,
    )
    self.install_tmpfiles(files["tmpfiles.conf"])
    if not _layout.merged():
        self.uninstall("usr/local")
    self.uninstall("usr/sbin")
