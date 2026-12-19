"""Uso:  python -m seo360 <comando> ...

  init     [carpeta]                crea la carpeta de trabajo (config, .env, dashboard web, logo)
  ingest   <snapshot.json>          guarda una corrida en la base y calcula los hallazgos
  report   <dominio> [--run FECHA]  genera el Excel (reports/)
  web      <dominio>                exporta los datos del dashboard (web/public/data/report.json)
  run      <snapshot.json>          ingest + report + web + ejecutivo en un paso
  libre    <config/dominio.json>    escaneo SIN DataForSEO (sitio, PageSpeed, Search Console, GBP, ChatGPT) + run
  ejecutivo <dominio>               genera el reporte ejecutivo (HTML listo para PDF) en reports/
  collect  <config/dominio.json>    consulta DataForSEO por API y genera el snapshot (requiere .env)
  auto     <config/dominio.json>    collect + run: la corrida completa de un cliente
  status   <dominio>                lista las corridas guardadas
  mark     <dominio> <clave> <estado>  cambia el estado de una tarea (abierto, en curso, hecho)
"""
import json
import sys

from . import db, export_excel, export_exec, export_web, pipeline


def init_workspace(target):
    import os
    import shutil
    from pathlib import Path
    from .paths import ASSETS, home
    dest = Path(target).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    os.environ["SEO360_HOME"] = str(dest)
    for sub in ("config", "snapshots", "reports", "db"):
        (dest / sub).mkdir(exist_ok=True)
    if not (dest / ".env").exists() and (ASSETS / ".env.example").exists():
        shutil.copy(ASSETS / ".env.example", dest / ".env.example")
    if (ASSETS / "config.example.json").exists() and not (dest / "config" / "ejemplo.com.json").exists():
        shutil.copy(ASSETS / "config.example.json", dest / "config" / "ejemplo.com.json")
    if (ASSETS / "libre.ejemplo.json").exists() and not (dest / "config" / "libre.ejemplo.json").exists():
        shutil.copy(ASSETS / "libre.ejemplo.json", dest / "config" / "libre.ejemplo.json")
    tpl = ASSETS / "web-template"
    if tpl.exists() and not (dest / "web").exists():
        shutil.copytree(tpl, dest / "web")
        (dest / "web" / "public" / "data").mkdir(parents=True, exist_ok=True)
        print("dashboard copiado a", dest / "web", "(ejecuta npm install dentro de web/)")
    print("carpeta de trabajo lista:", dest)
    print("siguiente paso: copia config/libre.ejemplo.json (sin DataForSEO) o config/ejemplo.com.json (con DataForSEO) con el nombre del dominio,")
    print("complétalo y corre  run.sh libre config/<dominio>.json  o  run.sh auto config/<dominio>.json")
    return 0


def outputs(con, domain):
    """Informe técnico (Excel + datos del dashboard) y reporte ejecutivo. Si uno falla, los demás igual se generan."""
    last = db.load_run(con, db.runs_for(con, domain)[-1]["id"])
    for label, fn in (("excel", export_excel.build), ("web", export_web.build), ("ejecutivo", export_exec.build)):
        if label == "web" and ((last.get("overview") or {}).get("keywords") is None or last.get("source") == "escaneo-libre"):
            print("web: dashboard omitido (necesita DataForSEO; en el escaneo libre la entrega es el Excel y el reporte ejecutivo)")
            continue
        try:
            print(f"{label}:", fn(con, domain))
        except Exception as ex:  # p. ej. un bloque sin datos en el escaneo libre
            print(f"{label}: no se pudo generar ({type(ex).__name__}: {ex})", file=sys.stderr)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    cmd, args = argv[1], argv[2:]
    if cmd == "init":
        return init_workspace(args[0] if args else ".")
    if cmd in ("ingest", "run", "collect", "auto", "libre", "report", "web", "ejecutivo", "status") and not args:
        print(__doc__)
        return 1
    con = db.connect()
    if cmd in ("ingest", "run"):
        snap = json.load(open(args[0]))
        rid = pipeline.process(con, snap)
        print(f"corrida guardada: {snap['domain']} {snap['run_date']} (run_id={rid})")
        if cmd == "run":
            outputs(con, snap["domain"])
    elif cmd in ("collect", "auto", "libre"):
        if cmd == "libre":
            from . import lite as collector
        else:
            from . import collect as collector
        path = collector.collect(args[0])
        print("snapshot:", path)
        if cmd in ("auto", "libre"):
            snap = json.load(open(path))
            pipeline.process(con, snap)
            outputs(con, snap["domain"])
    elif cmd == "ejecutivo":
        print("ejecutivo:", export_exec.build(con, args[0]))
    elif cmd == "report":
        print(export_excel.build(con, args[0]))
    elif cmd == "web":
        print(export_web.build(con, args[0]))
    elif cmd == "status":
        for r in db.runs_for(con, args[0]):
            print(r["run_date"], r["source"], f"run_id={r['id']}")
    elif cmd == "mark":
        dom, key, status = args[0], args[1], args[2]
        did = con.execute("SELECT id FROM domains WHERE domain=?", (dom,)).fetchone()["id"]
        con.execute("INSERT INTO finding_state(domain_id,key,status) VALUES (?,?,?) ON CONFLICT(domain_id,key) DO UPDATE SET status=excluded.status, updated_at=CURRENT_TIMESTAMP", (did, key, status))
        con.commit()
        print("ok")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
