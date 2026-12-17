"""Esperienza dei mob: formula del gioco, valori fissi e riscrittura."""

from pachimudeditor_adapter_dikumod import mapping


def test_experience_formula_and_write_back() -> None:
    """`A/N/B/L`: exp_flags >= 0 passa per la formula, negativo e' fisso; si riscrive solo se cambia."""
    mob = mapping.new_mob(1, {"level": 5, "hp_die_size": 8, "hp_dice_count": 5, "hp_bonus": 10})
    assert mob.kind != "S"
    mob.exp = 2
    assert mapping.mob_experience(mob) == 180 + 6 * 32 + 40 * 2  # hp medi 22 + 10
    mapping.apply_mob_fields(mob, {"level": 6, "hp_dice_count": 6, "experience": 452})
    assert mob.exp == 2, "invariata a video: restano gli exp_flags"
    mapping.apply_mob_fields(mob, {"experience": 900})
    assert mob.exp == -900 and mapping.mob_experience(mob) == 900
    mob.kind = "S"
    assert mapping.mob_experience(mob) == 0
