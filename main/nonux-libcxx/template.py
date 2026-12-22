# The C++ runtime of Nonux (libc++, libc++abi, libunwind) built on its own
# with the build root's clang, so that the image does not need a build of the
# whole of LLVM (D-40 in the Nonux repository). Without /usr, main/llvm23 does
# not package these libraries. Same source, version and patches as
# main/llvm23 (patches is a link): keep pkgver and sha256 equal.
from cbuild.util import layout as _layout

pkgname = "nonux-libcxx"
pkgver = "23.1.8"
pkgrel = 0
build_style = "cmake"
# the options that main/llvm23 gives to the same libraries
configure_args = [
    "-DCMAKE_BUILD_TYPE=Release",
    "-DLLVM_ENABLE_RUNTIMES=libunwind;libcxxabi;libcxx",
    "-DLIBCXX_CXX_ABI=libcxxabi",
    "-DLIBCXX_USE_COMPILER_RT=ON",
    "-DLIBCXX_ENABLE_STATIC_ABI_LIBRARY=OFF",
    "-DLIBCXX_HAS_MUSL_LIBC=ON",
    "-DLIBCXX_HARDENING_MODE=fast",
    "-DLIBCXXABI_USE_LLVM_UNWINDER=ON",
    "-DLIBCXXABI_ENABLE_STATIC_UNWINDER=OFF",
    "-DLIBCXXABI_USE_COMPILER_RT=ON",
    "-DLIBUNWIND_ENABLE_ASSERTIONS=OFF",
    "-DLIBUNWIND_USE_COMPILER_RT=ON",
    # only the shared libraries: headers and static libraries belong to the
    # compiler (llvm23-runtimes-devel and the like)
    "-DLIBCXX_ENABLE_STATIC=OFF",
    "-DLIBCXX_INSTALL_HEADERS=OFF",
    "-DLIBCXX_INSTALL_MODULES=OFF",
    "-DLIBCXX_INCLUDE_BENCHMARKS=OFF",
    "-DLIBCXX_INCLUDE_TESTS=OFF",
    "-DLIBCXXABI_ENABLE_STATIC=OFF",
    "-DLIBCXXABI_INSTALL_HEADERS=OFF",
    "-DLIBCXXABI_INCLUDE_TESTS=OFF",
    "-DLIBUNWIND_ENABLE_STATIC=OFF",
    "-DLIBUNWIND_INSTALL_HEADERS=OFF",
    "-DLIBUNWIND_INCLUDE_TESTS=OFF",
]
cmake_dir = "runtimes"
hostmakedepends = ["cmake", "ninja", "python"]
makedepends = ["libatomic-chimera-devel", "linux-headers"]
pkgdesc = "C++ runtime libraries for Nonux"
license = "Apache-2.0 WITH LLVM-exception AND NCSA"
url = "https://llvm.org"
source = f"https://github.com/llvm/llvm-project/releases/download/llvmorg-{pkgver}/llvm-project-{pkgver}.src.tar.xz"
sha256 = "3c29e3e3f31b01df916fabbbf3590bb1901e6e88f96daa1891f9722a33916433"
tool_flags = {"CFLAGS": ["-fPIC"], "CXXFLAGS": ["-fPIC"]}
hardening = ["!int"]
# LTO: llvm23's patch 0010 turns it off for the runtimes; tests: not in
# llvm23 either
options = ["!check", "!lto"]

if not _layout.merged():
    broken = "only for the layout without /usr (CBUILD_TARGET_PREFIX=/)"


def post_install(self):
    self.install_license("LICENSE.TXT")
    # what the linker uses is in llvm23-runtimes-base-devel
    for lib in ["libc++", "libc++abi", "libunwind"]:
        self.uninstall(f"usr/lib/{lib}.so")
    self.uninstall("usr/lib/libc++experimental.a")
