from cbuild.util import layout as _layout

pkgname = "dinit"
pkgver = "0.23.0"
pkgrel = 0
build_style = "configure"
configure_args = [
    "--default-auto-restart=on-failure",
    "--disable-strip",
    "--enable-capabilities",
    "--enable-cgroups",
    "--enable-initgroups",
    "--enable-ioprio",
    "--enable-oom-adj",
    "--enable-shutdown",
    "--platform=Linux",
    f"--sbindir={_layout.path('bin')}",
    "--syscontrolsocket=/run/dinitctl",
]
if _layout.merged():
    # the script's own default prefix is /usr
    configure_args += [
        "--prefix=/",
        "--bindir=/bin",
        "--mandir=/share/man",
    ]
makedepends = ["libcap-devel"]
pkgdesc = "Service manager and init system"
license = "Apache-2.0"
url = "https://davmac.org/projects/dinit"
source = f"https://github.com/davmac314/dinit/archive/v{pkgver}.tar.gz"
sha256 = "911ed52b78ce4950824623d58826b88a839748e18ef837a234d50db6d83972e2"
# hand-rolled configure scripts/makefiles lol
tool_flags = {"CXXFLAGS": ["-fno-rtti"]}
hardening = ["vis", "cfi"]


def check(self):
    # The integration tests (check-igr) wait on timers: run in the same make
    # as the unit tests, they share the cores with the AddressSanitizer
    # builds of those, and pseudo-cycle times out on a 4-core GitHub runner.
    # Unit tests first, then the integration tests on their own.
    self.make.check()
    self.make.invoke("check-igr")


def post_install(self):
    with self.pushd("contrib/shell-completion"):
        self.install_completion("bash/dinitctl", "bash", "dinitctl")
        self.install_completion("fish/dinitctl.fish", "fish", "dinitctl")
        self.install_completion("zsh/_dinit", "zsh", "dinitctl")
