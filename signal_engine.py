# signal_engine.py — Motor de Sinais Double Blaze AI
import sqlite3
import json
import math
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field


COLOR_NAMES = {0: "BRANCO", 1: "VERMELHO", 2: "PRETO"}
COLOR_EMOJI = {0: "⚪", 1: "🔴", 2: "⚫"}
ENTRY_TYPES = {
    "AGUARDAR": {"label": "AGUARDAR", "color": "#64748b", "min_conf": 0.0},
    "FRACO":    {"label": "FRACO",    "color": "#f59e0b", "min_conf": 0.62},
    "MÉDIO":    {"label": "MÉDIO",    "color": "#3b82f6", "min_conf": 0.70},
    "FORTE":    {"label": "FORTE",    "color": "#10b981", "min_conf": 0.78},
    "PREMIUM":  {"label": "PREMIUM",  "color": "#8b5cf6", "min_conf": 0.86},
}


@dataclass
class SignalResult:
    color: int
    color_name: str
    confidence: float
    entry_type: str
    entry_color: str
    strategies_firing: List[Dict]
    gale_suggested: int
    white_hazard: float
    dist_last_white: int
    regime: str
    markov_probs: Dict[str, float]
    vote_breakdown: Dict
    top_color_by_votes: Dict
    timestamp: str
    should_alert: bool

    def to_dict(self) -> Dict:
        return {
            "color": self.color,
            "color_name": self.color_name,
            "confidence": round(self.confidence * 100, 1),
            "entry_type": self.entry_type,
            "entry_color": self.entry_color,
            "strategies_firing": self.strategies_firing,
            "gale_suggested": self.gale_suggested,
            "white_hazard": round(self.white_hazard * 100, 1),
            "dist_last_white": self.dist_last_white,
            "regime": self.regime,
            "markov_probs": {k: round(v * 100, 1) for k, v in self.markov_probs.items()},
            "vote_breakdown": {k: round(v * 100, 1) for k, v in self.vote_breakdown.items()},
            "top_color_by_votes": self.top_color_by_votes,
            "timestamp": self.timestamp,
            "should_alert": self.should_alert,
        }


class SignalEngine:
    CONFIDENCE_THRESHOLD = 0.62
    WHITE_MEAN_GAP = 14.0  # empirical mean gap between whites

    def __init__(self, db_path: str):
        self.db_path = db_path

    def _conn(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    # ──────────────────────────────────────────────
    # DATA FETCHING
    # ──────────────────────────────────────────────

    def get_recent_results(self, n: int = 150) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, round_id, color, roll, created_at FROM results_raw ORDER BY id DESC LIMIT ?", (n,)
            ).fetchall()
        return [dict(r) for r in rows]  # index 0 = most recent

    def get_active_strategies(self) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute("""
                SELECT strategy_id, family, name, params_json, target_color,
                       train_acc, wf_acc, recent_acc, weight, activation_rank, quality_score
                FROM strategy_catalog
                WHERE status = 'active'
                ORDER BY activation_rank ASC
            """).fetchall()
        return [dict(r) for r in rows]

    def get_total_count(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM results_raw").fetchone()[0]

    # ──────────────────────────────────────────────
    # STRATEGY FIRING CHECKS
    # ──────────────────────────────────────────────

    def _check_strategy(self, strategy: Dict, results: List[Dict]) -> bool:
        """Returns True if the strategy fires given current results (DESC order)."""
        if not results:
            return False

        family = strategy["family"]
        try:
            params = json.loads(strategy["params_json"]) if isinstance(strategy["params_json"], str) else strategy["params_json"]
        except Exception:
            return False

        if family in ("exact_ngram", "ngram"):
            lag = params.get("lag", 2)
            seq = params.get("seq", [])
            if len(results) < lag:
                return False
            # results[:lag] = [most_recent, ..., lag-th most recent]
            # reversed = chronological order = oldest → newest
            recent_chron = [results[lag - 1 - i]["color"] for i in range(lag)]
            return recent_chron == seq

        elif family in ("white_gap", "wgap"):
            gap_bucket = params.get("gap_bucket", "0_4")
            last_color = params.get("last_color", None)

            # Calculate dist since last white
            dist = 0
            for r in results:
                if r["color"] == 0:
                    break
                dist += 1

            # Parse bucket formats: "X_Y", "X_plus", "X+"
            if gap_bucket.endswith("_plus"):
                low = int(gap_bucket.replace("_plus", ""))
                in_bucket = dist >= low
            elif gap_bucket.endswith("+"):
                low = int(gap_bucket.replace("+", ""))
                in_bucket = dist >= low
            elif "_" in gap_bucket:
                parts = gap_bucket.split("_")
                try:
                    low, high = int(parts[0]), int(parts[1])
                    in_bucket = low <= dist <= high
                except ValueError:
                    in_bucket = True
            else:
                in_bucket = True

            if not in_bucket:
                return False

            if last_color is not None:
                return results[0]["color"] == last_color
            return True

        elif family in ("run_edge", "run"):
            run_color = params.get("run_color", 2)
            run_size = params.get("run_size", 3)
            if len(results) < run_size:
                return False
            return all(results[i]["color"] == run_color for i in range(run_size))

        elif family == "markov":
            prev_color = params.get("prev_color", None)
            if prev_color is not None and results:
                return results[0]["color"] == prev_color
            return False

        elif family in ("alternation", "alt", "alternation_edge"):
            window = params.get("window", 10)
            min_flip = params.get("min_flip_ratio", params.get("min_alt_rate", 0.6))
            last_color = params.get("last_color", None)
            if len(results) < window:
                return False
            colors = [results[i]["color"] for i in range(window - 1, -1, -1)]
            alternations = sum(1 for i in range(1, len(colors)) if colors[i] != colors[i - 1])
            ratio_ok = (alternations / (window - 1)) >= min_flip
            if last_color is not None:
                return ratio_ok and results[0]["color"] == last_color
            return ratio_ok

        return False  # Unknown family — skip

    # ──────────────────────────────────────────────
    # ANALYSIS LAYERS
    # ──────────────────────────────────────────────

    def _calc_markov(self, results: List[Dict], order: int = 2) -> Dict[str, float]:
        """Calculate Markov transition probabilities (2nd order)."""
        if len(results) < order + 1:
            return {"red": 0.45, "black": 0.45, "white": 0.10}

        colors = [r["color"] for r in reversed(results)]  # chronological

        # Build transition from last `order` colors
        transitions = {}
        for i in range(len(colors) - order):
            key = tuple(colors[i:i + order])
            nxt = colors[i + order]
            transitions.setdefault(key, {j: 0 for j in range(3)})
            transitions[key][nxt] += 1

        last_key = tuple(colors[-(order):])
        if last_key not in transitions:
            # Fallback to 1st order
            last_color = colors[-1]
            trans1 = {j: 0 for j in range(3)}
            for i in range(len(colors) - 1):
                trans1[colors[i + 1]] += 1 if colors[i] == last_color else 0
            total = sum(trans1.values()) or 1
            return {
                "red": trans1[1] / total,
                "black": trans1[2] / total,
                "white": trans1[0] / total,
            }

        counts = transitions[last_key]
        total = sum(counts.values()) or 1
        return {
            "red": counts[1] / total,
            "black": counts[2] / total,
            "white": counts[0] / total,
        }

    def _calc_white_hazard(self, results: List[Dict]) -> Tuple[float, int]:
        """Exponential hazard for white based on gap length."""
        dist = 0
        for r in results:
            if r["color"] == 0:
                break
            dist += 1
        hazard = 1.0 - math.exp(-dist / self.WHITE_MEAN_GAP)
        return hazard, dist

    def _detect_regime(self, results: List[Dict], window: int = 20) -> str:
        """Detect market regime: normal, trending, volatile, mean_reverting."""
        if len(results) < window:
            return "normal"
        recent = [r["color"] for r in results[:window]]
        non_white = [c for c in recent if c != 0]
        if not non_white:
            return "normal"

        # Alternation rate
        alt_rate = sum(1 for i in range(1, len(non_white)) if non_white[i] != non_white[i - 1]) / (len(non_white) - 1 or 1)
        # Streak detection
        max_streak = 1
        cur = 1
        for i in range(1, len(non_white)):
            if non_white[i] == non_white[i - 1]:
                cur += 1
                max_streak = max(max_streak, cur)
            else:
                cur = 1

        if max_streak >= 5:
            return "trending"
        if alt_rate >= 0.7:
            return "mean_reverting"
        if alt_rate <= 0.35:
            return "volatile"
        return "normal"

    def _calc_frequency_bias(self, results: List[Dict], window: int = 30) -> Dict[int, float]:
        """Calculate color frequency in recent window vs expected."""
        recent = results[:window]
        if not recent:
            return {0: 0.0, 1: 0.0, 2: 0.0}
        n = len(recent)
        counts = {0: 0, 1: 0, 2: 0}
        for r in recent:
            counts[r["color"]] += 1
        # Expected: white≈7.14%, red≈46.43%, black≈46.43%
        expected = {0: 0.0714, 1: 0.4643, 2: 0.4643}
        bias = {}
        for c in range(3):
            observed = counts[c] / n
            bias[c] = observed - expected[c]  # positive = over-represented, negative = under
        return bias

    # ──────────────────────────────────────────────
    # MAIN SIGNAL CALCULATION
    # ──────────────────────────────────────────────

    def get_signal(self) -> SignalResult:
        results = self.get_recent_results(150)
        if len(results) < 15:
            return self._no_signal("Dados insuficientes")

        strategies = self.get_active_strategies()
        votes = {0: 0.0, 1: 0.0, 2: 0.0}
        firing = []

        # ── Layer 1: Strategy Catalog Votes ──
        for strat in strategies:
            if self._check_strategy(strat, results):
                tc = strat["target_color"]
                # Use walk-forward accuracy as weight, scaled by quality
                acc = strat["wf_acc"] or strat["train_acc"] or 0.5
                w = strat["weight"] or 1.0
                vote = acc * w
                votes[tc] += vote
                firing.append({
                    "name": strat["name"],
                    "family": strat["family"],
                    "target": tc,
                    "target_name": COLOR_NAMES[tc],
                    "acc": round(acc * 100, 1),
                    "weight": round(w, 3),
                    "vote": round(vote, 4),
                })

        # ── Layer 2: Markov Chain (2nd order) ──
        markov_probs = self._calc_markov(results, order=2)
        markov_boost_scale = 3.0
        votes[1] += markov_probs["red"] * markov_boost_scale
        votes[2] += markov_probs["black"] * markov_boost_scale
        votes[0] += markov_probs["white"] * markov_boost_scale

        # ── Layer 3: White Hazard ──
        white_hazard, dist_last_white = self._calc_white_hazard(results)
        if white_hazard > 0.55:
            votes[0] += white_hazard * 4.0  # Strong push toward white

        # ── Layer 4: Frequency Bias (anti-drift) ──
        bias = self._calc_frequency_bias(results, window=50)
        for c in range(3):
            # Under-represented color gets a positive boost
            if bias[c] < -0.05:
                votes[c] += abs(bias[c]) * 2.0

        # ── Layer 5: Regime Adjustment ──
        regime = self._detect_regime(results)
        if regime == "trending" and results:
            last_c = results[0]["color"]
            if last_c != 0:
                votes[last_c] *= 1.15
        elif regime == "mean_reverting" and results:
            last_c = results[0]["color"]
            if last_c == 1:
                votes[2] *= 1.10
            elif last_c == 2:
                votes[1] *= 1.10

        # ── Normalize ──
        total = sum(votes.values())
        if total == 0:
            probs = {0: 0.1, 1: 0.45, 2: 0.45}
        else:
            probs = {c: v / total for c, v in votes.items()}

        best_color = max(probs, key=probs.get)
        confidence = probs[best_color]

        # ── Classify entry ──
        entry_type = "AGUARDAR"
        for etype, cfg in reversed(list(ENTRY_TYPES.items())):
            if etype == "AGUARDAR":
                continue
            if confidence >= cfg["min_conf"]:
                entry_type = etype
                break

        entry_color = ENTRY_TYPES[entry_type]["color"]
        should_alert = entry_type in ("FORTE", "PREMIUM")

        # Gale suggestion
        if entry_type == "PREMIUM":
            gale = 0
        elif entry_type == "FORTE":
            gale = 1
        elif entry_type == "MÉDIO":
            gale = 2
        else:
            gale = 2

        # Sort firing strategies by vote desc
        firing.sort(key=lambda x: x["vote"], reverse=True)

        vote_breakdown = {
            "white": round(probs[0], 4),
            "red": round(probs[1], 4),
            "black": round(probs[2], 4),
        }
        top_color_by_votes = {
            COLOR_NAMES[c]: round(probs[c] * 100, 1) for c in [0, 1, 2]
        }

        return SignalResult(
            color=best_color,
            color_name=COLOR_NAMES[best_color],
            confidence=confidence,
            entry_type=entry_type,
            entry_color=entry_color,
            strategies_firing=firing[:8],
            gale_suggested=gale,
            white_hazard=white_hazard,
            dist_last_white=dist_last_white,
            regime=regime,
            markov_probs=markov_probs,
            vote_breakdown=vote_breakdown,
            top_color_by_votes=top_color_by_votes,
            timestamp=datetime.now().isoformat(),
            should_alert=should_alert,
        )

    def _no_signal(self, reason: str) -> SignalResult:
        return SignalResult(
            color=2, color_name="PRETO", confidence=0.0,
            entry_type="AGUARDAR", entry_color=ENTRY_TYPES["AGUARDAR"]["color"],
            strategies_firing=[], gale_suggested=2,
            white_hazard=0.0, dist_last_white=0,
            regime="normal",
            markov_probs={"red": 0.45, "black": 0.45, "white": 0.10},
            vote_breakdown={"white": 0.10, "red": 0.45, "black": 0.45},
            top_color_by_votes={"BRANCO": 10.0, "VERMELHO": 45.0, "PRETO": 45.0},
            timestamp=datetime.now().isoformat(),
            should_alert=False,
        )

    # ──────────────────────────────────────────────
    # STATS & METRICS
    # ──────────────────────────────────────────────

    def get_stats(self) -> Dict:
        with self._conn() as conn:
            total = conn.execute("SELECT COUNT(*) FROM results_raw").fetchone()[0]

            # Color distribution (full)
            rows = conn.execute("""
                SELECT color, COUNT(*) as cnt FROM results_raw GROUP BY color
            """).fetchall()
            dist_full = {r["color"]: r["cnt"] for r in rows}

            # Color distribution (last 200)
            rows200 = conn.execute("""
                SELECT color, COUNT(*) as cnt
                FROM (SELECT color FROM results_raw ORDER BY id DESC LIMIT 200)
                GROUP BY color
            """).fetchall()
            dist_200 = {r["color"]: r["cnt"] for r in rows200}

            # Prediction performance
            perf = conn.execute("""
                SELECT COUNT(*) as total, SUM(correct) as wins,
                       AVG(correct) as winrate
                FROM prediction_performance
            """).fetchone()

            # By color
            perf_by_color = conn.execute("""
                SELECT predicted, COUNT(*) as total, SUM(correct) as wins,
                       AVG(correct) as winrate
                FROM prediction_performance
                GROUP BY predicted
            """).fetchall()
            color_perf = {r["predicted"]: dict(r) for r in perf_by_color}

            # Last 100 results
            recent = conn.execute("""
                SELECT color, roll, created_at, round_id
                FROM results_raw ORDER BY id DESC LIMIT 100
            """).fetchall()

            # Win/loss streak from prediction_performance
            streak_rows = conn.execute("""
                SELECT correct FROM prediction_performance ORDER BY id DESC LIMIT 50
            """).fetchall()
            streak_data = [r["correct"] for r in streak_rows]

            cur_win_streak = 0
            cur_loss_streak = 0
            for c in streak_data:
                if c == 1:
                    cur_win_streak += 1
                else:
                    break
            for c in streak_data:
                if c == 0:
                    cur_loss_streak += 1
                else:
                    break

        return {
            "total_rounds": total,
            "dist_full": dist_full,
            "dist_200": dist_200,
            "pred_total": perf["total"],
            "pred_wins": int(perf["wins"] or 0),
            "pred_winrate": round((perf["winrate"] or 0) * 100, 1),
            "color_perf": {
                COLOR_NAMES[k]: {
                    "total": v["total"],
                    "wins": int(v["wins"] or 0),
                    "winrate": round((v["winrate"] or 0) * 100, 1),
                }
                for k, v in color_perf.items()
            },
            "recent_results": [
                {"color": r["color"], "roll": r["roll"], "ts": r["created_at"], "round_id": r["round_id"]}
                for r in recent
            ],
            "current_win_streak": cur_win_streak,
            "current_loss_streak": cur_loss_streak,
        }

    def get_markov_matrix(self, window: int = 500) -> List[List[float]]:
        """Full 3x3 Markov transition matrix for heatmap."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT color FROM results_raw ORDER BY id DESC LIMIT ?", (window,)
            ).fetchall()
        colors = [r["color"] for r in reversed(rows)]

        matrix = [[0] * 3 for _ in range(3)]
        for i in range(len(colors) - 1):
            matrix[colors[i]][colors[i + 1]] += 1

        # Normalize each row
        for i in range(3):
            total = sum(matrix[i])
            if total:
                matrix[i] = [v / total for v in matrix[i]]
        return matrix

    def get_top_strategies(self, n: int = 30) -> List[Dict]:
        with self._conn() as conn:
            rows = conn.execute("""
                SELECT name, family, target_color,
                       train_acc, wf_acc, recent_acc,
                       train_matches, wf_matches, recent_matches,
                       weight, status, activation_rank, quality_score
                FROM strategy_catalog
                WHERE status = 'active'
                ORDER BY wf_acc DESC, weight DESC
                LIMIT ?
            """, (n,)).fetchall()
        return [
            {
                "name": r["name"],
                "family": r["family"],
                "target_name": COLOR_NAMES.get(r["target_color"], "?"),
                "train_acc": round((r["train_acc"] or 0) * 100, 1),
                "wf_acc": round((r["wf_acc"] or 0) * 100, 1),
                "recent_acc": round((r["recent_acc"] or 0) * 100, 1) if r["recent_acc"] else "-",
                "train_matches": r["train_matches"],
                "wf_matches": r["wf_matches"],
                "weight": round(r["weight"] or 0, 3),
                "rank": r["activation_rank"],
            }
            for r in rows
        ]

    def get_freq_history(self, points: int = 50) -> Dict:
        """Frequency of each color in sliding windows for timeline chart."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT color, created_at FROM results_raw ORDER BY id DESC LIMIT ?",
                (points * 5,)
            ).fetchall()
        colors = [r["color"] for r in reversed(rows)]
        if not colors:
            return {}

        window = 20
        red_freq, black_freq, white_freq, labels = [], [], [], []
        for i in range(window, len(colors) + 1, 2):
            window_colors = colors[max(0, i - window): i]
            n = len(window_colors)
            red_freq.append(round(window_colors.count(1) / n * 100, 1))
            black_freq.append(round(window_colors.count(2) / n * 100, 1))
            white_freq.append(round(window_colors.count(0) / n * 100, 1))
            labels.append(f"Rodada {i}")

        return {
            "labels": labels[-points:],
            "red": red_freq[-points:],
            "black": black_freq[-points:],
            "white": white_freq[-points:],
        }
