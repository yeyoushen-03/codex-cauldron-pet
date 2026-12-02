#!/usr/bin/env python3
"""Build a Codex V2 cauldron pet from the supplied contact sheet."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "references" / "source-character.png"
FRAMES = ROOT / "frames"
PREVIEWS = ROOT / "previews"
CELL_W, CELL_H = 192, 208
ATLAS_W, ATLAS_H = 1536, 2288

# The contact sheet contains four upper poses and three lower poses.
BOXES = {
    "front": (24, 52, 350, 570),
    "left": (360, 64, 632, 570),
    "back": (625, 66, 937, 570),
    "right": (944, 68, 1248, 570),
    "top": (12, 650, 354, 1118),
    "sleep": (676, 660, 1034, 1145),
}


def cutout(crop: Image.Image, name: str) -> Image.Image:
    """Remove the warm paper background while retaining pale smoke."""
    rgb = np.array(crop.convert("RGB"))
    h, w = rgb.shape[:2]
    mask = np.full((h, w), cv2.GC_PR_BGD, dtype=np.uint8)
    # Border is known background. Keep the inner rectangle as probable foreground.
    mask[18:-18, 14:-14] = cv2.GC_PR_FGD
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(rgb, mask, None, bgd, fgd, 5, cv2.GC_INIT_WITH_MASK)
    keep = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

    # Preserve smoke that is too close to the paper tone for GrabCut, but reject the ground shadow.
    border = np.concatenate([
        rgb[:18].reshape(-1, 3),
        rgb[-18:].reshape(-1, 3),
        rgb[:, :14].reshape(-1, 3),
        rgb[:, -14:].reshape(-1, 3),
    ], axis=0)
    bg = np.median(border, axis=0)
    distance = np.linalg.norm(rgb.astype(np.float32) - bg.astype(np.float32), axis=2)
    keep[(distance > 9) & (np.indices((h, w))[0] < h - 52)] = 255
    keep[:4] = 0
    keep[-42:] = 0
    keep[:, :4] = 0
    keep[:, -4:] = 0
    yy = np.indices((h, w))[0]
    pale_ground = (
        (yy > int(h * 0.78))
        & (rgb[:, :, 0] > 180)
        & (rgb[:, :, 1] > 155)
        & (rgb[:, :, 2] > 125)
        & (rgb.max(axis=2) - rgb.min(axis=2) < 95)
    )
    keep[pale_ground] = 0
    if name == "sleep":
        # Remove the lower-right pose's decorative speech bubble before reuse.
        keep[100:200, 245:350] = 0
    keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))

    rgba = np.dstack([rgb, keep])
    # Clear residual low-alpha paper pixels and hidden RGB to avoid pale fringes after resampling.
    rgba[keep < 18, :3] = 0
    rgba[keep < 18, 3] = 0
    image = Image.fromarray(rgba, "RGBA")
    image.save(FRAMES / f"{name}.png")
    return image


def crop_source() -> dict[str, Image.Image]:
    source = Image.open(SOURCE).convert("RGB")
    out: dict[str, Image.Image] = {}
    for name, (x1, y1, x2, y2) in BOXES.items():
        out[name] = cutout(source.crop((x1, y1, x2, y2)), name)
    return out


def fit_cell(image: Image.Image, scale: float = 1.0, y_shift: int = 0, flip: bool = False) -> Image.Image:
    if flip:
        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    alpha = image.getchannel("A")
    bbox = alpha.getbbox()
    if bbox is None:
        return Image.new("RGBA", (CELL_W, CELL_H))
    image = image.crop(bbox)
    max_w, max_h = 166 * scale, 186 * scale
    factor = min(max_w / image.width, max_h / image.height)
    resized = image.resize((max(1, round(image.width * factor)), max(1, round(image.height * factor))), Image.Resampling.LANCZOS)
    cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    x = (CELL_W - resized.width) // 2
    y = CELL_H - 14 - resized.height + y_shift
    cell.alpha_composite(resized, (x, y))
    return cell


def sequence(image: Image.Image, count: int, *, flip: bool = False, scale: list[float] | None = None, shifts: list[int] | None = None) -> list[Image.Image]:
    scales = scale or [1.0] * count
    offsets = shifts or [0] * count
    return [fit_cell(image, scales[i], offsets[i], flip) for i in range(count)]


def build() -> None:
    FRAMES.mkdir(parents=True, exist_ok=True)
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    poses = crop_source()
    for stale_frame in FRAMES.glob("*.png"):
        if stale_frame.stem not in poses:
            stale_frame.unlink()
    atlas = Image.new("RGBA", (ATLAS_W, ATLAS_H), (0, 0, 0, 0))
    rows: dict[str, list[str]] = {}

    row_sequences = {
        "idle": sequence(poses["front"], 6, scale=[0.98, 1.0, 1.02, 1.0, 0.98, 1.0], shifts=[1, 0, -1, 0, 1, 0]),
        "running-right": sequence(poses["right"], 8, scale=[0.98, 1.0, 1.02, 1.0, 0.98, 1.0, 1.02, 1.0], shifts=[1, 0, -1, -2, -1, 0, 1, 2]),
        "running-left": sequence(poses["left"], 8, scale=[0.98, 1.0, 1.02, 1.0, 0.98, 1.0, 1.02, 1.0], shifts=[1, 0, -1, -2, -1, 0, 1, 2]),
        "waving": sequence(poses["front"], 4, scale=[1.0, 1.04, 1.0, 0.98], shifts=[0, -2, 0, 1]),
        # The underside pose reads as four legs at Codex's display size.
        # Keep the standard row present but use a front-facing fallback.
        "jumping": sequence(poses["front"], 5, scale=[0.96, 0.98, 1.0, 0.98, 0.96], shifts=[1, 0, -1, 0, 1]),
        "failed": sequence(poses["top"], 8, scale=[1.0, 0.98, 0.96, 0.98, 1.0, 1.02, 1.0, 0.98], shifts=[0, 1, 2, 2, 1, 0, -1, 0]),
        "waiting": sequence(poses["sleep"], 6, scale=[0.98, 1.0, 1.02, 1.0, 0.98, 1.0], shifts=[1, 0, -1, 0, 1, 0]),
        "running": sequence(poses["back"], 6, scale=[0.98, 1.0, 1.02, 1.0, 0.98, 1.0], shifts=[1, 0, -1, 0, 1, 0]),
        "review": sequence(poses["sleep"], 6, scale=[1.0, 1.02, 1.0, 0.98, 1.0, 1.02], shifts=[0, -1, 0, 1, 0, -1]),
    }

    for row, (name, frames) in enumerate(row_sequences.items()):
        rows[name] = []
        for col, frame in enumerate(frames):
            atlas.alpha_composite(frame, (col * CELL_W, row * CELL_H))
            rows[name].append(f"{name}-{col + 1:02d}")

    # Reserved neutral fallback slot used by the Codex validator.
    atlas.alpha_composite(fit_cell(poses["front"]), (6 * CELL_W, 0))
    directions = ["000", "022.5", "045", "067.5", "090", "112.5", "135", "157.5", "180", "202.5", "225", "247.5", "270", "292.5", "315", "337.5"]
    look_sources = [
        poses["front"], poses["right"], poses["right"], poses["right"],
        poses["right"], poses["sleep"], poses["top"], poses["front"],
        poses["back"], poses["left"], poses["left"], poses["left"],
        poses["left"], poses["sleep"], poses["top"], poses["front"],
    ]
    for index, (direction, source) in enumerate(zip(directions, look_sources)):
        row, col = 9 + index // 8, index % 8
        atlas.alpha_composite(fit_cell(source, 0.98 if source is not poses["front"] else 1.0), (col * CELL_W, row * CELL_H))

    atlas.save(ROOT / "spritesheet.webp", "WEBP", lossless=True, method=6)
    contact = Image.new("RGBA", (CELL_W * 8, CELL_H * 11), (34, 31, 26, 255))
    contact.alpha_composite(atlas)
    contact.convert("RGB").save(PREVIEWS / "contact-sheet.png")

    metadata = {
        "id": "cauldron-codex-pet",
        "displayName": "鼎灵",
        "description": "以香炉为形的 Codex 桌面宠物，保留三炷香、烟气、橄榄绿釉面和几何纹饰。",
        "spriteVersionNumber": 2,
        "spritesheetPath": "spritesheet.webp",
        "sourceReference": "references/source-character.png",
        "atlas": {"columns": 8, "rows": 11, "cellWidth": CELL_W, "cellHeight": CELL_H, "width": ATLAS_W, "height": ATLAS_H},
        "rows": rows,
        "lookDirections": directions,
        "lookMapping": {
            direction: {"sourcePose": pose, "approximate": True}
            for direction, pose in zip(directions, ["front", "right", "right", "right", "right", "sleep", "top", "front", "back", "left", "left", "left", "left", "sleep", "top", "front"])
        },
        "motionNote": "动作行复用单张接触表姿态并做轻微缩放或垂直位移，不能表达真实挥手、步态或跳跃循环。跳跃行回退为正面姿态。",
        "lookNote": "十六个方向格由正面、侧面、背面、俯视和闭眼姿态近似组成，不代表精确的视线方向。底视姿态在小尺寸下容易被看成四条腿，因此157.5和337.5方向回退为正面姿态。",
    }
    (ROOT / "pet.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    build()
