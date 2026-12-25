"""Refuse to publish a catalog tree that is not complete and self-consistent.

tools/publish.py calls ``problems()`` before any upload, dry run included:

* the root is this catalog, and every directory under it is one of its
  children, so a half-built collection is not uploaded;
* every child collection has its ``items.parquet`` and declares it as the
  ``items`` asset, and declares an overview and a default style;
* every local file a collection or partition item declares (indexes,
  overviews, styles, thumbnail) matches its declared size and MD5, and no
  local overview or thumbnail exists without a declaration.

A tree built with ``--from-published`` has no local overviews, which is fine:
nothing is uploaded for them, and the published files are the ones declared.

    python tools/preflight.py      # prints the problems, exits 1 if any
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MULTIHASH = "d50110"


def md5_multihash(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return MULTIHASH + digest.hexdigest()


def check_assets(where: str, base: Path, assets: dict, out: list[str]) -> set[Path]:
    declared = set()
    for key, asset in assets.items():
        href = asset.get("href") if isinstance(asset, dict) else None
        if not isinstance(href, str) or not href.strip():
            out.append(f"{where}: the {key} asset has no usable href")
            continue
        if "://" in href:
            continue
        local = (base / href).resolve()
        declared.add(local)
        if not local.exists():
            continue  # published earlier, not rebuilt here
        if asset.get("file:size") not in (None, local.stat().st_size):
            out.append(f"{where}: {href} is {local.stat().st_size} bytes, declared "
                       f"{asset['file:size']}")
        elif asset.get("file:checksum") and asset["file:checksum"] != md5_multihash(local):
            out.append(f"{where}: {href} does not match its declared file:checksum")
    return declared


def problems(base: Path, state_dir: Path | None = None) -> list[str]:
    out: list[str] = []
    root_path = base / "catalog.json"
    if not root_path.exists():
        return [f"{root_path} is missing; run tools/build_catalog.py"]
    root = json.loads(root_path.read_text())
    if root.get("id") != "nex-gddp-cmip6":
        out.append(f"the root catalog is {root.get('id')!r}, not 'nex-gddp-cmip6'")
    children = [link["href"] for link in root.get("links", []) if link.get("rel") == "child"]
    if not children:
        out.append("the root catalog has no child collection; build the tree first")
    linked = {(base / href).resolve().parent for href in children}
    for d in sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith(".")
                    and p.name != "_assets"):
        if d.resolve() not in linked:
            out.append(f"{d.name}/ is not a child of the root; rebuild the tree")
    for href in children:
        cpath = (base / href).resolve()
        if not cpath.exists():
            out.append(f"child {href} is missing")
            continue
        cdir = cpath.parent
        coll = json.loads(cpath.read_text())
        cid = coll.get("id")
        assets = coll.get("assets") or {}
        if not (cdir / "items.parquet").exists():
            out.append(f"{cid}: items.parquet is missing; build the tree first")
        if (assets.get("items") or {}).get("href") != "./items.parquet":
            out.append(f"{cid}: no items asset for ./items.parquet")
        if not any("overview" in a.get("roles", []) for a in assets.values()):
            out.append(f"{cid}: no overview asset")
        if not any({"style", "default"} <= set(a.get("roles", [])) for a in assets.values()):
            out.append(f"{cid}: no default style")
        declared = check_assets(cid, cdir, assets, out)
        for local in sorted(cdir.glob("overview-*.tif")) + sorted(cdir.glob("thumbnail.*")):
            if local.resolve() not in declared:
                out.append(f"{cid}: {local.name} is on disk but no asset declares it")
        for link in coll.get("links", []):
            if link.get("rel") != "item":
                continue
            ipath = (cdir / link["href"]).resolve()
            if not ipath.exists():
                out.append(f"{cid}: item {link['href']} is missing")
                continue
            item = json.loads(ipath.read_text())
            check_assets(f"{cid}/{item['id']}", ipath.parent, item.get("assets", {}), out)
    return out


def main() -> int:
    found = problems(ROOT / "catalog", ROOT / "work" / "state")
    for p in found:
        print(f"FAIL {p}")
    if not found:
        print("preflight ok")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
