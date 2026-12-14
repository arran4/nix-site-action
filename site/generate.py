"""Render evaluated Nix package metadata into an independent static catalogue."""
import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

CSS = """
:root{color-scheme:light dark;font:16px system-ui,sans-serif}
body{max-width:70rem;margin:2rem auto;padding:0 1rem;line-height:1.6}
a{color:LinkText} input{font:inherit;width:min(30rem,95%);padding:.5rem}
article{border-bottom:1px solid GrayText;padding:.8rem 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:Canvas;border:1px solid GrayText;padding:1rem}
table{border-collapse:collapse;width:100%} th,td{text-align:left;padding:.5rem;border-bottom:1px solid GrayText}
"""
def esc(value):
    return html.escape(str(value), quote=True)

def safe_url(value):
    if not isinstance(value, str):
        return ""
    parsed = urlsplit(value)
    return value if parsed.scheme in ("http", "https") and parsed.netloc else ""

def write_page(path, title, content, root):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{esc(title)} | Nix packages</title><style>{CSS}</style>'
        f'<body><nav><a href="{root}">Package catalogue</a></nav>'
        f'<main><h1>{esc(title)}</h1>{content}</main></body></html>',
        encoding="utf-8",
    )

def platform_status(meta):
    if meta.get("available") is False:
        return "Unsupported"
    if meta.get("broken") is True:
        return "Broken"
    if meta.get("available") is True:
        return "Supported"
    return "Platform not declared"

def generate(data, output, repository, revision, base_url='', title='Nix packages'):
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("expected owner/repository")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("expected full Git commit SHA")
    owner, repo = repository.split("/")
    base = base_url.rstrip("/") + "/" if base_url else f"https://{owner}.github.io/{repo}/"
    if not safe_url(base):
        raise ValueError("expected an HTTP(S) site URL")
    git = f"https://github.com/{repository}"
    packages = {}
    for system, entries in sorted(data.items()):
        for name, meta in sorted(entries.items()):
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*", name):
                raise ValueError(f"unsupported recipe attribute: {name!r}")
            packages.setdefault(name, {})[system] = meta
    output.mkdir(parents=True, exist_ok=True)
    rows, catalogue, urls = [], [], [base]
    setup = f"git clone {git}.git\ncd {repo}\ngit checkout --detach {revision}"
    provenance = (f'<footer>Evaluated from <a href="{git}/tree/{revision}">{revision}</a> using '
                  '<a href="https://github.com/arran4/nix-site-action/blob/HEAD/site/generate.py">Nix catalogue generator</a> '
                  '(<a href="https://github.com/arran4/nix-site-action#usage">set up your own catalogue</a>).</footer>')
    for name, systems in sorted(packages.items()):
        route = f"packages/{name}/"
        recipe = f"{git}/blob/{revision}/packages/{name}/default.nix"
        description = next((m["description"] for m in systems.values() if m["description"]), "")
        versions = ", ".join(sorted({m["version"] for m in systems.values()}))
        catalogue.append({"name": name, "description": description, "systems": systems,
                          "recipe": recipe, "url": route})
        rows.append(f'<article data-package><h2><a href="{route}">{esc(name)}</a></h2>'
                    f'<p>{esc(description)}</p><p>{esc(versions)} · '
                    f'{esc(", ".join(f"{system}: {platform_status(meta)}" for system, meta in systems.items()))}</p></article>')
        details = []
        for system, meta in systems.items():
            homes = meta["homepage"] if isinstance(meta["homepage"], list) else [meta["homepage"]]
            links = " ".join(f'<a href="{esc(u)}">{esc(u)}</a>' for u in homes if safe_url(u))
            details.append(f'<tr><td>{esc(system)}</td><td>{esc(meta["version"])}</td>'
                           f'<td>{esc(", ".join(meta["licenses"]) or "Not declared")}</td>'
                           f'<td>{esc(", ".join(meta.get("sourceProvenance", [])) or "Not declared")}</td>'
                           f'<td>{esc(platform_status(meta))}</td><td>{links}</td></tr>')
        # Quoted Nix attribute names support hyphens, dots and other accepted characters.
        expression = ('let pkgs = import (builtins.getFlake "github:NixOS/nixpkgs/nixos-unstable") {}; '
                      f'in (import ./default.nix {{ inherit pkgs; }})."{name}"')
        install = f"{setup}\nnix profile install --impure --expr '{expression}'"
        eligible = [system for system, meta in systems.items()
                    if platform_status(meta) in ("Supported", "Platform not declared")]
        installation = ('<h2>Install from the local package set</h2>'
                        f'<p>Only consider these evaluated systems: {esc(", ".join(eligible))}. '
                        'A system with undeclared platform metadata needs verification.</p>'
                        f'<pre>{esc(install)}</pre><p>Requires Nix with nix-command and flakes enabled. '
                        'Review the recipe and pin nixpkgs for reproducibility.</p>') if eligible else ('<p>No ordinary installation command is provided: all evaluated systems are broken or unsupported.</p>')
        content = (f'<p>{esc(description)}</p><p><a href="{recipe}">View Nix recipe at this revision</a></p>'
                   '<table><thead><tr><th>System</th><th>Version</th><th>Application licence</th><th>Source provenance</th><th>Status</th><th>Homepage</th>'
                   '</tr></thead><tbody>' + "".join(details) + '</tbody></table>'
                   + installation)
        write_page(output / route / "index.html", name, content + provenance, "../../")
        urls.append(base + route)
    search = """<label for="search">Search packages</label><br><input id="search" type="search">
<script defer src="search.js"></script>"""
    intro = (f'<p>Browse evaluated Nix expressions from <a href="{git}">{esc(repository)}</a>. '
             'This is a recipe catalogue, not a binary cache or a registered Nix channel. '
             'Platform status and provenance come from evaluated package metadata; supported is not a guarantee of a successful build. '
             'See the repository README for its maintenance and verification policy.</p>'
             '<p><a href="packages.json">JSON metadata</a> · <a href="sitemap.xml">Sitemap</a> · '
             f'<a href="{git}/blob/{revision}/README.md">Installation guide</a></p>')
    write_page(output / "index.html", title, intro + search + "".join(rows) + provenance, "./")
    (output / "search.js").write_text(
        "const q=document.querySelector('#search');q.addEventListener('input',()=>{"
        "for(const p of document.querySelectorAll('[data-package]'))"
        "p.hidden=!p.textContent.toLowerCase().includes(q.value.toLowerCase());});\n",
        encoding="utf-8")
    (output / "packages.json").write_text(json.dumps(catalogue, indent=2) + "\n", encoding="utf-8")
    (output / ".nojekyll").touch()
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for url in urls:
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = url
    ET.ElementTree(sitemap).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("repository")
    parser.add_argument("revision")
    parser.add_argument("--base-url", default="")
    parser.add_argument("--title", default="Nix packages")
    args = parser.parse_args()
    generate(json.loads(args.metadata.read_text(encoding="utf-8")), args.output, args.repository, args.revision, args.base_url, args.title)
