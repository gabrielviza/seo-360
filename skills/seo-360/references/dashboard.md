# Dashboard web

Se crea con `run.sh init` en `web/` (Astro + React + Recharts). Es un sitio estático.

```bash
cd web
npm install
npm run dev       # desarrollo
npm run build     # genera web/dist
```

- **Datos**: el dashboard lee `/data/report.json` (copia de la última corrida) y, con `?d=<dominio>`, `/data/<dominio>.json`. Cada `run`/`auto`/`web` los regenera en `web/public/data/`.
- **Publicar**: sube `web/dist` a Netlify, Vercel o Cloudflare Pages. Para actualizar a un cliente basta reemplazar `data/report.json` en el hosting; no hace falta recompilar. El botón «En vivo» recarga los datos cada minuto.
- **Varios clientes**: un solo sitio, un archivo por cliente (`/?d=cliente.com`).
- **PDF**: botón «Imprimir / PDF» (usa el diálogo del navegador; el estilo de impresión es claro y sin controles).
- **Estado de tareas**: se guarda en el navegador de quien lo usa. Para fijarlo en la base: `run.sh mark <dominio> <clave> hecho`.
- **Privacidad**: el JSON contiene los datos del cliente. Si el hosting es público, protege la URL (contraseña de Netlify/Vercel/Cloudflare Access).
- Personalizar: colores en `src/styles/global.css`, vistas en `src/components/` (una por bloque en `Pillars.tsx`).
