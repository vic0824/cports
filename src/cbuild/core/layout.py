"""Target filesystem layout.

By default packages are installed with the /usr prefix. Setting the
CBUILD_TARGET_PREFIX environment variable to "/" switches the *target*
layout to a prefix-less one (/bin, /lib, /include, /share).

Only the layout of the packages being produced changes; the build root
the packages are built in keeps its own layout, so absolute paths of
tools inside the build root must not go through this module.
"""

import os
import pathlib
import posixpath

_prefix = os.environ.get("CBUILD_TARGET_PREFIX", "/usr").rstrip("/")

if _prefix not in ("", "/usr"):
    raise RuntimeError("CBUILD_TARGET_PREFIX must be '/' or '/usr'")


def merged():
    """Whether the target layout has no /usr."""
    return _prefix == ""


def prefix():
    """The install prefix, as passed to build systems."""
    return _prefix or "/"


def path(sub=""):
    """Absolute target path of a prefix-relative directory."""
    return f"{_prefix}/{sub}" if sub else prefix()


def include_dir():
    """Headers put ahead of the build root's ones (see 003_nonux_include)."""
    from cbuild.core import paths

    return paths.cbuild() / "misc/nonux-include"


# Directories of package-provided defaults that would otherwise sit in
# /usr/lib with overrides in /etc. With no /usr there is a single location
# for each of them, in /etc, so there is no default/override cascade.
ETC_DIRS = (
    "binfmt.d",
    "depmod.d",
    "dinit.d",
    "modprobe.d",
    "modules-load.d",
    "profile.d",
    "shells.d",
    "sysctl.d",
    "sysusers.d",
    "tmpfiles.d",
    # udev's rules and hwdb sources (D-35)
    "udev/hwdb.d",
    "udev/rules.d",
)


def etc_dir(sub):
    """The directory of ETC_DIRS that a /usr/lib-relative path is in, if any."""
    for d in ETC_DIRS:
        if sub == d or sub.startswith(d + "/"):
            return d
    return None


def etc_default(sub):
    """Whether an /etc-relative path holds only package defaults of ETC_DIRS.

    "udev" is such a path when it has nothing but rules.d and hwdb.d.
    """
    if sub in ETC_DIRS:
        return True
    return any(d.startswith(sub + "/") for d in ETC_DIRS)


def _rel(s):
    if s == "usr":
        return "."
    if not s.startswith("usr/"):
        return s
    s = s[4:]
    if s.startswith("lib/") and etc_dir(s[4:]):
        return f"etc/{s[4:]}"
    return s


def rel(p):
    """Translate a destdir-relative path written for the /usr layout."""
    if not merged():
        return p
    if isinstance(p, pathlib.PurePath):
        return type(p)(_rel(os.fspath(p)))
    return _rel(p)


class DestPath(pathlib.PosixPath):
    """A destdir root that translates /usr-relative paths joined to it.

    Templates and hooks address files as destdir / "usr/bin/foo". With a
    prefix-less target layout the same expression resolves to "bin/foo".
    Only the root translates; derived paths are plain paths.
    """

    def with_segments(self, *segs):
        return pathlib.PosixPath(*segs)

    def _plain(self):
        return pathlib.PosixPath(self)

    def __truediv__(self, key):
        return self._plain() / rel(key)

    def joinpath(self, *segs):
        if segs:
            segs = (rel(segs[0]), *segs[1:])
        return self._plain().joinpath(*segs)

    def glob(self, pattern, **kw):
        return self._plain().glob(rel(pattern), **kw)

    def rglob(self, pattern, **kw):
        return self._plain().rglob(rel(pattern), **kw)

    @property
    def parent(self):
        return self._plain().parent


# Template fields that hold destdir-relative paths or patterns, written for
# the /usr layout like everything else in the templates.
PATH_FIELDS = (
    "broken_symlinks",
    "file_modes",
    "file_xattrs",
    "nopie_files",
    "nostrip_files",
    "protected_paths",
    "skip_dependencies",
)


def _abs(p):
    # absolute paths, such as trigger paths ("+" marks a recursive trigger)
    pre = "+" if p.startswith("+") else ""
    p = p.removeprefix("+")
    if not p.startswith("/"):
        return pre + p
    r = _rel(posixpath.normpath(p)[1:])
    return pre + ("/" if r == "." else f"/{r}")


def translate_fields(pkg):
    """Translate the path fields of a template or subpackage in place."""
    if not merged():
        return
    for fl in PATH_FIELDS:
        val = getattr(pkg, fl)
        if isinstance(val, dict):
            setattr(pkg, fl, {rel(k): v for k, v in val.items()})
        else:
            setattr(pkg, fl, [rel(v) for v in val])
    # trigger paths are absolute; duplicates can appear when /usr/lib/x.d
    # and /etc/x.d both become /etc/x.d
    pkg.triggers = list(dict.fromkeys(_abs(t) for t in pkg.triggers))


def move_etc_dirs(pkg):
    """Move package defaults that a build system put in /lib to /etc.

    Template helpers translate usr/lib/<dir> by themselves, but a build
    system that installs under its prefix writes the directories of
    ETC_DIRS to /lib/<dir> (udev's rules, which meson puts in
    ${prefix}/lib/udev/rules.d, D-35). Called after install and before
    post_install, so that post_install and the subpackages can name these
    files as usr/lib/<dir>/... as with the /usr layout.
    """
    if not merged():
        return
    lib = pkg.destdir / "lib"
    for d in ETC_DIRS:
        src = lib / d
        if src.is_symlink() or not src.is_dir():
            continue
        dst = pkg.destdir / "etc" / d
        for f in sorted(src.rglob("*")):
            if f.is_dir() and not f.is_symlink():
                continue
            to = dst / f.relative_to(src)
            if to.exists() or to.is_symlink():
                pkg.error(f"both lib/{d} and etc/{d} have {f.relative_to(src)}")
            to.parent.mkdir(parents=True, exist_ok=True)
            f.rename(to)
        # the emptied tree, then lib/udev and such if nothing else is left
        for f in sorted(src.rglob("*"), reverse=True):
            f.rmdir()
        src.rmdir()
        p = src.parent
        while p != lib and not any(p.iterdir()):
            p.rmdir()
            p = p.parent
