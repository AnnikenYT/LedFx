#!/usr/bin/env bash
# Run from the repository root after git submodule update --init frontend.
set -euo pipefail
cd frontend
test -f yarn.lock || { echo "Run git submodule update --init frontend first" >&2; exit 1; }
# Avoid the Electron and Playwright downloads in the desktop postinstall.
npx --yes yarn@1.22.22 install --ignore-scripts --frozen-lockfile --registry https://registry.npmjs.org
node_modules/.bin/patch-package
mkdir -p public/modules
cp ../ledfx_frontend/modules/yz-audio-visualiser.js public/modules/
export GENERATE_SOURCEMAP=false PUBLIC_URL=/ CI=false OFFICIAL=true
NODE_OPTIONS=--max_old_space_size=6144 node_modules/.bin/craco build
