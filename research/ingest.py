#!/usr/bin/env python3
"""Shallow-clone open repos from sources.json and record metadata. Books are never downloaded."""
import json, subprocess, pathlib, sys
root = pathlib.Path(__file__).parent
repos_dir, idx = root/"repos", root/"index"
repos_dir.mkdir(exist_ok=True); idx.mkdir(exist_ok=True)
manifest = []
for r in json.loads((root/"sources.json").read_text())["repos"]:
    dest = repos_dir/r["name"]
    if not dest.exists():
        p = subprocess.run(["git","clone","--depth","1","--quiet",r["url"],str(dest)],capture_output=True,text=True)
        if p.returncode: manifest.append({**r,"error":p.stderr.strip()[:200]}); print("FAIL",r["name"]); continue
    lic = next((f.name for f in dest.iterdir() if f.name.upper().startswith(("LICENSE","COPYING"))),None)
    lic_head = (dest/lic).read_text(errors="ignore")[:80].strip().splitlines()[0] if lic else None
    readme = next((f for f in dest.iterdir() if f.name.lower().startswith("readme")),None)
    size = sum(f.stat().st_size for f in dest.rglob("*") if f.is_file() and ".git" not in f.parts)
    manifest.append({**r,"license_file":lic,"license_head":lic_head,
        "readme_excerpt":readme.read_text(errors="ignore")[:500] if readme else None,"bytes":size})
    print("ok",r["name"],lic_head)
(idx/"manifest.json").write_text(json.dumps(manifest,indent=1))
