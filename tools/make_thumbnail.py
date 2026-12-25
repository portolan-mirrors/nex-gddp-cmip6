"""Render each collection's 3:2 thumbnail from its default overview.

The frame is 1024 x 683 px in Web Mercator over the Esri World Light Gray
canvas, coloured with the overview's own class colours (from the collection's
``classification:classes``), nearest-neighbour. Class 0 (no data) is
transparent. A render with less than a fifth of the frame coloured fails and
keeps the previous thumbnail. Run tools/build_catalog.py first (it writes the
classes), then this, then tools/build_catalog.py again (it records the
thumbnail's size and checksum).

    python tools/make_thumbnail.py [collection ...]
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CATALOG  # noqa: E402

W, H = 1024, 683
R = 6378137.0
FRAME = (15.0, 22.0, 330.0)  # centre lon, centre lat, width in degrees
BASEMAP = """<GDAL_WMS><Service name="TMS"><ServerUrl>https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/${z}/${y}/${x}</ServerUrl></Service>
<DataWindow><UpperLeftX>-20037508.34</UpperLeftX><UpperLeftY>20037508.34</UpperLeftY><LowerRightX>20037508.34</LowerRightX><LowerRightY>-20037508.34</LowerRightY><TileLevel>15</TileLevel><TileCountX>1</TileCountX><TileCountY>1</TileCountY><YOrigin>top</YOrigin></DataWindow>
<Projection>EPSG:3857</Projection><BlockSizeX>256</BlockSizeX><BlockSizeY>256</BlockSizeY><BandsCount>3</BandsCount></GDAL_WMS>"""
MIN_COVER = 0.2


def bounds(lon: float, lat: float, width: float) -> list[float]:
    cx = R * math.radians(lon)
    cy = R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    hw = R * math.radians(width) / 2
    hh = hw * H / W
    return [cx - hw, cy - hh, cx + hw, cy + hh]


def warp(path: str, b: list[float], alg: str, tmp: Path) -> np.ndarray:
    out = tmp / f"{Path(path).stem}-frame.tif"
    env = dict(os.environ, GDAL_DEFAULT_WMS_CACHE_PATH=str(tmp / "wmscache"))
    subprocess.run(["gdalwarp", "-q", "-overwrite", "-t_srs", "EPSG:3857", "-te", *map(str, b),
                    "-ts", str(W), str(H), "-r", alg, "-dstnodata", "0", path, str(out)],
                   check=True, cwd=tmp, env=env)
    with rasterio.open(out) as ds:
        return ds.read()


def default_overview(coll: dict) -> tuple[str, list[dict]]:
    style = next(a for a in coll["assets"].values()
                 if "style" in a["roles"] and "default" in a["roles"])
    kind = Path(style["href"]).stem
    a = coll["assets"][f"overview-{kind}"]
    return a["href"], a["classification:classes"]


def render(cdir: Path) -> float:
    coll = json.loads((cdir / "collection.json").read_text())
    href, classes = default_overview(coll)
    lut = np.zeros((256, 4), dtype=np.float32)
    for c in classes:
        if not c.get("nodata"):
            h = c["color_hint"]
            lut[c["value"]] = [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255]
    b = bounds(*FRAME)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        (tmp / "basemap.xml").write_text(BASEMAP)
        base = warp(str(tmp / "basemap.xml"), b, "bilinear", tmp).transpose(1, 2, 0).astype(np.float32)
        cls = warp(str((cdir / href).resolve()), b, "near", tmp)[0]
    rgba = lut[cls]
    alpha = rgba[..., 3:4] / 255 * 0.9
    img = base * (1 - alpha) + rgba[..., :3] * alpha
    cover = float((rgba[..., 3] > 0).mean())
    if cover < MIN_COVER:
        raise SystemExit(f"{cdir.name}: only {cover:.0%} of the frame is coloured; keeping "
                         "the previous thumbnail")
    Image.fromarray(img.astype(np.uint8)).save(cdir / "thumbnail.png", optimize=True)
    print(f"{cdir.name}: {cover:.0%} coloured")
    return cover


if __name__ == "__main__":
    names = sys.argv[1:] or sorted(p.parent.name for p in CATALOG.glob("*/collection.json"))
    for n in names:
        render(CATALOG / n)
