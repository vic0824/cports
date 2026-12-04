# With the prefix-less target layout the build root keeps the Chimera
# layout, so programs would be compiled against its <paths.h>, whose macros
# (_PATH_DEFPATH, _PATH_VI, _PATH_VARRUN, ...) name /usr, /sbin and /var/run.
# A copy of the <paths.h> of Nonux's musl is put ahead of the build root's
# headers instead. The musl template checks that the copy stays the same as
# the header it installs.
#
# The directory goes in the environment rather than in CFLAGS: clang treats
# C_INCLUDE_PATH and CPLUS_INCLUDE_PATH like -isystem, they also reach build
# systems that drop CFLAGS, and they do not end up in the *-config scripts
# and .pc files that record the flags a package was built with.

import shutil

from cbuild.core import layout


def invoke(pkg):
    if not layout.merged() or pkg.stage == 0:
        return

    idir = pkg.statedir / "nonux-include"
    idir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(layout.include_dir() / "paths.h", idir)

    cdir = str(pkg.chroot_statedir / "nonux-include")
    for var in ("C_INCLUDE_PATH", "CPLUS_INCLUDE_PATH"):
        old = pkg.env.get(var)
        pkg.env[var] = f"{cdir}:{old}" if old else cdir
