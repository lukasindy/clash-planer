"""Deutsche Anzeigenamen. Alles, was hier fehlt, erscheint mit dem englischen Namen.

Du kannst jederzeit Einträge ergänzen oder ändern – sie dienen nur der Anzeige.
In config.toml werden immer die englischen Namen verwendet.
"""

DE = {
    # Gebäude
    "Army Camp": "Armeelager",
    "Town Hall": "Rathaus",
    "Elixir Collector": "Elixiersammler",
    "Elixir Storage": "Elixierlager",
    "Gold Mine": "Goldmine",
    "Gold Storage": "Goldlager",
    "Barracks": "Kaserne",
    "Laboratory": "Labor",
    "Cannon": "Kanone",
    "Archer Tower": "Bogenschützenturm",
    "Wall": "Mauer",
    "Wizard Tower": "Magierturm",
    "Air Defense": "Luftabwehr",
    "Mortar": "Mörser",
    "Clan Castle": "Clanburg",
    "Builder's Hut": "Bauarbeiterhütte",
    "Hidden Tesla": "Verborgene Tesla",
    "Spell Factory": "Zauberfabrik",
    "X-Bow": "X-Bogen",
    "Dark Elixir Drill": "Dunkler-Elixier-Bohrer",
    "Dark Elixir Storage": "Dunkles-Elixier-Lager",
    "Dark Barracks": "Dunkle Kaserne",
    "Inferno Tower": "Inferno-Turm",
    "Air Sweeper": "Luftfeger",
    "Dark Spell Factory": "Dunkle Zauberfabrik",
    "Eagle Artillery": "Adlerartillerie",
    "Bomb Tower": "Bombenturm",
    "Workshop": "Werkstatt",
    "Pet House": "Begleiterhaus",
    "Blacksmith": "Schmiede",
    "Hero Hall": "Heldenhalle",
    "Spell Tower": "Zauberturm",
    "Monolith": "Monolith",
    # Fallen
    "Bomb": "Bombe",
    "Spring Trap": "Sprungfeder",
    "Air Bomb": "Luftbombe",
    "Giant Bomb": "Riesenbombe",
    "Seeking Air Mine": "Suchende Luftmine",
    "Skeleton Trap": "Skelettfalle",
    "Tornado Trap": "Tornadofalle",
    # Helden
    "Barbarian King": "Barbarenkönig",
    "Archer Queen": "Bogenschützenkönigin",
    "Grand Warden": "Großer Wächter",
    # Zauber
    "Lightning Spell": "Blitzzauber",
    "Healing Spell": "Heilzauber",
    "Rage Spell": "Wutzauber",
    "Jump Spell": "Sprungzauber",
    "Freeze Spell": "Frostzauber",
    "Clone Spell": "Klonzauber",
    "Poison Spell": "Giftzauber",
    "Earthquake Spell": "Erdbebenzauber",
    "Haste Spell": "Eilzauber",
    "Skeleton Spell": "Skelettzauber",
    "Bat Spell": "Fledermauszauber",
    "Invisibility Spell": "Unsichtbarkeitszauber",
    # Truppen
    "Barbarian": "Barbar",
    "Archer": "Bogenschützin",
    "Goblin": "Kobold",
    "Giant": "Riese",
    "Wall Breaker": "Mauerbrecher",
    "Balloon": "Ballon",
    "Wizard": "Magier",
    "Healer": "Heilerin",
    "Dragon": "Drache",
    "Minion": "Lakai",
    "Hog Rider": "Schweinereiter",
    "Valkyrie": "Walküre",
    "Witch": "Hexe",
    "Lava Hound": "Lavahund",
    "Baby Dragon": "Babydrache",
    "Miner": "Schürfer",
    "Electro Dragon": "Elektrodrache",
}


# Offizielle deutsche Spielnamen (aus den Übersetzungen des Spiels, über ClashKing).
# Sie haben Vorrang; die Liste oben bleibt als Ersatz und als Alias (z. B. in config.toml).
import json as _json
from pathlib import Path as _Path

DE_MANUAL = dict(DE)
try:
    DE_OFFICIAL = _json.loads((_Path(__file__).with_name("names_de_official.json")).read_text("utf-8"))
except Exception:  # noqa: BLE001
    DE_OFFICIAL = {}
DE = {**DE_MANUAL, **DE_OFFICIAL}


def de_name(name: str) -> str:
    return DE.get(name, name)


def aliases(name: str) -> set[str]:
    """Alle Schreibweisen, unter denen ein Objekt gefunden werden soll (klein geschrieben)."""
    return {n.lower() for n in (name, DE.get(name), DE_MANUAL.get(name)) if n}
