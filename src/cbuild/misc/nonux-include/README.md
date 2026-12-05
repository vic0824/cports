# Headers for the prefix-less layout

`paths.h` is the `<paths.h>` of musl built for the layout without `/usr`
(`main/musl/patches-nonux`). With `CBUILD_TARGET_PREFIX=/` the setup hook
`003_nonux_include.py` puts this directory ahead of the build root's
headers, which keep the Chimera layout. The musl template stops the build
if the header it installs differs from this copy.
