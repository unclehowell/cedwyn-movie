#!/usr/bin/env python3
"""Bring a finished scene into the film storage and open its door.

    python3 tools/release_scene.py releases/F112E.v1.0.0.json

A release file holds:
  "files":    [{"url", "dst", "sha256"}]   media staged elsewhere (each under GitHub's 25 MB limit)
  "filled":   the manifest entry for the door (manifest.json "filled")
  "renders":  the manifest "renders" rows for the scene
  "manifest_version", "updated"

Every file is downloaded, checked against its sha256 and written to dst. Only when all files pass is the
entry added to manifest.json (replacing any entry with the same scene and version), so a door never opens
onto missing media. Running it twice changes nothing.  — Claude agent
"""
import collections, hashlib, json, pathlib, sys, urllib.request

rel = json.loads(pathlib.Path(sys.argv[1]).read_text(), object_pairs_hook=collections.OrderedDict)

for f in rel.get("files", []):
    dst = pathlib.Path(f["dst"])
    if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest() == f["sha256"]:
        print("present", dst); continue
    req = urllib.request.Request(f["url"], headers={"User-Agent": "cedwyn-movie-release"})
    data = urllib.request.urlopen(req, timeout=300).read()
    h = hashlib.sha256(data).hexdigest()
    if h != f["sha256"]:
        raise SystemExit(f"sha256 mismatch for {dst}: got {h} ({len(data)} bytes)")
    if len(data) >= 25 * 1024 * 1024:
        raise SystemExit(f"{dst} is over GitHub's 25 MB limit")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    print("ok", dst, len(data))

p = pathlib.Path("manifest.json")
m = json.loads(p.read_text(), object_pairs_hook=collections.OrderedDict)
e = rel["filled"]
key = (e["scene"], e["version"])
m["filled"] = [x for x in m["filled"] if (x.get("scene"), x.get("version")) != key] + [e]
rows = rel.get("renders", [])
rk = {(r["scene"], r["lang"], r["version"]) for r in rows}
m["renders"] = [r for r in m["renders"] if (r.get("scene"), r.get("lang"), r.get("version")) not in rk] + rows
m["version"] = rel.get("manifest_version", m["version"])
m["updated"] = rel.get("updated", m["updated"])
p.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n")
print("manifest", m["version"], "door", e.get("n"), e["scene"], e["version"])
