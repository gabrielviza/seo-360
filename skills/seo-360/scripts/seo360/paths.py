"""Rutas: el código (PKG) puede vivir en la carpeta de la habilidad; los datos viven en la carpeta de trabajo (home)."""
import os
from pathlib import Path

PKG = Path(__file__).resolve().parent
ASSETS = PKG / "assets"


def home():
    """Carpeta de trabajo del cliente: db/, snapshots/, reports/, web/, config/, .env. Usa SEO360_HOME o la carpeta actual."""
    return Path(os.environ.get("SEO360_HOME") or os.getcwd()).resolve()


def logo():
    for p in (ASSETS / "logo-ecosistema-digital-360.png", home() / "assets" / "logo-ecosistema-digital-360.png", PKG.parent / "assets" / "logo-ecosistema-digital-360.png"):
        if p.exists():
            return p
    return None
