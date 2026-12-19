#!/usr/bin/env bash
# Tum 3D varliklari bastan uretir: Sculta -> Blender -> gltf-transform
# Kullanim: BLENDER=/yol/blender.exe bash modeling/build.sh
set -euo pipefail
cd "$(dirname "$0")"
BLENDER="${BLENDER:-blender}"
mkdir -p out out/glb_raw
for f in sculta/*.sculta; do
  n=$(basename "$f" .sculta)
  npx -y sculta-3d@0.4.7 eval --strict --scene --out "out/$n.glb" "$f" >/dev/null
  echo "sculta: $n"
done
"$BLENDER" -b --factory-startup --python blender/build.py -- all
"$BLENDER" -b --factory-startup --python blender/store.py
"$BLENDER" -b --factory-startup --python blender/hero.py
cp ../public/models/*.glb out/glb_raw/
for f in out/glb_raw/*.glb; do
  npx -y @gltf-transform/cli@4 optimize "$f" "../public/models/$(basename "$f")" \
    --compress meshopt --texture-compress webp --texture-size 1024 \
    --simplify false --instance false --palette false >/dev/null
  echo "optimize: $(basename "$f")"
done
