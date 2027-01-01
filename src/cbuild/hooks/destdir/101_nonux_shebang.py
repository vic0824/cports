# With the prefix-less layout every program is in /bin: a script that starts
# with #!/usr/bin/perl or #!/usr/bin/env perl could not be run. This hook
# rewrites the directory of the interpreter to /bin, and leaves the rest of
# the line as it is. It runs after 100_rewrite_python_shebang, which writes
# /usr/bin/python. It does nothing with the /usr layout.

import re

from cbuild.core import layout

_shebang = re.compile(
    rb"^(#![ \t]*)(?:/+usr(?:/+local)?/+s?bin|/+sbin)/+(?=[^/\s]+(?:\s|$))"
)


def invoke(pkg):
    if not layout.merged():
        return

    for f in pkg.destdir.rglob("*"):
        if f.is_symlink() or not f.is_file():
            continue
        # most files are not scripts
        with open(f, "rb") as inf:
            if inf.read(2) != b"#!":
                continue
            inf.seek(0)
            data = inf.read()

        out = _shebang.sub(rb"\1/bin/", data, count=1)
        if out == data:
            continue

        # written in place: the mode, the owner and any hard links stay
        mode = f.stat().st_mode
        f.chmod(mode | 0o200)
        f.write_bytes(out)
        f.chmod(mode)

        line = out.split(b"\n", 1)[0].decode(errors="replace")
        print(f"  Shebang converted to '{line}': {f.relative_to(pkg.destdir)}")
