"""Revisão noturna.

Lê o log da sessão, mede a calibração do Jev (Brier score) e os custos reais,
e escreve um relatório e um schema CANDIDATO. O candidato não entra em produção
sozinho: o operador promove com `python -m agent.review promote vN`.

A revisão só reescreve o texto das perguntas do schema. Ela não tem como mudar
limites de risco, thresholds da policy ou custos: esses vivem em código.

Uso:
  python -m agent.review runs/20261128
  python -m agent.review promote v2
"""

from __future__ import annotations

import argparse
import json
import statistics
from dataclasses import dataclass
from pathlib import Path

from .schema import SCHEMA_DIR, load_schema

HORIZON_BARS = 4
BUCKETS = [(0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]


@dataclass(frozen=True)
class Outcome:
    p: float
    y: int


def load_records(run_dir: Path) -> list[dict]:
    path = run_dir / "decisions.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def direction_outcomes(records: list[dict], cost_bps: float) -> list[Outcome]:
    """y = 1 se o mid andou na direção prevista por mais que o custo de ida e
    volta em HORIZON_BARS candles. Usa só dados que já aconteceram (é revisão)."""
    out: list[Outcome] = []
    for i, rec in enumerate(records):
        d = rec.get("decision", {}).get("direction")
        if not d or d["value"] == "neutral" or i + HORIZON_BARS >= len(records):
            continue
        move = records[i + HORIZON_BARS]["mid"] / rec["mid"] - 1.0
        signed = move if d["value"] == "long" else -move
        out.append(Outcome(d["confidence"], int(signed > cost_bps / 1e4)))
    return out


def brier(outcomes: list[Outcome]) -> float | None:
    if not outcomes:
        return None
    return sum((o.p - o.y) ** 2 for o in outcomes) / len(outcomes)


def calibration(outcomes: list[Outcome]) -> list[dict]:
    rows = []
    for lo, hi in BUCKETS:
        sel = [o for o in outcomes if lo <= o.p < hi]
        if sel:
            rows.append({"bucket": f"{lo:.1f}-{min(hi, 1.0):.1f}", "n": len(sel),
                         "mean_p": round(statistics.fmean(o.p for o in sel), 3),
                         "hit_rate": round(statistics.fmean(o.y for o in sel), 3)})
    return rows


def summarize(records: list[dict], cost_bps: float) -> dict:
    outcomes = direction_outcomes(records, cost_bps)
    fills = [r["fill"] for r in records if "fill" in r] + \
        [r["exit"]["fill"] for r in records if "fill" in r.get("exit", {})]
    latencies = [r["latency_ms"] for r in records if "latency_ms" in r]
    intents: dict[str, int] = {}
    for r in records:
        kind = r.get("intent", {}).get("kind", "none")
        intents[kind] = intents.get(kind, 0) + 1
    gated_out: dict[str, int] = {}
    for r in records:
        if r.get("intent", {}).get("kind") == "hold":
            key = r["intent"]["reason"].split(" ")[0]
            gated_out[key] = gated_out.get(key, 0) + 1
    return {
        "candles": len(records),
        "brier_direction": brier(outcomes),
        "brier_baseline_0.5": 0.25,
        "n_scored": len(outcomes),
        "calibration": calibration(outcomes),
        "intents": intents,
        "hold_reasons": gated_out,
        "model_errors": sum(1 for r in records if "model_error" in r),
        "fills": len(fills),
        "fees": round(sum(f["fee"] for f in fills), 4),
        "slippage_cost": round(sum(f["slippage_cost"] for f in fills), 4),
        "latency_p50_ms": statistics.median(latencies) if latencies else None,
        "latency_max_ms": max(latencies) if latencies else None,
        "equity_start": records[0]["equity"] if records else None,
        "equity_end": records[-1]["equity"] if records else None,
    }


def propose_schema(summary: dict, active: dict) -> dict | None:
    """Propõe um schema novo só quando a evidência pede, e só mexe em texto."""
    notes = []
    questions = json.loads(json.dumps(active["questions"]))
    b = summary["brier_direction"]
    if summary["n_scored"] < 200:
        return None  # amostra pequena demais para reescrever qualquer coisa
    over = [row for row in summary["calibration"]
            if row["n"] >= 30 and row["mean_p"] - row["hit_rate"] > 0.10]
    if over:
        questions["direction"]["prompt"] += (
            " Calibração: nas últimas sessões, confianças acima de "
            f"{over[0]['bucket'].split('-')[0]} acertaram menos do que diziam. "
            "Só dê confiança alta com evidência forte no snapshot.")
        notes.append(f"excesso de confiança em {[r['bucket'] for r in over]}")
    if b is not None and b >= 0.25:
        questions["direction"]["prompt"] += (
            " Prefira neutral quando o sinal for fraco: errar uma direção custa mais "
            "que ficar de fora.")
        notes.append(f"Brier {b:.3f} não bate o chute de 0.5 (0.25)")
    if not notes:
        return None
    n = int(active["version"].lstrip("v")) + 1
    return {"version": f"v{n}", "parent": active["version"],
            "notes": "; ".join(notes), "questions": questions}


def write_report(run_dir: Path, summary: dict, candidate: dict | None) -> Path:
    lines = [f"# Revisão: {run_dir.name}", "", "```json",
             json.dumps(summary, indent=2, ensure_ascii=False), "```", ""]
    if candidate:
        lines += [f"Schema candidato: `{candidate['version']}` ({candidate['notes']}).",
                  f"Para promover depois de revisar: "
                  f"`python -m agent.review promote {candidate['version']}`"]
    else:
        lines.append("Nenhuma mudança de schema proposta.")
    path = run_dir / "review.md"
    path.write_text("\n".join(lines) + "\n")
    return path


def promote(version: str) -> None:
    if not (SCHEMA_DIR / f"jev_schema_{version}.json").exists():
        raise SystemExit(f"schema {version} não existe")
    (SCHEMA_DIR / "active.json").write_text(json.dumps({"version": version}) + "\n")
    print(f"schema ativo: {version}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Revisão noturna")
    ap.add_argument("target", help="pasta da sessão, ou 'promote'")
    ap.add_argument("version", nargs="?")
    ap.add_argument("--cost-bps", type=float, default=14.0,
                    help="custo de ida e volta (2 x taxa + 2 x slippage)")
    args = ap.parse_args()
    if args.target == "promote":
        promote(args.version)
        return
    run_dir = Path(args.target)
    summary = summarize(load_records(run_dir), args.cost_bps)
    candidate = propose_schema(summary, load_schema())
    if candidate:
        (SCHEMA_DIR / f"jev_schema_{candidate['version']}.json").write_text(
            json.dumps(candidate, indent=2, ensure_ascii=False) + "\n")
    print(write_report(run_dir, summary, candidate))


if __name__ == "__main__":
    main()
