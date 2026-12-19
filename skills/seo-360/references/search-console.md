# Search Console (opcional)

Search Console da los datos reales de Google: clics, impresiones, CTR y posición media por búsqueda y por página. Si la
persona no tiene acceso, el diagnóstico sigue igual y lo declara en «Límites».

## Cómo exportarlo (2 minutos)
1. Entrar a https://search.google.com/search-console y elegir la propiedad del sitio.
2. Menú «Rendimiento» → «Resultados de búsqueda».
3. Arriba, «Fecha» → «Últimos 16 meses» (o 3 meses si el sitio es nuevo) → «Aplicar». Marcar «Clics totales»,
   «Impresiones totales», «CTR medio» y «Posición media».
4. Botón «Exportar» (arriba a la derecha) → «Descargar CSV». Google descarga un .zip.
5. Dar a Claude la ruta del .zip o de la carpeta descomprimida (p. ej. `~/Downloads/sitio.com-Performance-on-Search-2026-12-19.zip`).

El .zip trae `Consultas.csv`, `Páginas.csv`, `Gráfico.csv`, `Dispositivos.csv`, `Países.csv`, `Filtros.csv` (o sus nombres
en inglés). Se leen los dos idiomas.

## Cómo se usa
- Escaneo libre o API: `"gsc_export": "<ruta>"` en el config.
- Modo MCP: `PYTHONPATH="$SKILL_DIR/scripts" python3 -m seo360.gsc <ruta> > gsc.json` y pegar el contenido en la clave
  `gsc` del snapshot.

## Qué hallazgos activa
- Evolución mensual real de clics (caídas y recuperaciones).
- Búsquedas en primera página con CTR bajo (títulos y metas que no convencen).
- Búsquedas en posiciones 8-20, a un paso de la primera página.
- Posición real de la marca.
- URLs del sitemap que nunca reciben clics y versiones duplicadas de URL (http, www, barra final, parámetros).

## Si no tiene acceso
Si el sitio es suyo pero nunca configuró Search Console, recomiéndalo como tarea (verificación por DNS o por etiqueta
HTML; en WordPress con Site Kit o Rank Math) y sigue con el diagnóstico.
