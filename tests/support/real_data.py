"""Dati reali locali (fuori repo) e marcatori per i test che li richiedono davvero.

I test normali girano su mondi sintetici (`tests/support/synthetic_worlds.py`) quando i dati reali mancano; quelli che
asseriscono su contenuti precisi dei dati reali sono marcati `real_rom` / `real_dikumod` e si saltano se mancano.

Variabili d'ambiente:

- `BASEDMUD_AREA_DIR` (alias `ROM_AREA_DIR`): cartella `area/` di basedmud (default: `../basedmud/area` accanto al repo);
- `DIKUMOD_LIB`: cartella `lib/` dei dati reali di Diku Modificato (DikuMod1); default `../dikumod/lib` accanto al repo, se esiste;
- `DIKUMOD_PREFIX`: prefisso dei file dati (`<prefisso>.wld`, ...); default il `.wld` piu' grande con accanto il suo `.mob`, altrimenti `dikumoddata`;
- `DIKUMOD_SRC`: radice del progetto (Makefile, `src/`, `lib/`), usata solo da `tests/live`; default `../dikumod`.
"""

import os
from pathlib import Path

ROM_AREA = Path(
    os.environ.get("BASEDMUD_AREA_DIR") or os.environ.get("ROM_AREA_DIR") or Path(__file__).resolve().parents[3] / "basedmud" / "area"
)
"""Cartella `area/` reale di basedmud (sola lettura)."""
HAVE_ROM = ROM_AREA.is_dir()
DIKUMOD_ROOT = Path(__file__).resolve().parents[3] / "dikumod"
"""Sorgenti e dati di Diku Modificato (solo DikuMod1): `../dikumod` accanto al repo."""
DIKUMOD_SRC = Path(os.environ.get("DIKUMOD_SRC") or DIKUMOD_ROOT)
"""Radice del progetto Diku Modificato (`DIKUMOD_SRC`)."""
DIKUMOD_LIB = Path(os.environ.get("DIKUMOD_LIB") or DIKUMOD_ROOT / "lib")
"""Cartella `lib/` reale (sola lettura): `DIKUMOD_LIB`, altrimenti `../dikumod/lib`."""


def _detect_prefix(lib: Path) -> str:
    """Il prefisso dei file dati: quello del `.wld` piu' grande che ha accanto il suo `.mob`."""
    worlds = [p for p in lib.glob("*.wld") if p.with_suffix(".mob").is_file()]
    return max(worlds, key=lambda p: p.stat().st_size).stem if worlds else "dikumoddata"


DIKUMOD_PREFIX = os.environ.get("DIKUMOD_PREFIX") or _detect_prefix(DIKUMOD_LIB)
"""Prefisso dei file dati reali (`DIKUMOD_PREFIX`)."""
HAVE_DIKUMOD = (DIKUMOD_LIB / f"{DIKUMOD_PREFIX}.wld").is_file()

MARKERS = {
    "real_rom": (HAVE_ROM, f"aree reali di basedmud non trovate in {ROM_AREA} (BASEDMUD_AREA_DIR)"),
    "real_dikumod": (HAVE_DIKUMOD, f"dati reali Diku Modificato non trovati in {DIKUMOD_LIB} (DIKUMOD_LIB, DIKUMOD_PREFIX)"),
}
"""Marcatore -> (dati presenti, motivo dello skip)."""
