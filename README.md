# Nix site action

Generate a searchable static website, JSON catalogue and sitemap from a Nix package set. The package repository keeps its own deployment workflow; this action neither builds packages nor publishes binaries.

## Usage

```yaml
- uses: actions/checkout@v7
  with:
    persist-credentials: false
- uses: arran4/nix-site-action@latest
- uses: actions/upload-pages-artifact@v5
  with:
    path: public
```

Run the generation job with read-only permissions and no deployment secrets. Use a separate trusted default-branch job for Pages deployment. Nix expressions are executable code: only evaluate package sets you trust. Restricted evaluation and disabled import-from-derivation reduce exposure but are not a general sandbox for arbitrary hostile code.

## Inputs

| Input | Default | Purpose |
|---|---|---|
| `source` | `.` | Checked-out package set with root `default.nix` accepting `pkgs` |
| `output` | `public` | Empty workspace subdirectory |
| `repository` | Current GitHub repository URL | Source links |
| `ref` | Checked-out commit | Optional exact SHA, must match checkout |
| `base-url` | GitHub Pages project URL | Sitemap URL |
| `title` | Nix packages | Index title |
| `nixpkgs` | nixos-unstable | Trusted flake reference; pin a revision if desired |
| `systems` | AMD64 and ARM64 Linux | JSON list of Nix systems |

The renderer assumes the conventional `packages/<attribute>/default.nix` recipe layout for direct recipe links. It reports evaluated licences, provenance and platform eligibility, not successful builds. Empty package sets are supported. No additional cross-repository credentials are needed for public inputs.

MIT licensed. Extracted from [arran4/nix-packages](https://github.com/arran4/nix-packages).
