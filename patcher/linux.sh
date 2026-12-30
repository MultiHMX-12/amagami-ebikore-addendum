#!/bin/sh
cd "$(dirname "$0")"
chmod +x ./bin/xdelta3_x64_linux
for f in SCENARIO.CPK AMAGAMI.IMG; do
  if [ ! -f "input/$f" ]; then
    echo "Missing input/$f: copy the v1.2.1 English patch files SCENARIO.CPK and AMAGAMI.IMG into the input folder."
    exit 1
  fi
done
mkdir -p repatch/PCSG00291
for f in SCENARIO.CPK AMAGAMI.IMG; do
  ./bin/xdelta3_x64_linux -d -f -s "input/$f" "bin/$f.xdelta" "repatch/PCSG00291/$f" || {
    echo "FAILED: input/$f is not the v1.2.1 English patch file."
    exit 1
  }
done
echo "Complete. Copy the repatch folder to ux0: (Vita) or the contents of repatch/PCSG00291 into the game folder (Vita3K)."
