"""Los 8 bloques del Módulo 2 · SEO (Gema de la Mente, Ecosistema Digital 360).
Cada hallazgo del reporte apunta a una lección de este temario."""

MODULE = "M2 · SEO · Gema de la Mente"

PILLARS = [
    {"id": "fundamentos", "n": 1, "name": "Fundamentos y mindset", "short": "Fundamentos",
     "question": "¿Google puede rastrear, indexar y posicionar el sitio?",
     "topics": ["SEO vs GEO (IA)", "Búsqueda: Crawl, Index, Rank", "Sistemas de Búsqueda Conversacional", "Zero-Click y Atribución"]},
    {"id": "keywords", "n": 2, "name": "Investigación de palabras clave", "short": "Palabras clave",
     "question": "¿Estamos buscando las palabras que sí compran?",
     "topics": ["Tipos de intención", "Validación (Keyword Sweet Spot)", "Clustering y Agrupación", "Herramientas: Planner, Screaming Frog, Semrush"]},
    {"id": "arquitectura", "n": 3, "name": "Arquitectura web", "short": "Arquitectura",
     "question": "¿Cada intención tiene su propia URL?",
     "topics": ["Estructura transaccional", "Una URL por intención", "Prevención de canibalización", "Sitios y jerarquía de niveles"]},
    {"id": "onpage", "n": 4, "name": "Optimización On-Page y contenido", "short": "On-Page",
     "question": "¿Cada página responde bien lo que busca la persona?",
     "topics": ["Análisis de competencia", "Estructura H1, H2, H3", "Copywriting y voz de marca", "Satisfacción de intención de búsqueda", "Optimización para extracción con IA"]},
    {"id": "tecnico", "n": 5, "name": "SEO técnico", "short": "Técnico",
     "question": "¿El sitio es rápido, limpio y entendible por buscadores?",
     "topics": ["Meta Title y Meta Descripción", "Schema Markup (JSON-LD)", "WPO (Velocidad y Core Web Vitals)", "Sitemaps y Robots.txt", "Indexación (Search Console)"]},
    {"id": "local", "n": 6, "name": "SEO local", "short": "Local",
     "question": "¿Aparecemos en el mapa cuando buscan cerca?",
     "topics": ["Google Business Profile (GBP)", "Categorías y áreas de servicio", "Gestión de reseñas y flujo", "NAP (Name, Address, Phone)", "Citas en directorios locales"]},
    {"id": "geo", "n": 7, "name": "GEO (Generative Engine Optimization)", "short": "GEO · IA",
     "question": "¿Las IAs nos recomiendan y nos citan?",
     "topics": ["Los 4 pilares", "Métricas GEO", "Autoridad de entidad (Knowledge Graph)"]},
    {"id": "autoridad", "n": 8, "name": "Autoridad y off-page", "short": "Autoridad",
     "question": "¿Otros sitios confiables hablan de nosotros?",
     "topics": ["Backlinks de calidad", "Guest posting y relaciones públicas", "Digital PR y menciones en medios", "Evitar PBNs y spam"]},
]
PILLAR_BY_ID = {p["id"]: p for p in PILLARS}

# Severidades de menor a mayor gravedad; 'bien' es lo que ya funciona.
SEVERITIES = ["urgente", "importante", "mejora", "bien"]
PENALTY = {"urgente": 20, "importante": 10, "mejora": 4, "bien": 0}
