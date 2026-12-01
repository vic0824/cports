# With the prefix-less layout the install prefix is "/", and build systems
# that write .pc files as "libdir=${exec_prefix}/lib" produce paths like
# "//lib" and "-L//lib". This hook drops the extra slash after a variable
# whose value is "/", so that the expanded paths are plain "/lib" and
# "/include". It does nothing with the /usr layout.

import re

from cbuild.core import layout

_var = re.compile(r"^([A-Za-z0-9_.]+)=(.*)$")


def _root_vars(lines):
    # variables whose value is "/" after expanding the ones defined before
    vals = {}
    roots = set()
    for ln in lines:
        m = _var.match(ln.strip())
        if not m:
            continue
        name, val = m.groups()
        val = re.sub(r"\$\{([^}]+)\}", lambda v: vals.get(v[1], v[0]), val)
        vals[name] = val
        if val == "/":
            roots.add(name)
    return roots


def invoke(pkg):
    if not layout.merged():
        return

    for f in pkg.destdir.glob("usr/*/pkgconfig/*.pc"):
        if not f.is_file() or f.is_symlink():
            continue

        with open(f) as inf:
            lines = inf.readlines()

        roots = _root_vars(lines)
        out = []
        for ln in lines:
            for v in roots:
                ln = ln.replace("${" + v + "}/", "${" + v + "}")
            # literal values such as "libdir=//lib"
            ln = re.sub(r"^([A-Za-z0-9_.]+=)//+", r"\1/", ln)
            out.append(ln)

        if out == lines:
            continue

        ofp = f.with_suffix(".new")
        with open(ofp, "w") as outf:
            outf.writelines(out)

        ofp.chmod(0o644)
        ofp.rename(f)
