"""Base de datos SQLite de SEO 360.

Cada corrida (run) guarda una foto completa de los datos. Las corridas se acumulan:
nunca se sobrescribe el historial, así el cliente puede comparar mes a mes.
Compatible con Python 3.9+ (solo librería estándar).
"""
import json
import sqlite3
from pathlib import Path

from .paths import home

# tabla -> columnas (nombre, tipo). Tipo JSON = se guarda como texto JSON.
LIST_TABLES = {
    "history": [("month", "TEXT"), ("keywords", "INTEGER"), ("etv", "REAL")],
    "keywords": [("keyword", "TEXT"), ("volume", "INTEGER"), ("cpc", "REAL"), ("competition", "TEXT"), ("kd", "INTEGER"),
                 ("intent", "TEXT"), ("position", "INTEGER"), ("url", "TEXT"), ("etv", "REAL")],
    "pages": [("url", "TEXT"), ("etv", "REAL"), ("keywords", "INTEGER")],
    "subdomains": [("subdomain", "TEXT"), ("keywords", "INTEGER"), ("etv", "REAL")],
    "competitors": [("domain", "TEXT"), ("kind", "TEXT"), ("shared_keywords", "INTEGER"), ("avg_position", "REAL"),
                    ("my_etv", "REAL"), ("their_etv", "REAL"), ("domain_etv", "REAL")],
    "gap": [("competitor", "TEXT"), ("keyword", "TEXT"), ("volume", "INTEGER"), ("competitor_position", "INTEGER"),
            ("intent", "TEXT"), ("actionable", "INTEGER")],
    "keyword_ideas": [("keyword", "TEXT"), ("volume", "INTEGER"), ("cpc", "REAL"), ("competition", "TEXT"),
                      ("intent", "TEXT"), ("page_type", "TEXT"), ("action", "TEXT")],
    "technologies": [("category", "TEXT"), ("name", "TEXT")],
    "serp": [("rank", "INTEGER"), ("title", "TEXT"), ("type", "TEXT"), ("is_me", "INTEGER")],
    "youtube": [("rank", "INTEGER"), ("title", "TEXT"), ("channel", "TEXT"), ("views", "INTEGER"), ("age", "TEXT")],
}
# Listas anidadas: clave del snapshot -> (tabla, columnas)
NESTED_LISTS = {
    ("backlinks", "anchors"): ("bl_anchors", [("anchor", "TEXT"), ("backlinks", "INTEGER"), ("domains", "INTEGER"), ("spam_score", "INTEGER"), ("kind", "TEXT")]),
    ("backlinks", "timeseries"): ("bl_timeseries", [("month", "TEXT"), ("new", "INTEGER"), ("lost", "INTEGER")]),
    ("backlinks", "ref_domains"): ("bl_ref_domains", [("domain", "TEXT"), ("rank", "INTEGER"), ("backlinks", "INTEGER"), ("spam_score", "INTEGER")]),
    ("local", "pack"): ("local_pack", [("name", "TEXT"), ("rating", "REAL"), ("reviews", "INTEGER"), ("address", "TEXT"), ("is_me", "INTEGER")]),
    ("local", "platforms"): ("local_platforms", [("name", "TEXT"), ("status", "TEXT")]),
    ("ai", "sources"): ("ai_sources", [("domain", "TEXT"), ("mentions", "INTEGER"), ("ai_volume", "INTEGER")]),
}
AI_BLOCKS = ("ai_blocks", [("topic", "TEXT"), ("mentions_me", "INTEGER"), ("cited", "TEXT"), ("recommended", "TEXT")])
# Tablas de una sola fila por corrida (todo en columnas JSON/valores)
SINGLE_TABLES = {
    "overview": [("keywords", "INTEGER"), ("etv", "REAL"), ("paid_cost", "REAL"), ("is_new", "INTEGER"), ("is_up", "INTEGER"),
                 ("is_down", "INTEGER"), ("is_lost", "INTEGER"), ("pos_dist", "JSON")],
    "lighthouse": [("device", "TEXT"), ("url", "TEXT"), ("performance", "REAL"), ("accessibility", "REAL"), ("best_practices", "REAL"),
                   ("seo", "REAL"), ("lcp_ms", "REAL"), ("fcp_ms", "REAL"), ("cls", "REAL"), ("tbt_ms", "REAL"), ("ttfb_ms", "REAL"),
                   ("tti_ms", "REAL"), ("redirects_ms", "REAL"), ("total_bytes", "INTEGER"), ("speed_index_ms", "REAL")],
    "onpage": [("data", "JSON")],
    "site": [("data", "JSON")],
    "bl_summary": [("rank", "INTEGER"), ("backlinks", "INTEGER"), ("referring_domains", "INTEGER"), ("nofollow_domains", "INTEGER"),
                   ("broken_backlinks", "INTEGER"), ("broken_pages", "INTEGER"), ("spam_score", "INTEGER"), ("target_spam_score", "INTEGER"),
                   ("extra", "JSON")],
    "ai_meta": [("google_mentions", "INTEGER"), ("ai_search_volume", "INTEGER"), ("model", "TEXT"), ("prompt", "TEXT"), ("cited_domains", "JSON")],
    "misc": [("data", "JSON")],  # seasonality, serp_features, notas, link_targets, etc.
}


def connect(path=None):
    path = Path(path) if path else home() / "db" / "seo360.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    init(con)
    return con


def _cols(spec):
    return ", ".join(f"{n} {'TEXT' if t == 'JSON' else t}" for n, t in spec)


def init(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS domains (
        id INTEGER PRIMARY KEY, domain TEXT UNIQUE NOT NULL, business_name TEXT, location TEXT, language TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY, domain_id INTEGER NOT NULL REFERENCES domains(id), run_date TEXT NOT NULL,
        source TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(domain_id, run_date));
    CREATE TABLE IF NOT EXISTS raw_snapshots (run_id INTEGER PRIMARY KEY REFERENCES runs(id) ON DELETE CASCADE, payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS findings (
        run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE, key TEXT NOT NULL, pillar TEXT, topic TEXT, severity TEXT,
        title TEXT, evidence TEXT, why TEXT, fix TEXT, platform_fix TEXT, owner TEXT, effort TEXT, impact TEXT, lesson TEXT,
        PRIMARY KEY (run_id, key));
    CREATE TABLE IF NOT EXISTS pillar_scores (run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE, pillar TEXT, score REAL,
        PRIMARY KEY (run_id, pillar));
    CREATE TABLE IF NOT EXISTS finding_state (
        domain_id INTEGER NOT NULL REFERENCES domains(id), key TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'abierto',
        note TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (domain_id, key));
    """)
    for t, spec in LIST_TABLES.items():
        con.execute(f"CREATE TABLE IF NOT EXISTS {t} (run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE, {_cols(spec)})")
        con.execute(f"CREATE INDEX IF NOT EXISTS idx_{t}_run ON {t}(run_id)")
    for _, (t, spec) in NESTED_LISTS.items():
        con.execute(f"CREATE TABLE IF NOT EXISTS {t} (run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE, {_cols(spec)})")
        con.execute(f"CREATE INDEX IF NOT EXISTS idx_{t}_run ON {t}(run_id)")
    con.execute(f"CREATE TABLE IF NOT EXISTS {AI_BLOCKS[0]} (run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE, {_cols(AI_BLOCKS[1])})")
    for t, spec in SINGLE_TABLES.items():
        con.execute(f"CREATE TABLE IF NOT EXISTS {t} (run_id INTEGER PRIMARY KEY REFERENCES runs(id) ON DELETE CASCADE, {_cols(spec)})")
    con.commit()


def _val(v, t):
    if t == "JSON":
        return json.dumps(v, ensure_ascii=False) if v is not None else None
    if isinstance(v, bool):
        return int(v)
    return v


def _insert_rows(con, table, spec, run_id, rows):
    names = [n for n, _ in spec]
    q = f"INSERT INTO {table} (run_id, {', '.join(names)}) VALUES ({', '.join('?' * (len(names) + 1))})"
    con.executemany(q, [[run_id] + [_val(r.get(n), t) for n, t in spec] for r in rows])


def _single(con, table, spec, run_id, row):
    _insert_rows(con, table, spec, run_id, [row or {}])


def ingest(con, snap):
    """Guarda un snapshot. Si ya existe una corrida de ese dominio y fecha, la reemplaza."""
    d = snap["domain"]
    con.execute("INSERT OR IGNORE INTO domains(domain, business_name, location, language) VALUES (?,?,?,?)",
                (d, snap.get("business_name"), snap.get("location"), snap.get("language")))
    con.execute("UPDATE domains SET business_name=COALESCE(?, business_name), location=?, language=? WHERE domain=?",
                (snap.get("business_name"), snap.get("location"), snap.get("language"), d))
    did = con.execute("SELECT id FROM domains WHERE domain=?", (d,)).fetchone()["id"]
    con.execute("DELETE FROM runs WHERE domain_id=? AND run_date=?", (did, snap["run_date"]))
    cur = con.execute("INSERT INTO runs(domain_id, run_date, source) VALUES (?,?,?)", (did, snap["run_date"], snap.get("source")))
    rid = cur.lastrowid
    con.execute("INSERT INTO raw_snapshots(run_id, payload) VALUES (?,?)", (rid, json.dumps(snap, ensure_ascii=False)))
    for t, spec in LIST_TABLES.items():
        _insert_rows(con, t, spec, rid, snap.get(t, []))
    for (a, b), (t, spec) in NESTED_LISTS.items():
        _insert_rows(con, t, spec, rid, (snap.get(a) or {}).get(b, []))
    _single(con, "overview", SINGLE_TABLES["overview"], rid, snap.get("overview"))
    _single(con, "lighthouse", SINGLE_TABLES["lighthouse"], rid, snap.get("lighthouse"))
    _single(con, "onpage", SINGLE_TABLES["onpage"], rid, {"data": snap.get("onpage")})
    _single(con, "site", SINGLE_TABLES["site"], rid, {"data": snap.get("site")})
    bl = dict(snap.get("backlinks", {}).get("summary") or {})
    bl["extra"] = {k: snap["backlinks"].get(k) for k in ("link_gap_note", "link_targets")} if snap.get("backlinks") else None
    _single(con, "bl_summary", SINGLE_TABLES["bl_summary"], rid, bl)
    ai = snap.get("ai") or {}
    chat = ai.get("chatgpt") or {}
    _single(con, "ai_meta", SINGLE_TABLES["ai_meta"], rid, {
        "google_mentions": ai.get("google_mentions"), "ai_search_volume": ai.get("ai_search_volume"),
        "model": chat.get("model"), "prompt": chat.get("prompt"), "cited_domains": chat.get("cited_domains")})
    misc = {k: snap.get(k) for k in ("seasonality", "serp_features", "notes")}
    misc["local"] = {k: v for k, v in (snap.get("local") or {}).items() if k not in ("pack", "platforms")}
    _single(con, "misc", SINGLE_TABLES["misc"], rid, {"data": misc})
    # los bloques de ChatGPT viven dentro de ai.chatgpt.blocks
    _insert_rows(con, "ai_blocks", AI_BLOCKS[1], rid, (snap.get("ai", {}).get("chatgpt") or {}).get("blocks", []))
    con.commit()
    return rid


def runs_for(con, domain):
    return [dict(r) for r in con.execute(
        "SELECT r.id, r.run_date, r.source FROM runs r JOIN domains d ON d.id=r.domain_id WHERE d.domain=? ORDER BY r.run_date", (domain,))]


def load_run(con, run_id):
    """Reconstruye el snapshot de una corrida desde las tablas normalizadas."""
    r = con.execute("SELECT r.run_date, r.source, d.* FROM runs r JOIN domains d ON d.id=r.domain_id WHERE r.id=?", (run_id,)).fetchone()
    snap = {"domain": r["domain"], "business_name": r["business_name"], "location": r["location"], "language": r["language"],
            "run_date": r["run_date"], "source": r["source"], "run_id": run_id}

    def rows(table, spec):
        out = []
        for row in con.execute(f"SELECT {', '.join(n for n, _ in spec)} FROM {table} WHERE run_id=?", (run_id,)):
            o = {}
            for n, t in spec:
                v = row[n]
                o[n] = json.loads(v) if (t == "JSON" and v is not None) else v
            out.append(o)
        return out

    for t, spec in LIST_TABLES.items():
        snap[t] = rows(t, spec)
    for k in ("is_me", "actionable"):
        for t in ("serp", "gap"):
            for x in snap[t]:
                if k in x:
                    x[k] = bool(x[k])
    for (a, b), (t, spec) in NESTED_LISTS.items():
        snap.setdefault(a, {})[b] = rows(t, spec)
    for t, spec in SINGLE_TABLES.items():
        got = rows(t, spec)
        snap[f"_{t}"] = got[0] if got else {}
    snap["overview"] = snap.pop("_overview")
    snap["lighthouse"] = snap.pop("_lighthouse")
    snap["onpage"] = snap.pop("_onpage").get("data")
    snap["site"] = snap.pop("_site").get("data")
    summ = snap.pop("_bl_summary")
    extra = summ.pop("extra", None) or {}
    snap["backlinks"]["summary"] = summ
    snap["backlinks"].update(extra)
    ai = snap.pop("_ai_meta")
    snap["ai"]["google_mentions"] = ai.get("google_mentions")
    snap["ai"]["ai_search_volume"] = ai.get("ai_search_volume")
    blocks = rows(AI_BLOCKS[0], AI_BLOCKS[1])
    for b in blocks:
        b["mentions_me"] = bool(b["mentions_me"])
    snap["ai"]["chatgpt"] = {"model": ai.get("model"), "prompt": ai.get("prompt"), "blocks": blocks, "cited_domains": ai.get("cited_domains") or []}
    misc = snap.pop("_misc").get("data") or {}
    snap["seasonality"] = misc.get("seasonality")
    snap["serp_features"] = misc.get("serp_features")
    snap["notes"] = misc.get("notes") or []
    snap["local"].update(misc.get("local") or {})
    for x in snap["local"]["pack"]:
        x["is_me"] = bool(x["is_me"])
    return snap
