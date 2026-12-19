"""Razze e classi di un mondo pachimud: i YAML di `definitions/races` e `definitions/classes`.

I modelli sono copie minime di `LoaderRace`/`LoaderClass` del gioco (`character/{race,classes}/schema/`): stessi campi
e default, cosi' un file valido per il gioco lo e' anche qui. `read_races`/`read_classes` riproducono il caricamento di
`RaceManager`/`ClassManager` (solo i `*.yaml`, `.yaml.disabled` esclusi) ma in modo tollerante: un file illeggibile
viene saltato con un avviso nel log invece di far fallire tutto. Le classi e le razze con `disabled: true` non sono caricate.
"""

import logging
from pathlib import Path
from collections.abc import Callable
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, model_validator
import yaml

log = logging.getLogger(__name__)


Kind = Literal["animal", "veggie", "demon", "reptile", "undead", "giant", "people", "other"]
"""Le categorie di creature di `character/race/kinds.py` del gioco."""


class Stats(BaseModel):
    """Le sei caratteristiche."""

    strength: int = 0
    dexterity: int = 0
    constitution: int = 0
    intelligence: int = 0
    wisdom: int = 0
    charisma: int = 0


class BodyRange(BaseModel):
    """Altezza (cm) e peso (kg) di un personaggio nuovo: un valore a caso fra minimo e massimo."""

    height: tuple[int, int]
    weight: tuple[int, int]


class RaceBody(BaseModel):
    """Altezza e peso per sesso."""

    male: BodyRange
    female: BodyRange


class LoaderRace(BaseModel):
    """Una razza (`races/<id>.yaml`)."""

    race_id: str
    name: str
    description: str
    mob_only: Optional[bool] = False
    disabled: bool = False
    immunity: Optional[list[str]] = []
    resistance: Optional[list[str]] = []
    vulnerability: Optional[list[str]] = []
    form: Optional[list[str]] = []
    actual_form: Optional[list[str]] = []
    parts: Optional[list[str]] = []
    affected_by: Optional[list[str]] = []
    skills: Optional[list[str]] = []
    stats: Optional[Stats] = None
    max_stats: Optional[Stats] = None
    extra_training_cap: Optional[int] = 0
    size: Optional[str] = "MEDIUM"
    who_name: Optional[str] = ""
    points: Optional[int] = 0
    start_room: Optional[int] = None
    class_max_level: dict[str, int] = {}
    body: Optional[RaceBody] = None
    default_language: str = "common"
    class_skills: dict[str, dict[str, int]] = {}
    order: Optional[int] = None
    class_choices: list[list[str]] = []
    stat_modifiers: dict[str, int] = {}
    start_hp_bonus: int = 0
    move_modifier: int = 0
    kinds: list[Kind] = []
    rideable: bool = False
    dragon: bool = False
    always_evil: bool = False
    hunt_multiplier: int = Field(default=1, ge=1)
    aquatic: bool = False
    web_immune: bool = False
    withers_in_sun: bool = False


class ClassTitle(BaseModel):
    """Titolo di un livello: maschile e femminile."""

    male: str
    female: str


class HpGain(BaseModel):
    """Punti ferita guadagnati a ogni livello."""

    dice: tuple[int, int]
    until_level: int
    flat_after: int
    con_bonus_cap: Optional[int] = None


class LevelLoss(BaseModel):
    """Punti ferita persi scendendo di livello."""

    below: int
    low: int
    high: int
    minimum: int


class ClassMana(BaseModel):
    """Mana per classe."""

    base: int = 0
    per_level: int = 0
    level_divisor: int = 1
    only_class_cap: Optional[int] = None


class StartHp(BaseModel):
    """Punti ferita di partenza."""

    dice: tuple[int, int]
    bonus: int = 0
    group: Optional[str] = None


class ClassAttacks(BaseModel):
    """Attacchi in piu' per round: `per_level` per livello nella classe, fino a `max_level`."""

    per_level: float
    max_level: Optional[int] = None
    unarmed: bool = False


class FaithConvert(BaseModel):
    """Cambio di classe dopo uno spostamento d'allineamento: oltre `beyond` o sotto `below` (uno solo)."""

    to: str
    beyond: Optional[int] = None
    below: Optional[int] = None

    @model_validator(mode="after")
    def _one_limit(self) -> "FaithConvert":
        """Uno solo fra `beyond` e `below`."""
        if (self.beyond is None) == (self.below is None):
            raise ValueError("convert vuole uno solo fra 'beyond' e 'below'")
        return self


class ClassFaith(BaseModel):
    """La via dell'allineamento della classe: soglie, avvisi, livello perso e cambio di classe."""

    keep: Literal["neutral", "extreme"]
    steps: list[int] = Field(max_length=3)
    convert: Optional[FaithConvert] = None


class LoaderClass(BaseModel):
    """Una classe (`classes/<id>.yaml`)."""

    class_id: str = ""
    disabled: Optional[bool] = False
    index: Optional[int] = None
    abbreviation: str = ""
    name: str = ""
    description: str = ""
    attrs_priority: list[str] = []
    exp_per_level: list[int] = []
    titles: list[ClassTitle] = []
    thac0: list[int] = []
    hp_gain: Optional[HpGain] = None
    level_loss: Optional[LevelLoss] = None
    start_hp: Optional[StartHp] = None
    mana: Optional[ClassMana] = None
    magic_order: Optional[int] = None
    cast_order: Optional[int] = None
    abilities: list[str] = []
    memorize_refusal: Optional[str] = None
    attacks: Optional[ClassAttacks] = None
    to_hit_bonus: Optional[Literal["always", "bare_hands"]] = None
    hold_immune_level: Optional[int] = None
    affects: list[str] = []
    affects_min_alignment: Optional[int] = None
    faith: Optional[ClassFaith] = None
    outdoors_only: list[str] = []
    hunt_multiplier: int = 1
    tan_bonus: int = 0
    poses: Optional[str] = None
    spell_column: Optional[int] = None
    letters: str = ""
    poverty_below: Optional[int] = None
    rent_max_items: Optional[int] = None
    pure_move_bonus: int = 0
    variant: Optional[str] = None
    start_alignment: Optional[int] = None
    races: dict[str, int] = {}
    race_choices: dict[str, list[list[str]]] = {}
    skills: dict[str, int] = {}
    saving_throws: dict[str, list[int]] = {}


def deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    """`patch` sopra `base` come `deep_merge` del gioco (`config/layers.py`): i dizionari si fondono campo per campo, il resto (liste
    comprese) si sostituisce; `+campo: [...]` aggiunge elementi alla lista `campo`, `-campo: [...]` ne toglie, `-campo: ~` toglie il campo."""
    merged = dict(base)
    for key, value in patch.items():
        if isinstance(key, str) and key[:1] == "-" and key[1:] and value is None:
            merged.pop(key[1:], None)
        elif isinstance(key, str) and key[:1] in ("+", "-") and key[1:]:
            current = list(merged.get(key[1:]) or [])
            extra = value if isinstance(value, list) else [value]
            merged[key[1:]] = (
                [*current, *(v for v in extra if v not in current)] if key[0] == "+" else [v for v in current if v not in extra]
            )
        elif isinstance(value, dict):
            merged[key] = deep_merge(merged[key] if isinstance(merged.get(key), dict) else {}, value)
        else:
            merged[key] = value
    return merged


def resolve_extends(data: dict[str, Any], lookup: Callable[[str], dict[str, Any] | None]) -> dict[str, Any]:
    """Il file con `extends: <id>` fuso sopra l'elemento `lookup(<id>)` (gia' risolto), le chiavi `+campo`/`-campo` applicate; `extends` non resta.

    Raises:
        ValueError: se `extends` indica un elemento che non esiste.
    """
    data = dict(data)
    if base_id := data.pop("extends", None):
        base = lookup(str(base_id))
        if base is None:
            raise ValueError(f"extends '{base_id}', che non e' definito")
        return deep_merge(base, data)
    return deep_merge({}, data)


def _read(layers: tuple[Path, ...], directory: str, model: type[BaseModel], id_field: str) -> dict[str, BaseModel]:
    """`{id: modello}` dei `*.yaml` di `<strato>/<directory>`, strati in ordine: lo stesso id sostituisce, `extends` fonde sopra l'elemento
    indicato (`load_layered` del gioco); i file non validi sono saltati (avviso nel log)."""
    items: dict[str, dict[str, Any]] = {}
    for layer in layers:
        folder = layer / directory
        for path in sorted(folder.glob("*.yaml")) if folder.is_dir() else []:
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
                if not isinstance(data, dict):
                    raise ValueError("atteso un elenco di campi (chiave: valore)")
                data = resolve_extends(data, items.get)
                items[str(data[id_field])] = data
            except Exception as exc:  # noqa: BLE001 - YAML/schema non validi: si salta il file
                log.warning("Definizione ignorata (%s): %s", path.name, str(exc).splitlines()[0][:200])
    found: dict[str, BaseModel] = {}
    for item_id, data in items.items():
        try:
            found[item_id] = model.model_validate(data)
        except Exception as exc:  # noqa: BLE001
            log.warning("Definizione ignorata (%s): %s", item_id, str(exc).splitlines()[0][:200])
    return found


def _layers(definitions: "Path | tuple[Path, ...] | None") -> tuple[Path, ...]:
    """Una cartella o una serie di strati (il successivo sostituisce lo stesso id del precedente)."""
    if definitions is None:
        return ()
    return (definitions,) if isinstance(definitions, Path) else tuple(definitions)


def read_races(definitions: "Path | tuple[Path, ...] | None") -> dict[str, LoaderRace]:
    """Le razze caricabili (non `disabled`), per `race_id` (strati in ordine: il gioco ha prima il suo pacchetto, poi `definitions_path`)."""
    found = _read(_layers(definitions), "races", LoaderRace, "race_id")
    return {key: value for key, value in found.items() if not value.disabled}  # type: ignore[attr-defined]


def read_classes(definitions: "Path | tuple[Path, ...] | None") -> dict[str, LoaderClass]:
    """Le classi caricabili (non `disabled`), per `class_id`, con gli stessi strati delle razze."""
    found = _read(_layers(definitions), "classes", LoaderClass, "class_id")
    return {key: value for key, value in found.items() if not value.disabled}  # type: ignore[attr-defined]
