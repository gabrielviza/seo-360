"""Exporta los datos de la base a un JSON para el dashboard web (Astro + React)."""
import json
from pathlib import Path

from . import db, findings as F, pipeline
from .pillars import MODULE, PILLARS

from .paths import home


def build(con, domain, out_dir=None):
    runs = db.runs_for(con, domain)
    run = runs[-1]
    snap = db.load_run(con, run["id"])
    items = pipeline.load_findings(con, run["id"])
    scores = pipeline.load_scores(con, run["id"])
    snap.pop("run_id", None)
    data = {
        "module": MODULE,
        "generated_for": domain,
        "platform": F.detect_platform(snap),
        "snapshot": snap,
        "pillars": [dict(p, score=scores.get(p["id"], 0)) for p in PILLARS],
        "score": F.overall(scores),
        "findings": F.priority_sorted(items),
        "runs": pipeline.history_of_runs(con, domain),
        "community": "https://www.skool.com/ecosistema-digital-360/about",
        "author": "@gabriel.viza · Consultor digital",
    }
    out = Path(out_dir) if out_dir else home() / "web" / "public" / "data"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "report.json"  # el dashboard abre este por defecto
    json.dump(data, open(path, "w"), ensure_ascii=False)
    json.dump(data, open(out / f"{domain}.json", "w"), ensure_ascii=False)  # ?d=dominio para varios clientes
    index = sorted(p.stem for p in out.glob("*.json") if p.stem not in ("report", "index"))
    json.dump(index, open(out / "index.json", "w"))
    return path
