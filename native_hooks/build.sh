#!/usr/bin/env bash
set -euo pipefail

# Build the camera libraries for AArch64 (Android API 34+). MagicOS uses the last two.
# Usage: ANDROID_NDK_HOME=/path/to/ndk ./build.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="${OUT_DIR:-$SCRIPT_DIR/out}"

if [[ -z "${ANDROID_NDK_HOME:-}" ]]; then
  echo "Error: Set ANDROID_NDK_HOME to your Android NDK r26+ directory." >&2
  exit 1
fi

TOOLCHAIN="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin"
CXX="${CXX:-$TOOLCHAIN/aarch64-linux-android34-clang++}"
STRIP="${STRIP:-$TOOLCHAIN/llvm-strip}"

if [[ ! -x "$CXX" ]]; then
  echo "Error: Compiler not found at $CXX" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"

COMMON_FLAGS=(
  -std=c++17
  -O2
  -fPIC
  -shared
  -Wall
  -Wextra
  -Wl,-z,max-page-size=16384
  -llog
  -ldl
)

"$CXX" "${COMMON_FLAGS[@]}" \
  -Wl,-soname,libdada_camfix.so \
  "$SCRIPT_DIR/dada_camfix.cpp" \
  -o "$OUT_DIR/libdada_camfix.so"

"$CXX" "${COMMON_FLAGS[@]}" \
  -Wl,-soname,libdada_rtfix.so \
  "$SCRIPT_DIR/dada_rtfix.cpp" \
  -o "$OUT_DIR/libdada_rtfix.so"

# MagicOS: loaded by cameraserver through an added NEEDED entry (elf_add_needed.py).
"$CXX" "${COMMON_FLAGS[@]}" -Werror \
  -Wl,-soname,libdada_camfix_mos.so \
  "$SCRIPT_DIR/dada_camfix_magicos.cpp" \
  -o "$OUT_DIR/libdada_camfix_mos.so"

# MagicOS: loaded by the camera provider the same way. Its functions must come before those of the
# libraries that the provider loads later, hence -z global.
"$CXX" "${COMMON_FLAGS[@]}" -O3 -Werror -nostdlib++ -fno-exceptions -fno-rtti \
  -fvisibility=hidden -mbranch-protection=standard \
  -Wl,--no-undefined -Wl,--as-needed -Wl,-z,global \
  -Wl,-soname,libdada_camid.so \
  "$SCRIPT_DIR/dada_camid.cpp" "$SCRIPT_DIR/dada_aisp.cpp" "$SCRIPT_DIR/dada_aiie.cpp" "$SCRIPT_DIR/raw_merge.cpp" "$SCRIPT_DIR/dada_bokeh.cpp" \
  -ldl -llog \
  -o "$OUT_DIR/libdada_camid.so"

LIBRARIES=("$OUT_DIR"/libdada_{camfix,rtfix,camfix_mos,camid}.so)
if [[ -x "$STRIP" ]]; then
  "$STRIP" --strip-unneeded "${LIBRARIES[@]}"
fi

ls -lh "${LIBRARIES[@]}"
