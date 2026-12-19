"""Orquesta una corrida: guardar snapshot → generar hallazgos → persistir estado."""
import json

from . import db, findings
from .pillars import PILLARS


def process(con, snap):
    """Guarda el snapshot, calcula hallazgos y puntajes, y devuelve el run_id."""
    rid = db.ingest(con, snap)
    runs = db.runs_for(con, snap["domain"])
    prev = None
    if len(runs) > 1:
        before = [r for r in runs if r["run_date"] < snap["run_date"]]
        if before:
            prev = db.load_run(con, before[-1]["id"])
    items = findings.generate(snap, prev)
    con.execute("DELETE FROM findings WHERE run_id=?", (rid,))
    for i in items:
        con.execute(
            "INSERT INTO findings(run_id,key,pillar,topic,severity,title,evidence,why,fix,platform_fix,owner,effort,impact,lesson) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (rid, i["key"], i["pillar"], i["topic"], i["severity"], i["title"], i["evidence"], i["why"], i["fix"],
             json.dumps(i["platform_fix"], ensure_ascii=False), i["owner"], i["effort"], i["impact"], i["lesson"]))
    sc = findings.score(items)
    con.execute("DELETE FROM pillar_scores WHERE run_id=?", (rid,))
    for p, s in sc.items():
        con.execute("INSERT INTO pillar_scores(run_id,pillar,score) VALUES (?,?,?)", (rid, p, s))
    # estado persistente: lo nuevo nace 'abierto'; lo 'hecho' que reaparece pasa a 'reabierto'
    did = con.execute("SELECT domain_id FROM runs WHERE id=?", (rid,)).fetchone()["domain_id"]
    for i in items:
        if i["severity"] == "bien":
            continue
        row = con.execute("SELECT status FROM finding_state WHERE domain_id=? AND key=?", (did, i["key"])).fetchone()
        if row is None:
            con.execute("INSERT INTO finding_state(domain_id,key,status) VALUES (?,?,'abierto')", (did, i["key"]))
        elif row["status"] == "hecho":
            con.execute("UPDATE finding_state SET status='reabierto', updated_at=CURRENT_TIMESTAMP WHERE domain_id=? AND key=?", (did, i["key"]))
    con.commit()
    return rid


def load_findings(con, run_id):
    did = con.execute("SELECT domain_id FROM runs WHERE id=?", (run_id,)).fetchone()["domain_id"]
    state = {r["key"]: r["status"] for r in con.execute("SELECT key,status FROM finding_state WHERE domain_id=?", (did,))}
    out = []
    for r in con.execute("SELECT * FROM findings WHERE run_id=?", (run_id,)):
        d = dict(r)
        d["platform_fix"] = json.loads(d["platform_fix"] or "{}")
        d["status"] = state.get(d["key"], "—" if d["severity"] == "bien" else "abierto")
        del d["run_id"]
        out.append(d)
    return out


def load_scores(con, run_id):
    return {r["pillar"]: r["score"] for r in con.execute("SELECT pillar,score FROM pillar_scores WHERE run_id=?", (run_id,))}


def history_of_runs(con, domain):
    """Evolución de métricas clave a través de todas las corridas guardadas."""
    out = []
    for r in db.runs_for(con, domain):
        sc = load_scores(con, r["id"])
        ov = con.execute("SELECT keywords, etv FROM overview WHERE run_id=?", (r["id"],)).fetchone()
        bl = con.execute("SELECT backlinks, referring_domains, spam_score FROM bl_summary WHERE run_id=?", (r["id"],)).fetchone()
        lh = con.execute("SELECT performance, seo FROM lighthouse WHERE run_id=?", (r["id"],)).fetchone()
        sev = {s: n for s, n in con.execute("SELECT severity, COUNT(*) FROM findings WHERE run_id=? GROUP BY severity", (r["id"],))}
        out.append({
            "run_date": r["run_date"], "source": r["source"], "score": findings.overall(sc) if sc else None, "pillars": sc,
            "keywords": ov["keywords"] if ov else None, "etv": ov["etv"] if ov else None,
            "backlinks": bl["backlinks"] if bl else None, "referring_domains": bl["referring_domains"] if bl else None,
            "performance": lh["performance"] if lh else None, "urgent": sev.get("urgente", 0), "important": sev.get("importante", 0),
            "improve": sev.get("mejora", 0), "good": sev.get("bien", 0)})
    return out
