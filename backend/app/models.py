import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Player(Base):
    __tablename__ = "players"
    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=False
    )  # use provided numeric ID
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    status: Mapped[str] = mapped_column(String(32), default="active")

    bets: Mapped[list["Bet"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )


class Bet(Base):
    __tablename__ = "bets"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(
        String(16), default="PLACED"
    )  # PLACED, SETTLED, CANCELLED
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    player: Mapped[Player] = relationship(back_populates="bets")
    spin: Mapped["Spin"] = relationship(back_populates="bet", uselist=False)


class Spin(Base):
    __tablename__ = "spins"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    bet_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("bets.id", ondelete="CASCADE"), unique=True, index=True
    )
    player_id: Mapped[int] = mapped_column(index=True)
    reels: Mapped[list[int]] = mapped_column(JSON)
    outcome_code: Mapped[str] = mapped_column(String(32))
    payout_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    bet: Mapped[Bet] = relationship(back_populates="spin")


class WalletLedger(Base):
    __tablename__ = "wallet_ledger"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # +credit / -debit
    entry_type: Mapped[str] = mapped_column(
        String(24)
    )  # BET_DEBIT, PAYOUT_CREDIT, DEPOSIT, ADJUSTMENT
    ref_id: Mapped[str] = mapped_column(
        String(64), nullable=True
    )  # e.g., bet_id / spin_id
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class Payout(Base):
    __tablename__ = "payouts"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    spin_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("spins.id", ondelete="CASCADE"), unique=True, index=True
    )
    player_id: Mapped[int] = mapped_column(index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
