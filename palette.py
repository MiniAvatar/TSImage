import argparse
import gzip
import json
import os
import re
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np
from PIL import Image


def labs():
    grid = np.indices((32, 32, 32), dtype=np.float32).reshape(3, -1).T
    x = (grid * 8 + 3.5) / 255
    x = np.where(x < 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    lms = x @ np.array([[.41222147, .53633254, .05144599], [.21190350, .68069955, .10739696], [.08830246, .28171884, .62997870]]).T
    return np.cbrt(lms) @ np.array([[.21045426, .79361779, -.00407205], [1.97799850, -2.42859221, .45059371], [.02590404, .78277177, -.80867577]]).T


LAB = labs()


def rgbstr(rgb):
    return "#%02X%02X%02X" % tuple(map(int, rgb[:3]))


def blur(hist):
    h = hist.reshape((32, 32, 32)).astype(np.float32)
    for axis in range(3):
        view = h.swapaxes(0, axis)
        prev = view.copy()
        view[1:] += .61 * prev[:-1]
        view[:-1] += .61 * prev[1:]
    return h.ravel()


def select_rgb(code, indices, rgb, flats):
    p = np.flatnonzero(indices == code)
    if flats[p].any():
        p = p[flats[p]]
    arr = rgb[p[:768]]
    fine = arr.astype(np.int16) & 7
    bins = fine[:, 0] * 64 + fine[:, 1] * 8 + fine[:, 2]
    return arr[np.argmax(bins == np.bincount(bins).argmax())]


def select_colored(rgb, flats, size):
    if len(rgb) < 5:
        return []
    idx = (rgb[:, 0].astype(np.int32) >> 3) * 1024 + (rgb[:, 1].astype(np.int32) >> 3) * 32 + (rgb[:, 2] >> 3)
    hist = np.bincount(idx, minlength=32768)
    solid = np.bincount(idx[flats], minlength=32768)
    density = blur(hist)
    peaks = np.flatnonzero((hist > 0) & (density >= max(5.5, size * .00010)))
    if peaks.size == 0:
        return []
    coords = LAB[peaks]
    light = coords[:, 0]
    hue = coords[:, 1:]
    c = np.sqrt((hue * hue).sum(axis=1))
    unit = hue / np.maximum(.00001, c[:, None])
    weight = (hist[peaks] * .55 + density[peaks] * .45 + solid[peaks] * 1.8) ** .54
    weight *= np.minimum(.175, c) ** 1.18
    weight *= np.clip((.986 - light) * 11, .44, 1)
    weight *= np.clip((light - .085) * 7, .32, 1)
    weight[(c < .018) | (light > .969) | ((light < .27) & (c < .047))] = 0
    if weight.max() < .08:
        return []
    floor = weight.max() * .019
    chosen = []
    for _ in range(6):
        j = weight.argmax()
        if weight[j] <= floor:
            break
        code = peaks[j]
        chosen.append(select_rgb(code, idx, rgb, flats))
        delta = coords - coords[j]
        dl = np.abs(delta[:, 0])
        dist = np.sqrt((dl * .66) ** 2 + delta[:, 1] ** 2 + delta[:, 2] ** 2)
        angle = unit[:, 0] * unit[j, 0] + unit[:, 1] * unit[j, 1]
        too_close = (dist < .061) | ((angle > .904) & (dl < .15))
        likely_shade = (angle > .81) & ((solid[peaks] < max(9, size * .00017)) | (solid[peaks] < hist[peaks] * .23))
        weight[too_close | likely_shade] = 0
        weight *= np.clip(dist / .165, .25, 1) * np.where(angle > .8, .25, 1)
    return chosen


def select_grays(rgb, gray, size, limit):
    if gray.sum() < 9:
        return []
    arr = rgb[gray]
    level = arr[:, 1]
    hist = np.bincount(level, minlength=256)
    count = np.convolve(hist, np.array([1, 2, 3, 6, 3, 2, 1]), mode="same")
    count[hist < max(5, size * .0001)] = 0
    colors = []
    for _ in range(limit):
        j = count.argmax()
        if count[j] < max(80, size * .0012):
            break
        colors.append(arr[np.argmax(level == j)])
        count[max(0, j - 47):j + 48] = 0
    return colors


def sample(path):
    with Image.open(path) as im:
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA" if "transparency" in im.info or im.mode == "LA" else "RGB")
        width = im.width
        data = np.asarray(im).reshape(-1, len(im.getbands()))
    count = max(1, len(data) - width - 1)
    n = min(count, 84000)
    step = count / n
    ix = (np.arange(n) * step + step * .39).astype(np.int64)
    if data.shape[1] == 4:
        ix = ix[data[ix, 3] > 190]
    px = data[ix, :3]
    r, g, b = px.T
    hi = np.maximum(np.maximum(r, g), b)
    lo = np.minimum(np.minimum(r, g), b)
    ok = (lo <= 227) & (hi >= 44) & (hi - lo >= 14)
    ix2 = ix[ok]
    def flat(indices):
        ref = data[indices, :3].astype(np.int16)
        return (np.max(np.abs(data[(indices + 1).clip(max=len(data)-1), :3] - ref), axis=1) < 9) & (np.max(np.abs(data[(indices + width).clip(max=len(data)-1), :3] - ref), axis=1) < 9)
    colors = select_colored(px[ok], flat(ix2), n)
    if len(colors) < 2:
        gray = (hi < 235) & (lo > 30) & (hi - lo < 13)
        grays = select_grays(px[gray], flat(ix[gray]), n, 3 if not colors else 1)
        colors.extend(grays)
    if not colors and len(px):
        j = np.argmin(hi)
        if hi[j] < 235:
            colors.append(px[j])
    return [rgbstr(color) for color in colors]


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value) or ".." in value:
        raise ValueError(f"Invalid image ID: {value!r}")
    return value


def media_path(root, relative):
    if not isinstance(relative, str):
        raise ValueError(f"Invalid media path: {relative!r}")
    parts = relative.split("/")
    for part in parts:
        if not re.fullmatch(r"[\w.+ -]+", part) or part.endswith((".", " ")):
            raise ValueError(f"Invalid media path: {relative!r}")
        if re.fullmatch(r"(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", part, re.I):
            raise ValueError(f"Reserved filename: {part!r}")
    path = root.joinpath(*parts).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Media path escapes its root: {relative!r}")
    return path


def entries(atlas, root, only):
    favored = {identifier(row["id"]) for row in atlas.get("curated", [])}
    for row in atlas["screening"]:
        key = identifier(row["id"])
        if only and only != key:
            continue
        thumb = media_path(root, f"thumbs/{key}.webp")
        original = media_path(root, f"figures/{key}.png")
        prefer_original = key in favored or row.get("primary") in {"T", "L", "R"}
        use_original = (prefer_original and original.is_file()) or not thumb.is_file()
        yield key, original if use_original else thumb

    for name, row in atlas.get("publicArt", {}).items():
        key = identifier(row.get("id", name))
        if key != name:
            raise ValueError(f"Inconsistent media key: {name!r}")
        if only and only.partition("@")[0] != key:
            continue
        media_path(root, row["path"])
        thumb = media_path(root, row["mini"])
        if row["media"] != "slides":
            if not only or only == key:
                yield key, thumb
            continue
        match = re.fullmatch(r"(.+)-\d{3,}\.webp", row["path"])
        pages = int(row["pages"])
        if not match or pages < 1:
            raise ValueError(f"Invalid slide deck: {key}")
        if only:
            page = int(only.partition("@")[2] or row.get("cover", 1))
            if not 1 <= page <= pages:
                raise ValueError(f"Page outside slide deck: {only}")
            selected = [page]
        else:
            selected = range(1, pages + 1)
        for page in selected:
            yield f"{key}@{page}", media_path(root, f"{match[1]}-{page:03d}.webp")


def compressed(path):
    if path.name.endswith(".json.gz"):
        return True
    if path.name.endswith(".json"):
        return False
    raise ValueError(f"Expected .json or .json.gz: {path}")


def write_result(output, result):
    data = (json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    if output is None:
        sys.stdout.buffer.write(data)
        return
    if compressed(output):
        data = gzip.compress(data, mtime=0)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = tempfile.NamedTemporaryFile(dir=output.parent, delete=False)
    try:
        with temp:
            temp.write(data)
        os.replace(temp.name, output)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def extract(path):
    colors = sample(path)
    if not colors:
        raise ValueError(f"No visible foreground colors in {path}")
    return colors


def run(args):
    if args.output:
        compressed(args.output)
        if args.output.resolve() == (args.atlas or args.image).resolve():
            raise ValueError("Output must differ from the input file")
    if args.image:
        write_result(args.output, extract(args.image))
        return
    root = args.media.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Expected a media directory: {root}")
    opener = gzip.open if compressed(args.atlas) else open
    with opener(args.atlas, "rt", encoding="utf-8-sig") as stream:
        atlas = json.load(stream)
    colors = {}
    for key, path in entries(atlas, root, args.only):
        if key in colors:
            raise ValueError(f"Duplicate image ID: {key}")
        colors[key] = extract(path)
        if len(colors) % 1000 == 0:
            print(f"Processed {len(colors)} images", file=sys.stderr)
    if not colors:
        raise ValueError(f"Unknown image ID: {args.only}" if args.only else "Empty atlas")
    write_result(args.output, colors)


def main():
    parser = argparse.ArgumentParser(description="Extract up to six representative sRGB colors from an image or TSImage catalog.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("image", nargs="?", type=Path, help="Image to sample directly")
    source.add_argument("--atlas", type=Path, help="TSImage catalog (.json or .json.gz)")
    parser.add_argument("--media", type=Path, help="Root of the catalog's media directories")
    parser.add_argument("--only", metavar="ID", help="Select one catalog ID or DECK@PAGE. A deck ID alone selects its cover.")
    parser.add_argument("--output", type=Path, help="Write .json or .json.gz after all samples succeed (default: stdout)")
    args = parser.parse_args()
    if args.atlas and not args.media:
        parser.error("--atlas requires --media")
    if args.image and (args.media or args.only is not None):
        parser.error("--media and --only require --atlas")
    if args.only is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*(?:@[1-9][0-9]*)?", args.only):
        parser.error("Expected an image ID or DECK@PAGE")
    try:
        run(args)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, EOFError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
