#!/bin/bash
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2024-2026 Carsten Koester. See sketches/LICENSE.
#
# Used by .github/workflows/library-checks.yml, in a fresh checkout of dmx-gadgets:
#
#   tools/ci_library_versions.sh LIBRARY FOLDER BRANCH
#
# Puts the library under test (FOLDER) into libs/LIBRARY. The other libraries move to BRANCH where they
# have a branch of that name, otherwise to their main branch.
# Changes this checkout: do not run it in a working copy.
set -euo pipefail

library=${1:?library}; folder=${2:?folder}; branch=${3:-main}

# checkout_branch DIR BRANCH: check out the branch if the remote has it
checkout_branch() {
  git -C "$1" fetch -q --depth 1 origin "refs/heads/$2" 2>/dev/null || return 1
  git -C "$1" checkout -q --detach FETCH_HEAD
}

[ -d "libs/$library" ] || { echo "no library libs/$library" >&2; exit 1; }

for dir in libs/*/; do
  name=$(basename "$dir")
  if [ "$name" = "$library" ]; then
    echo "- $name: the version under test ($(git -C "$folder" rev-parse --short HEAD))"
    rm -rf "libs/$name"
    mv "$folder" "libs/$name"
    continue
  fi
  used=$branch
  if [ "$branch" = main ] || ! checkout_branch "libs/$name" "$branch"; then
    used=main
    checkout_branch "libs/$name" main
  fi
  echo "- $name: $used ($(git -C "libs/$name" rev-parse --short HEAD))"
done
