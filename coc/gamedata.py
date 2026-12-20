"""Spieldaten (Kosten, Bauzeiten, Voraussetzungen) laden.

Quelle: die öffentliche Spieldaten-Datei von ClashKing (assets.clashk.ing),
wird lokal in .cache/ zwischengespeichert und wöchentlich erneuert.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

SOURCES = [
    "https://assets.clashk.ing/static_data.json",
    "https://assets.clashk.ing/static_data",
]
CACHE_FILE = Path(os.environ.get("COC_CACHE_DIR", ".cache")) / "static_data.json"
MAX_AGE = 24 * 3600           # täglich prüfen, ob es neue Spieldaten gibt

# Kategorien in der Spieldaten-Datei -> unsere Art
SECTIONS = {
    "buildings": "building",
    "traps": "trap",
    "troops": "unit",
    "spells": "spell",
    "heroes": "hero",
    "pets": "pet",
    "guardians": "guardian",
}


def _download() -> dict:
    last_err = None
    for url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "coc-upgrade-planner"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last_err = e
    raise RuntimeError(f"Spieldaten konnten nicht geladen werden: {last_err}")


def _remote_modified() -> float | None:
    """Last-Modified der Quelle (günstige HEAD-Anfrage)."""
    from email.utils import parsedate_to_datetime
    try:
        req = urllib.request.Request(SOURCES[0], method="HEAD", headers={"User-Agent": "coc-upgrade-planner"})
        with urllib.request.urlopen(req, timeout=20) as r:
            lm = r.headers.get("Last-Modified")
        return parsedate_to_datetime(lm).timestamp() if lm else None
    except Exception:  # noqa: BLE001
        return None


def load_raw(force: bool = False) -> dict:
    if CACHE_FILE.exists() and not force:
        age = time.time() - CACHE_FILE.stat().st_mtime
        if age < MAX_AGE:
            return json.loads(CACHE_FILE.read_text("utf-8"))
        remote = _remote_modified()
        if remote and remote <= CACHE_FILE.stat().st_mtime:
            CACHE_FILE.touch()            # Quelle unverändert → Cache weiter nutzen
            return json.loads(CACHE_FILE.read_text("utf-8"))
    try:
        data = _download()
    except RuntimeError:
        if CACHE_FILE.exists():  # lieber alte Daten als gar keine
            return json.loads(CACHE_FILE.read_text("utf-8"))
        raise
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(data), "utf-8")
    return data


class GameData:
    """Zugriff auf Spielobjekte über ihre Export-ID."""

    def __init__(self, raw: dict):
        self.by_id: dict[int, dict] = {}
        self.kind: dict[int, str] = {}
        for section, kind in SECTIONS.items():
            for obj in raw.get(section, []):
                self.by_id[obj["_id"]] = obj
                self.kind[obj["_id"]] = kind
        self._shift_research()
        self._apply_overrides()
        self._estimate_missing()
        th = self.by_id.get(1000001)
        # Wie viele Gebäude/Fallen von jeder Sorte pro Rathaus-Level erlaubt sind
        self._unlocks: dict[int, dict[int, int]] = {}
        if th:
            running: dict[int, int] = {}
            for lvl in sorted(th["levels"], key=lambda l: l["level"]):
                for u in lvl.get("unlocks", []) or []:
                    running[u["_id"]] = running.get(u["_id"], 0) + int(u.get("quantity", 0))
                self._unlocks[lvl["level"]] = dict(running)

    def _shift_research(self) -> None:
        """Bei Truppen, Zaubern, Belagerung, Helden, Begleitern und Wächtern stehen Zeit/Kosten in der
        Quelle (wie in den Spiel-CSVs) beim AUSGANGS-Level: Eintrag L = Upgrade L → L+1, das Max-Level hat 0.
        Der Planer rechnet mit „Eintrag L = Upgrade auf L“ (wie bei Gebäuden) → um eins nach oben schieben.
        Anforderungen (Rathaus/Labor/…) gelten dagegen schon für das Ziel-Level und bleiben."""
        keys = ("upgrade_time", "upgrade_cost", "upgrade_resource")
        for obj in self.by_id.values():
            levels = sorted(obj.get("levels", []) or [], key=lambda l: l["level"])
            if not levels or "upgrade_time" not in levels[0] or obj.get("_shifted"):
                continue
            prev = {k: None for k in keys}
            for l in levels:
                cur = {k: l.get(k) for k in keys}
                for k in keys:
                    if prev[k] is None and k != "upgrade_resource":
                        l[k] = 0
                    elif prev[k] is not None:
                        l[k] = prev[k]
                prev = cur
            obj["_shifted"] = True

    def _apply_overrides(self) -> None:
        """Eigene Level aus config.toml ([[extra_levels]]) – für neue Level, die die Quelle noch nicht kennt."""
        import re
        import tomllib
        from pathlib import Path as _P
        try:
            cfg = tomllib.loads(_P(os.environ.get("COC_CONFIG", "config.toml")).read_text("utf-8"))
        except Exception:  # noqa: BLE001
            return
        by_name = {o["name"].lower(): o for o in self.by_id.values()}
        from .names_de import DE, DE_MANUAL
        for tbl in (DE_MANUAL, DE):
            by_name.update({de.lower(): self.by_id_name(en) for en, de in tbl.items() if self.by_id_name(en)})

        def secs(v) -> int:
            if isinstance(v, (int, float)):
                return int(v)
            total = 0
            for num, unit in re.findall(r"(\d+)\s*([tdhm])", str(v).lower()):
                total += int(num) * {"t": 86400, "d": 86400, "h": 3600, "m": 60}[unit]
            return total

        for e in cfg.get("extra_levels", []) or []:
            obj = by_name.get(str(e.get("name", "")).lower())
            if not obj or "level" not in e:
                continue
            lvl = int(e["level"])
            is_building = "build_time" in (obj["levels"][0] if obj["levels"] else {})
            entry = next((l for l in obj["levels"] if l["level"] == lvl), None)
            if entry is None:
                entry = {"level": lvl}
                obj["levels"].append(entry)
                obj["levels"].sort(key=lambda l: l["level"])
            entry["build_time" if is_building else "upgrade_time"] = secs(e.get("time", 0))
            entry["build_cost" if is_building else "upgrade_cost"] = int(e.get("cost", 0))
            if e.get("resource"):
                entry["upgrade_resource"] = {"gold": "Gold", "elixier": "Elixir", "elixir": "Elixir",
                                             "dunkles elixier": "Dark Elixir", "dark elixir": "Dark Elixir"}.get(
                    str(e["resource"]).lower(), e["resource"])
            entry["required_townhall"] = int(e.get("townhall", entry.get("required_townhall") or 0)) or None
            for k in ("required_lab_level", "required_hero_tavern_level", "required_pet_house_level"):
                if e.get(k.replace("required_", "")):
                    entry[k] = int(e[k.replace("required_", "")])
            entry["manual"] = True

    def by_id_name(self, name: str):
        return next((o for o in self.by_id.values() if o["name"] == name), None)

    def _estimate_missing(self) -> None:
        """Neue Level (z. B. Labor 17 / Rathaus 19) stehen teils ohne Zeit/Kosten in den Daten.
        Die gibt es im Spiel aber schon → Werte vom letzten bekannten Level übernehmen (geschätzt)."""
        for obj in self.by_id.values():
            last = None
            for l in sorted(obj.get("levels", []), key=lambda l: l["level"]):
                t = l.get("build_time", l.get("upgrade_time")) or 0
                c = l.get("build_cost", l.get("upgrade_cost")) or 0
                if t or c:
                    last = (t, c)
                    continue
                real = l.get("required_lab_level") or l.get("required_hero_tavern_level") or \
                    l.get("required_pet_house_level") or l.get("manual")
                if l["level"] > 1 and real and last:
                    key_t = "build_time" if "build_time" in l else "upgrade_time"
                    key_c = "build_cost" if "build_cost" in l else "upgrade_cost"
                    l[key_t], l[key_c] = last
                    l["estimated"] = True

    @classmethod
    def load(cls, force: bool = False) -> "GameData":
        return cls(load_raw(force))

    def get(self, data_id: int) -> dict | None:
        return self.by_id.get(data_id)

    def name(self, data_id: int) -> str:
        obj = self.by_id.get(data_id)
        return obj["name"] if obj else f"#{data_id}"

    def level(self, data_id: int, level: int) -> dict | None:
        obj = self.by_id.get(data_id)
        if not obj:
            return None
        for l in obj.get("levels", []):
            if l.get("level") == level:
                return l
        return None

    def max_count(self, data_id: int, th_level: int) -> int:
        return self._unlocks.get(th_level, {}).get(data_id, 0)

    def allowed_ids(self, th_level: int) -> dict[int, int]:
        return self._unlocks.get(th_level, {})

    @staticmethod
    def upgrade_info(obj: dict, lvl: dict) -> tuple[int, int, str]:
        """(Dauer in s, Kosten, Rohstoff) für das Erreichen dieses Levels."""
        duration = int(lvl.get("build_time", lvl.get("upgrade_time", 0)) or 0)
        cost = lvl.get("build_cost", lvl.get("upgrade_cost", 0)) or 0
        if isinstance(cost, dict):  # z. B. Ausrüstung mit Erzen – nicht relevant
            cost = 0
        res = lvl.get("upgrade_resource") or obj.get("upgrade_resource") or "?"
        return duration, int(cost), res
