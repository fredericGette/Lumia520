#!/bin/bash
# Configure (first time) and build QEMU for the Lumia 520, with the local MSYS2 toolchain.
Q=$(cd "$(dirname "$0")" && pwd)
export MSYSTEM=UCRT64 CHERE_INVOKING=1 MSYS2_PATH_TYPE=strict
mkdir -p "$Q/build"; cd "$Q/build" && exec "$Q/toolchain/msys64/usr/bin/bash.exe" -lc '
cd "$(cygpath -u "$1")" || exit 1
[ -f .configured ] || ../src/configure --target-list=arm-softmmu --without-default-features \
    --enable-system --enable-tcg --without-default-devices --with-devices-arm=lumia520 --disable-docs && touch .configured || exit 1
exec ninja -j3 qemu-system-arm.exe' build "$(cygpath -m "$Q/build")"
