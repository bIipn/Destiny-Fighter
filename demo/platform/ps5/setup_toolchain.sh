#!/usr/bin/env bash
# Puts together everything needed to build Headlights for the PS5, all of it open source.
#
#   platform/ps5/setup_toolchain.sh <folder outside this repository>       about 1 GB; ten minutes to an hour
#
# It can be stopped and started again: finished steps are kept.  Afterwards:  platform/ps5/build.sh <the same folder>
#
# PS5_SDK_SOURCE           a clone of github.com/ps5-payload-dev/sdk you already have
# PS5_BOILERPLATE_SOURCE   a clone of github.com/BlackBearRevived/ps5-native-app-boilerplate you already have
# PS5_JOBS                 how many things to compile at once (default: 2)
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd); repository=$(cd -- "$here/../../.." && pwd); jobs=${PS5_JOBS:-2}
[[ $# == 1 ]] || { sed -n '2,12s/^# \{0,1\}//p' "$0"; exit 2; }
mkdir -p "$1"; T=$(cd -- "$1" && pwd); case "$T/" in "$repository"/*) echo "Please choose a folder outside $repository." >&2; exit 2;; esac
mkdir -p "$T"/{downloads,src,build,host,done}

# ---------------------------------------------------------------- exact versions
sdk_version=ca939c8d983adfce23df9d58d803695452424e3b                          # newer than release v0.50, which stops at firmware 14.22; this one knows 14.42
boilerplate_version=1b8dc0181f8cbfefdea43985cdc84967f5500ee1                  # start-up code, program file converter, loader file
opengl_file=ps5-opengl-sdk-1.0.5.tar.gz;          opengl_sum=ca11089d998e1c3ec0a3005312152950c29959e9688b372f1f12bc75cad2e665
llvm_file=llvm-project-18.1.8.src.tar.xz;         llvm_sum=0b58557a6d32ceee97c8d533a59b9212d87e0fc4d2833924eb6c611247db2f2a
zlib_file=zlib-1.4.tar.gz;                        zlib_sum=02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584
loader_sum=e6ff45d16adf687855cc3b33b0c8a4132b6504360b221e0a34c7e99fb3ba0036   # libc.prx, as published in the boilerplate

say() { printf '\n== %s\n' "$*"; }
step() { [[ ! -e $T/done/$1 ]] || { echo "   $1: done before"; return 1; }; }
finish() { touch "$T/done/$1"; }

# ---------------------------------------------------------------- what the computer must have
say "Checking this computer"
missing=(); for c in clang-18 clang++-18 ld.lld-18 llvm-config-18 llvm-ar-18 llvm-nm-18 llvm-strip-18 llvm-symbolizer-18 cmake ninja make python3 curl git tar xz sha256sum; do command -v "$c" > /dev/null || missing+=("$c"); done
if command -v clang-18 > /dev/null; then [[ -s $(clang-18 --print-resource-dir)/lib/linux/libclang_rt.builtins-x86_64.a ]] || missing+=("libclang_rt.builtins-x86_64.a"); fi
if (( ${#missing[@]} )); then echo "Missing: ${missing[*]}" >&2; echo "On Ubuntu 24.04:  sudo apt install clang-18 lld-18 llvm-18 libclang-rt-18-dev cmake ninja-build make python3 curl git xz-utils" >&2; exit 1; fi
echo "   all there"

fetch() {                                                                    # <file> <sha256> <address>
  local f=$T/downloads/$1; if [[ ! -s $f ]] || ! echo "$2  $f" | sha256sum -c --status; then echo "   downloading $1"; curl -fsSL --retry 3 -o "$f.part" "$3"; mv "$f.part" "$f"; fi
  echo "$2  $f" | sha256sum -c --status || { echo "$1 is not the file it should be; please delete $f and try again." >&2; exit 1; }; echo "   $1 is right"
}
source_tree() {                                                              # <name> <version> <address> <a clone you have, or nothing>
  local to=$T/src/$1; rm -rf -- "$to"
  if [[ -n $4 ]]; then [[ $(git -C "$4" rev-parse HEAD) == "$2" ]] || { echo "$4 should be at version $2." >&2; exit 1; }; mkdir -p "$to"; git -C "$4" archive HEAD | tar -x -C "$to"
  else git init -q "$to"; git -C "$to" fetch -q --depth 1 "$3" "$2"; git -C "$to" -c advice.detachedHead=false checkout -q FETCH_HEAD; fi
}

say "Downloads"
fetch "$opengl_file" "$opengl_sum" "https://github.com/BlackBearRevived/ps5-opengl/releases/download/v1.0.5/$opengl_file"
fetch "$zlib_file" "$zlib_sum" "https://github.com/madler/zlib/releases/download/v1.4/$zlib_file"
fetch "$llvm_file" "$llvm_sum" "https://github.com/llvm/llvm-project/releases/download/llvmorg-18.1.8/$llvm_file"

say "The console's functions (ps5-payload-dev SDK, GPL-3.0-or-later)"
if step sdk; then
  source_tree sdk "$sdk_version" https://github.com/ps5-payload-dev/sdk "${PS5_SDK_SOURCE:-}"; rm -rf -- "$T/sdk"
  nice -n 10 make -C "$T/src/sdk" LLVM_CONFIG=llvm-config-18 DESTDIR="$T/sdk" clean install > "$T/build/sdk.log" 2>&1 || { tail -20 "$T/build/sdk.log"; exit 1; }; finish sdk
fi

say "OpenGL for the PS5 (ps5-opengl 1.0.5, GPL-3.0-or-later, with Mesa inside)"
if step opengl; then
  rm -rf -- "$T/opengl"; mkdir -p "$T/opengl"; tar -xzf "$T/downloads/$opengl_file" -C "$T/opengl" --strip-components=1 --no-same-owner
  cp "$T"/opengl/sdk/lib/libSceAgc.so "$T"/opengl/sdk/lib/libSceAgcDriver.so "$T/sdk/target/lib/"                    # its lists of graphics functions are longer than the SDK's
  finish opengl
fi

say "The C++ library (LLVM 18.1.8, Apache-2.0 with LLVM exception)"
if step libcxx; then
  rm -rf -- "$T/src/llvm" "$T/build/libcxx"; mkdir -p "$T/src/llvm" "$T/build/libcxx"; top=${llvm_file%.tar.xz}
  tar -xf "$T/downloads/$llvm_file" -C "$T/src/llvm" --strip-components=1 --no-same-owner "$top"/{runtimes,libcxx,libcxxabi,libunwind,cmake,libc,llvm/cmake,llvm/utils/llvm-lit,llvm/utils/lit,llvm/CMakeLists.txt}
  (
    set +u; export PS5_PAYLOAD_SDK=$T/sdk; . "$T/sdk/toolchain/prospero.sh"; set -u                                    # the same options as the SDK's own libcxx.sh
    nice -n 10 "$CMAKE" -G Ninja -S "$T/src/llvm/runtimes" -B "$T/build/libcxx" -DCMAKE_INSTALL_PREFIX="$PS5_SYSROOT" -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS="-ffile-prefix-map=$T/=" -DCMAKE_CXX_FLAGS="-nostdlib++ -ffile-prefix-map=$T/=" -DLLVM_ENABLE_RUNTIMES="libunwind;libcxxabi;libcxx" \
      -DLIBCXX_{ENABLE_STATIC,ENABLE_RTTI,ENABLE_EXCEPTIONS,ENABLE_THREADS}=YES -DLIBCXX_{ENABLE_SHARED,ENABLE_ABI_LINKER_SCRIPT,INCLUDE_TESTS,INCLUDE_BENCHMARKS}=NO -DLIBCXX_CXX_ABI=libcxxabi \
      -DLIBCXXABI_{ENABLE_STATIC,ENABLE_EXCEPTIONS,ENABLE_THREADS,USE_LLVM_UNWINDER}=YES -DLIBCXXABI_{ENABLE_SHARED,USE_COMPILER_RT,INCLUDE_TESTS}=NO \
      -DLIBUNWIND_{ENABLE_STATIC,ENABLE_THREADS,IS_BAREMETAL}=YES -DLIBUNWIND_{ENABLE_SHARED,USE_COMPILER_RT,INCLUDE_TESTS}=NO
    nice -n 10 env DESTDIR=/ ninja -C "$T/build/libcxx" -j "$jobs" install
  ) > "$T/build/libcxx.log" 2>&1 || { tail -20 "$T/build/libcxx.log"; exit 1; }
  finish libcxx
fi

say "Tools that turn a program into a PS5 app (ps5-native-app-boilerplate, GPL-3.0-or-later)"
if step host; then
  source_tree boilerplate "$boilerplate_version" https://github.com/BlackBearRevived/ps5-native-app-boilerplate "${PS5_BOILERPLATE_SOURCE:-}"
  rm -rf -- "$T/src/native" "$T/src/zlib" "$T/zlib"; cp -r "$T/src/boilerplate/tooling/native" "$T/src/native"; mkdir -p "$T/src/zlib" "$T/zlib" "$T/build/host"
  # The program file says how much memory the console's own C library may take.  "Everything" would leave too little for the
  # graphics library, so ours says 256 MB; the game has a heap of its own (ps5_heap.c).
  python3 -I - "$T/src/native/sce_module_writer.cpp" <<'PY'
import sys
path = sys.argv[1]; text = open(path).read(); old = "write_u64(result.data, result.heap_size, std::numeric_limits<std::uint64_t>::max());"
assert text.count(old) == 1, "sce_module_writer.cpp has changed"
open(path, "w").write(text.replace(old, "write_u64(result.data, result.heap_size, 0x10000000ULL);"))
PY
  tar -xzf "$T/downloads/$zlib_file" -C "$T/src/zlib" --strip-components=1 --no-same-owner; cp "$T"/src/zlib/{zlib,zconf}.h "$T/zlib/"
  for f in adler32 compress crc32 deflate gzclose gzlib gzread gzwrite infback inffast inflate inftrees trees uncompr zutil; do clang-18 -O2 -w -DHAVE_UNISTD_H -c "$T/src/zlib/$f.c" -o "$T/build/host/zlib_$f.o"; done
  for f in native_app_builder self_container elf_object sce_module_writer libc_builder; do clang++-18 -std=c++20 -O2 -I"$T/zlib" -c "$T/src/native/$f.cpp" -o "$T/build/host/$f.o"; done
  (cd "$T/build/host" && clang++-18 -o "$T/host/ps5-native-tool" native_app_builder.o self_container.o elf_object.o sce_module_writer.o zlib_*.o && clang++-18 -o "$T/host/libc-builder" libc_builder.o)
  (cd "$T/src/native" && "$T/host/libc-builder" runtime/api-surface.txt runtime/imports.txt "$T/build/libc.raw.elf" && "$T/host/ps5-native-tool" self --sign --in "$T/build/libc.raw.elf" --out "$T/host/libc.prx") > "$T/build/host.log"
  finish host
fi
echo "$loader_sum  $T/host/libc.prx" | sha256sum -c --status || { echo "libc.prx did not come out as published." >&2; exit 1; }; echo "   libc.prx is exactly the published one"

for f in sdk/bin/prospero-lld sdk/target/lib/libkernel.so sdk/target/lib/libSceAgc.so sdk/target/lib/libc++.a sdk/target/lib/libc++abi.a sdk/target/lib/libunwind.a opengl/sdk/lib/libPS5OpenGL.a host/ps5-native-tool host/libc.prx; do [[ -s $T/$f ]] || { echo "$T/$f is missing." >&2; exit 1; }; done
say "Ready.  Now:  $here/build.sh $T"
