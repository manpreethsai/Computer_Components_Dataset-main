"""Load component CSV files into pandas DataFrames."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

CATEGORY_FILES: dict[str, str] = {
    "cpu": "cpu.csv",
    "motherboard": "motherboard.csv",
    "memory": "memory.csv",
    "storage": "internal-hard-drive.csv",
    "video_card": "video-card.csv",
    "case": "case.csv",
    "power_supply": "power-supply.csv",
    "cpu_cooler": "cpu-cooler.csv",
    "os": "os.csv",
}

CORE_BUILD_CATEGORIES = [
    "cpu",
    "motherboard",
    "memory",
    "storage",
    "video_card",
    "power_supply",
    "case",
    "cpu_cooler",
    "os",
]


def load_all_components(data_dir: Path) -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = {}
    for category, filename in CATEGORY_FILES.items():
        path = data_dir / filename
        if not path.exists():
            continue
        df = pd.read_csv(path)
        df = df.dropna(how="all")
        frames[category] = df
    return frames
