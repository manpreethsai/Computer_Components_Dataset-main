"""Search and filter components from loaded CSV data."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.data.parsers import parse_capacity_gb, parse_memory_modules, parse_price


class ComponentRepository:
    def __init__(self, frames: dict[str, pd.DataFrame]):
        self._frames = frames

    def search(
        self,
        category: str,
        *,
        max_price: float | None = None,
        min_price: float | None = None,
        socket: str | None = None,
        form_factor: str | None = None,
        name_contains: str | None = None,
        min_capacity_gb: int | None = None,
        min_total_ram_gb: int | None = None,
        sort_by: str = "price",
        ascending: bool = True,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        if category not in self._frames:
            return []

        df = self._frames[category].copy()
        if "price" in df.columns:
            df["_price"] = df["price"].apply(parse_price)
        else:
            df["_price"] = 0.0

        # Exclude placeholder/zero-price rows that break budget ranking.
        df = df[df["_price"] > 1.0]

        if max_price is not None:
            df = df[df["_price"] <= max_price]
        if min_price is not None:
            df = df[df["_price"] >= min_price]
        if socket and "socket" in df.columns:
            df = df[df["socket"].astype(str).str.upper() == socket.upper()]
        if form_factor and "form_factor" in df.columns:
            df = df[df["form_factor"].astype(str).str.contains(form_factor, case=False, na=False)]
        if name_contains and "name" in df.columns:
            df = df[df["name"].astype(str).str.contains(name_contains, case=False, na=False)]
        if min_capacity_gb is not None and "capacity" in df.columns:
            df = df[df["capacity"].apply(parse_capacity_gb) >= min_capacity_gb]
        if min_total_ram_gb is not None and "modules" in df.columns:
            df = df[df["modules"].apply(lambda v: parse_memory_modules(v)[2]) >= min_total_ram_gb]

        if sort_by == "price" and "_price" in df.columns:
            df = df.sort_values("_price", ascending=ascending)
        elif sort_by == "core_count" and "core_count" in df.columns:
            df = df.sort_values("core_count", ascending=not ascending)
        elif sort_by == "wattage" and "wattage" in df.columns:
            df = df.sort_values("wattage", ascending=ascending)

        results: list[dict[str, Any]] = []
        for _, row in df.head(limit).iterrows():
            item = row.to_dict()
            item["price"] = parse_price(item.get("price"))
            if category == "memory" and "modules" in item:
                sticks, gb_per, total = parse_memory_modules(item["modules"])
                item["ram_sticks"] = sticks
                item["ram_gb_per_stick"] = gb_per
                item["ram_total_gb"] = total
            if category == "storage" and "capacity" in item:
                item["capacity_gb"] = parse_capacity_gb(item["capacity"])
            results.append(item)
        return results

    def get_by_name(self, category: str, name: str) -> dict[str, Any] | None:
        matches = self.search(category, name_contains=name, limit=50)
        for item in matches:
            if str(item.get("name", "")).lower() == name.lower():
                return item
        return matches[0] if matches else None

    def categories(self) -> list[str]:
        return list(self._frames.keys())
