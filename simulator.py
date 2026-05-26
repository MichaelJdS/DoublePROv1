# simulator.py — Simulador de Apostas com Múltiplas Estratégias de Gestão
import sqlite3
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime


COLOR_NAMES = {0: "BRANCO", 1: "VERMELHO", 2: "PRETO"}
COLOR_MULTIPLIERS = {0: 14.0, 1: 2.0, 2: 2.0}  # multipliers for each color


@dataclass
class BetRecord:
    round_num: int
    round_id: str
    roll: int
    predicted: int
    actual: int
    is_win: bool
    bet_amount: float
    pnl: float
    bank_after: float
    gale_level: int
    strategy: str
    ts: str


@dataclass
class SimResult:
    strategy: str
    color_name: str
    initial_bank: float
    final_bank: float
    bet_pct: float
    max_gale: int
    total_rounds: int
    total_bets: int
    wins: int
    losses: int
    winrate: float
    gross_profit: float
    gross_loss: float
    net_profit: float
    roi: float
    max_drawdown_pct: float
    max_win_streak: int
    max_loss_streak: int
    current_streak: int
    current_streak_type: str  # "win" | "loss"
    bank_history: List[float]
    records: List[Dict]
    by_gale_level: Dict  # stats per gale level

    def summary(self) -> Dict:
        return {
            "strategy": self.strategy,
            "color_name": self.color_name,
            "initial_bank": self.initial_bank,
            "final_bank": round(self.final_bank, 2),
            "net_profit": round(self.net_profit, 2),
            "roi": round(self.roi, 2),
            "winrate": round(self.winrate * 100, 1),
            "total_bets": self.total_bets,
            "wins": self.wins,
            "losses": self.losses,
            "max_drawdown_pct": round(self.max_drawdown_pct * 100, 1),
            "max_win_streak": self.max_win_streak,
            "max_loss_streak": self.max_loss_streak,
            "current_streak": self.current_streak,
            "current_streak_type": self.current_streak_type,
            "bank_history": self.bank_history,
            "by_gale_level": self.by_gale_level,
        }


class BettingSimulator:
    FIBONACCI_SEQ = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144]

    def __init__(self, db_path: str):
        self.db_path = db_path

    def _conn(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all_results(self, color_filter: Optional[int] = None) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, round_id, color, roll, created_at FROM results_raw ORDER BY id ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    # ──────────────────────────────────────────────
    # BET SIZE CALCULATORS
    # ──────────────────────────────────────────────

    def _bet_flat(self, base: float, loss_seq: int, max_gale: int) -> float:
        return base

    def _bet_gale(self, base: float, loss_seq: int, max_gale: int) -> float:
        if loss_seq > max_gale:
            return base  # Reset after max gale
        return base * (2 ** loss_seq)

    def _bet_martingale(self, base: float, loss_seq: int, max_gale: int) -> float:
        return base * (2 ** loss_seq)  # No cap — pure martingale

    def _bet_fibonacci(self, base: float, loss_seq: int, max_gale: int) -> float:
        idx = min(loss_seq, len(self.FIBONACCI_SEQ) - 1)
        return base * self.FIBONACCI_SEQ[idx]

    def _bet_dalembert(self, base: float, loss_seq: int, max_gale: int) -> float:
        return base + base * loss_seq  # Linear increase

    def _get_bet_fn(self, strategy: str):
        fns = {
            "flat": self._bet_flat,
            "gale": self._bet_gale,
            "martingale": self._bet_martingale,
            "fibonacci": self._bet_fibonacci,
            "dalembert": self._bet_dalembert,
        }
        return fns.get(strategy, self._bet_gale)

    # ──────────────────────────────────────────────
    # CORE SIMULATION
    # ──────────────────────────────────────────────

    def simulate(
        self,
        signal_color: int = 2,           # Color to bet on
        strategy: str = "gale",           # Money management strategy
        initial_bank: float = 1000.0,
        bet_pct: float = 2.0,             # % of initial bank per base bet
        max_gale: int = 2,                # Max gale levels (for gale/flat strategies)
        skip_rounds: int = 50,            # Skip first N rounds (warm-up)
        use_signal_filter: bool = True,   # Only bet every N rounds (simulate signal)
        signal_every: int = 1,            # Bet every N rounds (1 = every round)
    ) -> SimResult:
        all_results = self.get_all_results()
        results = all_results[skip_rounds:]

        bank = initial_bank
        base_bet = initial_bank * (bet_pct / 100)
        bet_fn = self._get_bet_fn(strategy)
        multiplier = COLOR_MULTIPLIERS[signal_color]

        total_bets = wins = losses = 0
        gross_profit = gross_loss = 0.0
        peak_bank = initial_bank
        max_drawdown = 0.0
        win_streak = loss_streak = 0
        max_win_streak = max_loss_streak = 0
        consecutive_losses = 0
        consecutive_wins = 0

        bank_history = [initial_bank]
        records = []
        gale_level_stats = {i: {"bets": 0, "wins": 0} for i in range(max_gale + 2)}

        current_gale_sequence = []  # Track current gale sequence

        i = 0
        while i < len(results):
            if bank <= 0:
                break

            result = results[i]
            actual_color = result["color"]

            # Determine gale level
            gale_level = min(consecutive_losses, max_gale + 1)
            current_bet = bet_fn(base_bet, consecutive_losses, max_gale)
            current_bet = min(current_bet, bank)  # Cap at remaining bank

            # Resolve bet
            is_win = (actual_color == signal_color)

            if is_win:
                pnl = current_bet * (multiplier - 1)
                bank += pnl
                gross_profit += pnl
                wins += 1
                win_streak += 1
                loss_streak = 0
                consecutive_losses = 0
                consecutive_wins += 1
                action = "WIN"
            else:
                pnl = -current_bet
                bank += pnl
                gross_loss += abs(pnl)
                losses += 1
                loss_streak += 1
                win_streak = 0
                consecutive_losses += 1
                consecutive_wins = 0
                action = "LOSS"

            total_bets += 1
            max_win_streak = max(max_win_streak, win_streak)
            max_loss_streak = max(max_loss_streak, loss_streak)

            # Drawdown
            if bank > peak_bank:
                peak_bank = bank
            dd = (peak_bank - bank) / peak_bank if peak_bank > 0 else 0
            max_drawdown = max(max_drawdown, dd)

            bank_history.append(round(bank, 2))

            # Gale level stats
            gl = min(gale_level, max_gale + 1)
            gale_level_stats[gl]["bets"] += 1
            if is_win:
                gale_level_stats[gl]["wins"] += 1

            records.append({
                "round": i + skip_rounds + 1,
                "round_id": result["round_id"],
                "roll": result["roll"],
                "predicted": COLOR_NAMES[signal_color],
                "actual": COLOR_NAMES[actual_color],
                "action": action,
                "gale_level": gale_level,
                "bet": round(current_bet, 2),
                "pnl": round(pnl, 2),
                "bank": round(bank, 2),
                "ts": result.get("created_at", ""),
            })

            i += signal_every

        winrate = wins / total_bets if total_bets > 0 else 0
        net_profit = bank - initial_bank
        roi = (net_profit / initial_bank) * 100

        # Current streak
        if records:
            last_action = records[-1]["action"]
            current_streak_type = "win" if last_action == "WIN" else "loss"
            current_streak = win_streak if current_streak_type == "win" else loss_streak
        else:
            current_streak_type = "win"
            current_streak = 0

        # Gale level summary
        by_gale = {}
        for lvl, stats in gale_level_stats.items():
            if stats["bets"] > 0:
                by_gale[f"Gale {lvl}"] = {
                    "bets": stats["bets"],
                    "wins": stats["wins"],
                    "winrate": round(stats["wins"] / stats["bets"] * 100, 1),
                }

        return SimResult(
            strategy=strategy,
            color_name=COLOR_NAMES[signal_color],
            initial_bank=initial_bank,
            final_bank=bank,
            bet_pct=bet_pct,
            max_gale=max_gale,
            total_rounds=len(results),
            total_bets=total_bets,
            wins=wins,
            losses=losses,
            winrate=winrate,
            gross_profit=gross_profit,
            gross_loss=gross_loss,
            net_profit=net_profit,
            roi=roi,
            max_drawdown_pct=max_drawdown,
            max_win_streak=max_win_streak,
            max_loss_streak=max_loss_streak,
            current_streak=current_streak,
            current_streak_type=current_streak_type,
            bank_history=bank_history,
            records=records[-200:],  # Last 200 for table
            by_gale_level=by_gale,
        )

    def compare_strategies(
        self,
        signal_color: int = 2,
        initial_bank: float = 1000.0,
        bet_pct: float = 2.0,
        max_gale: int = 2,
    ) -> Dict[str, Dict]:
        """Run all strategies and return comparison dict."""
        strategies = ["flat", "gale", "martingale", "fibonacci", "dalembert"]
        results = {}
        for strat in strategies:
            sim = self.simulate(
                signal_color=signal_color,
                strategy=strat,
                initial_bank=initial_bank,
                bet_pct=bet_pct,
                max_gale=max_gale,
            )
            results[strat] = sim.summary()
        return results
