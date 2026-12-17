# Copia di pachimud/clan/models.py (MUD pachimud): clan, membri e diario.
# COPIA: mantenere allineata con il MUD (vedi docs/contributing.md, sezione "Mantenere i modelli allineati col MUD").
# L'editor non legge queste tabelle (`schema.UNUSED_TABLES`): i modelli tengono allineato lo schema dei test.

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from pachimudeditor_adapter_pachimud.game_models.base import Base


class Clan(Base):
    """Un clan; `tag` e' la sigla (minuscola)."""

    __tablename__ = "clan"

    id: Mapped[int] = mapped_column(primary_key=True)
    tag: Mapped[str] = mapped_column(unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    glory: Mapped[int] = mapped_column(default=0, nullable=False)
    glory_record: Mapped[int] = mapped_column(default=0, nullable=False)
    xp_bank: Mapped[int] = mapped_column(default=0, nullable=False)
    shout: Mapped[str] = mapped_column(default="", nullable=False)
    titles: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=lambda: datetime.now(UTC))


class ClanMember(Base):
    """L'appartenenza di un personaggio a un clan."""

    __tablename__ = "clan_member"

    id: Mapped[int] = mapped_column(primary_key=True)
    clan_id: Mapped[int] = mapped_column(ForeignKey("clan.id", ondelete="CASCADE"), index=True, nullable=False)
    name_key: Mapped[str] = mapped_column(unique=True, nullable=False)
    name: Mapped[str] = mapped_column(nullable=False)
    account_id: Mapped[int | None] = mapped_column(default=None, nullable=True)
    social_level: Mapped[int] = mapped_column(default=10, nullable=False)
    military_level: Mapped[int] = mapped_column(default=10, nullable=False)
    is_captain: Mapped[bool] = mapped_column(default=False, nullable=False)
    mercenary: Mapped[bool] = mapped_column(default=False, nullable=False)
    vote: Mapped[str | None] = mapped_column(default=None, nullable=True)
    diary_read: Mapped[int] = mapped_column(default=0, nullable=False)
    joined_at: Mapped[datetime] = mapped_column(nullable=False, default=lambda: datetime.now(UTC))


class ClanDiary(Base):
    """Una nota del diario di clan."""

    __tablename__ = "clan_diary"

    id: Mapped[int] = mapped_column(primary_key=True)
    clan_id: Mapped[int] = mapped_column(ForeignKey("clan.id", ondelete="CASCADE"), index=True, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=lambda: datetime.now(UTC))
