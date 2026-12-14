#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
workspace=$(realpath "$GITHUB_WORKSPACE")
root=$(realpath "$workspace/$SOURCE")
out=$(realpath -m "$workspace/$OUTPUT")
[[ "$root" == "$workspace" || "$root" == "$workspace/"* ]]
[[ "$out" == "$workspace/"* && "$out" != "$root" && "$root" != "$out/"* ]]
test -f "$root/default.nix"
mkdir -p "$out"
[[ -z "$(find "$out" -mindepth 1 -print -quit)" ]] || { echo 'Output must be empty' >&2; exit 1; }
repository="${REPOSITORY#https://github.com/}"
[[ "$REPOSITORY" == "https://github.com/$repository" && "$repository" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$ ]]
revision=$(git -C "$root" rev-parse HEAD)
[[ -z "$REF" || "$REF" == "$revision" ]] || { echo 'ref must match the checked-out revision' >&2; exit 1; }
jq -e 'type == "array" and length > 0 and all(.[]; type == "string" and test("^[A-Za-z0-9_+-]+-[A-Za-z0-9_+-]+$")) and (unique | length) == length' <<< "$SYSTEMS" >/dev/null
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Materialize the trusted Nixpkgs input once, before restricted evaluation.
nix flake archive --json "$NIXPKGS" > "$tmp/nixpkgs.json"
pkgs=$(jq -er .path "$tmp/nixpkgs.json")
test -d "$pkgs"
nix-instantiate --eval --strict --json \
  --option restrict-eval true --option allow-import-from-derivation false \
  -I "nixpkgs=$pkgs" -I "repo=$root" -I "action=$GITHUB_ACTION_PATH" \
  --arg nixpkgs '<nixpkgs>' --arg root '<repo>' --argstr systemsJson "$SYSTEMS" \
  "$GITHUB_ACTION_PATH/site/catalogue.nix" > "$tmp/metadata.json"
python3 "$GITHUB_ACTION_PATH/site/generate.py" "$tmp/metadata.json" "$out" "$repository" "$revision" --base-url "$BASE_URL" --title "$TITLE"
test -s "$out/index.html"
test -s "$out/sitemap.xml"
jq -e 'type == "array"' "$out/packages.json" >/dev/null
