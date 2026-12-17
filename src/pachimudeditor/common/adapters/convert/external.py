"""Mob e oggetti di altre zone richiamati dai reset (o come chiavi delle uscite): si portano nella zona che li usa.

Qui si raccolgono i DTO sorgente (`ZonePlan.external`); conversione e vnum di arrivo li decide `build`.
"""

from pachimudeditor.common.adapters.base import WorldAdapter
from pachimudeditor.common.adapters.convert.planner import ZonePlan
from pachimudeditor.common.adapters.convert.reader import PAGE_SIZE, TargetIndex, collect
from pachimudeditor.common.adapters.convert.remap import reset_refs
from pachimudeditor.common.adapters.models import MobPageParams, ObjectPageParams


async def read_external(source: WorldAdapter, plans: list[ZonePlan], index: TargetIndex, *, with_keys: bool = True) -> None:
    """Riempie `external` dei piani da scrivere.

    Esterno = richiamato da un reset o chiave di un'uscita (`with_keys`), non contenuto in nessuna delle zone chieste e assente dall'arrivo (o presente solo
    in una zona che viene sostituita). Va alla prima zona che lo richiama.
    """
    replaced = {p.existing.id for p in plans if p.action == "replace" and p.existing is not None}
    seen = {("mob", m.vnum) for p in plans for m in p.src.mobs} | {("object", o.vnum) for p in plans for o in p.src.objects}
    seen |= {("mob", v) for v, zone in index.mobs.items() if zone not in replaced}
    seen |= {("object", v) for v, zone in index.objects.items() if zone not in replaced}
    wanted: list[tuple[ZonePlan, str, int]] = []
    for zp in (p for p in plans if p.written):
        refs = [(kind, getattr(command, arg)) for command in zp.src.resets for arg, kind in reset_refs(command)]
        if with_keys:
            refs += [("object", ex.key_vnum) for room in zp.src.rooms for ex in room.exits]
        for kind, vnum in refs:
            if kind in ("mob", "object") and vnum is not None and (kind, vnum) not in seen:
                seen.add((kind, vnum))
                wanted.append((zp, kind, vnum))
    found: dict[str, dict] = {}  # type: ignore[type-arg]
    for zp, kind, vnum in wanted:
        if kind not in found:  # l'intero elenco del mondo si legge solo se serve
            fetch, params = (source.list_mobs, MobPageParams) if kind == "mob" else (source.list_objects, ObjectPageParams)
            found[kind] = {e.vnum: e for e in await collect(lambda p: fetch(params(page=p, pageSize=PAGE_SIZE)))}
        if (entity := found[kind].get(vnum)) is not None:
            zp.external.setdefault(kind, []).append(entity)
