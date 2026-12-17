"""Cleaning log: every dropped row and every modified value is counted per source and rule."""
from __future__ import annotations

import pandas as pd


class CleaningLog:
    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.dropped: list[pd.DataFrame] = []

    def drop(self, df: pd.DataFrame, mask: pd.Series, rule: str, detail: str) -> pd.DataFrame:
        """Remove the rows where `mask` is True, record them, return the remaining rows."""
        mask = mask.fillna(False).astype(bool)
        gone = df.loc[mask, ["source", "id_annonce"]].assign(regle=rule)
        self.dropped.append(gone)
        self._record("drop", rule, detail, df.loc[mask, "source"])
        return df.loc[~mask].copy()

    def change(self, df: pd.DataFrame, mask: pd.Series, rule: str, detail: str) -> None:
        """Record how many rows a value-level rule modified (the change itself is done by the caller)."""
        self._record("change", rule, detail, df.loc[mask.fillna(False).astype(bool), "source"])

    def count(self, df: pd.DataFrame, label: str) -> None:
        self._record("count", label, "", df["source"])

    def _record(self, kind: str, rule: str, detail: str, sources: pd.Series) -> None:
        by_source = {k: int(v) for k, v in sources.value_counts().items()}
        self.steps.append({"type": kind, "regle": rule, "detail": detail,
                           "lignes": int(len(sources)), "par_source": by_source})

    def dropped_rows(self) -> pd.DataFrame:
        if not self.dropped:
            return pd.DataFrame(columns=["source", "id_annonce", "regle"])
        return pd.concat(self.dropped, ignore_index=True)

    def as_table(self) -> pd.DataFrame:
        return pd.DataFrame([{k: v for k, v in s.items() if k != "par_source"} | s["par_source"] for s in self.steps])
