#!/usr/bin/env python3
"""Validate the generated Codex V2 pet package."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parent
ATLAS = ROOT / "spritesheet.webp"
META = ROOT / "pet.json"


def main() -> None:
    metadata = json.loads(META.read_text())
    image = Image.open(ATLAS).convert("RGBA")
    assert image.size == (1536, 2288), image.size
    assert metadata["spritesheetPath"] == ATLAS.name
    assert metadata["atlas"] == {"columns": 8, "rows": 11, "cellWidth": 192, "cellHeight": 208, "width": 1536, "height": 2288}
    assert len(metadata["lookMapping"]) == 16
    assert all(item["approximate"] for item in metadata["lookMapping"].values())
    assert "不能表达真实挥手、步态或跳跃循环" in metadata["motionNote"]
    assert "不代表精确" in metadata["lookNote"]
    assert "跳跃行回退为正面姿态" in metadata["motionNote"]
    assert metadata["lookMapping"]["157.5"]["sourcePose"] == "front"
    assert metadata["lookMapping"]["337.5"]["sourcePose"] == "front"
    assert not (ROOT / "frames" / "bottom.png").exists()

    sleep_pose = Image.open(ROOT / "frames" / "sleep.png").convert("RGBA")
    assert sleep_pose.getchannel("A").crop((245, 100, 350, 190)).getbbox() is None

    alpha = image.getchannel("A")
    occupied = []
    for row in range(11):
        for col in range(8):
            cell = alpha.crop((col * 192, row * 208, (col + 1) * 192, (row + 1) * 208))
            if cell.getbbox():
                occupied.append((row, col, cell.getbbox()))

    assert len(occupied) == 74, len(occupied)
    for row, col, bbox in occupied:
        left, top, right, bottom = bbox
        assert left >= 0 and top >= 0 and right <= 192 and bottom <= 208
        assert right - left <= 184, (row, col, bbox)
        assert bottom - top <= 198, (row, col, bbox)

    print(json.dumps({
        "status": "ok",
        "atlas": list(image.size),
        "mode": image.mode,
        "occupiedCells": len(occupied),
        "expectedOccupiedCells": 74,
        "metadataId": metadata["id"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
