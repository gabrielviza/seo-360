<p align="center">
  <img src="assets/hero.svg" alt="SEO 360 · Habilidad para Claude Code" width="100%">
</p>

<p align="center">
  <a href="#inicio-rápido-paso-a-paso"><img src="https://img.shields.io/badge/Claude_Code-Plugin-e8622a?style=for-the-badge&logo=claude&logoColor=white&labelColor=0d0d0e" alt="Plugin de Claude Code"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/Versi%C3%B3n-2.0-e8622a?style=for-the-badge&labelColor=0d0d0e" alt="Versión 2.0"></a>
  <a href="#"><img src="https://img.shields.io/badge/Idioma-Espa%C3%B1ol-e8622a?style=for-the-badge&labelColor=0d0d0e" alt="Español"></a>
  <a href="https://www.skool.com/ecosistema-digital-360/about"><img src="https://img.shields.io/badge/Comunidad-Ecosistema_Digital_360-0d0d0e?style=for-the-badge&labelColor=e8622a" alt="Comunidad Ecosistema Digital 360"></a>
</p>

<p align="center"><b>Escribe tu dominio, pega un prompt y recibe el diagnóstico SEO completo de tu sitio: Google, Google Maps y ChatGPT.</b></p>

<p align="center">
SEO 360 es una habilidad para Claude Code que escanea el SEO técnico, la velocidad, Search Console, tu perfil de Google
Business, el SEO local y si ChatGPT recomienda tu negocio. Ordena todo en los 8 bloques del Módulo 2 de la comunidad y
te entrega dos reportes: el <b>informe técnico</b> para tu equipo y el <b>reporte ejecutivo</b> estilo agencia para presentar
al dueño o a tu cliente. Cada hallazgo trae evidencia, cómo corregirlo en tu plataforma y la lección donde lo aprendes.
</p>

<p align="center">
  <a href="#qué-te-entrega">Qué te entrega</a> ·
  <a href="#inicio-rápido-paso-a-paso">Inicio rápido</a> ·
  <a href="#el-prompt-inicial">Prompt inicial</a> ·
  <a href="#qué-escanea">Qué escanea</a> ·
  <a href="#de-dónde-salen-los-datos">Datos</a> ·
  <a href="#lo-que-dices-y-lo-que-pasa">Uso</a> ·
  <a href="#llaves-y-conectores">Llaves</a> ·
  <a href="#preguntas-frecuentes">FAQ</a> ·
  <a href="#acerca-de">Acerca de</a>
</p>

---

## Qué te entrega

<p align="center"><img src="assets/reporte-ejecutivo.png" alt="Reporte ejecutivo SEO 360: portada y resumen en 60 segundos" width="100%"></p>

| | Para quién | Qué trae |
|---|---|---|
| **Reporte ejecutivo** (HTML → PDF) | Dueño, gerente o cliente | Portada con tu marca, resumen en 60 segundos con puntaje 0-100, indicadores clave, salud de los 8 bloques, las 7 prioridades con su porqué, matriz impacto × esfuerzo, hoja de ruta 30 · 60 · 90 días, visibilidad en ChatGPT y en el mapa, quién hace qué y próximos pasos |
| **Informe técnico** (Excel) | Equipo: desarrollo, diseño, contenido, SEO | Resumen gerencial, plan de tareas con instrucciones para WordPress, Shopify, Astro u otra plataforma, una pestaña por bloque con la evidencia y un historial de corridas |
| **Dashboard web** (con DataForSEO) | Cliente y equipo | Gráficos, tablero de tareas por responsable e impresión a PDF. Sitio estático para Netlify, Vercel o Cloudflare Pages |
| **Base SQLite** | Tú | Todas las corridas guardadas para comparar mes a mes |

## Inicio rápido (paso a paso)

**Paso 0 · Lo que necesitas.** [Claude Code](https://claude.com/claude-code) (app de escritorio, pestaña Code, o terminal)
y Python 3.9 o superior. Nada más para el escaneo libre.

<details>
<summary>¿No sabes si tienes Python?</summary>

Abre la terminal y escribe `python3 --version` (en Windows, `python --version`). Si ves `Python 3.9` o mayor, listo.
Si no, descárgalo de [python.org/downloads](https://www.python.org/downloads/) y, en Windows, marca **«Add Python to PATH»**
al instalar. También puedes pedirle a Claude Code: *«ayúdame a instalar Python»*.
</details>

**Paso 1 · Instala la habilidad.** En la terminal:

```bash
claude plugin marketplace add gabrielviza/seo-360
claude plugin install seo-360@seo-360
```

Dentro de Claude Code puedes hacer lo mismo con `/plugin marketplace add gabrielviza/seo-360` y luego
`/plugin install seo-360@seo-360`. Reinicia Claude Code para que la cargue.

<details>
<summary>Instalación manual (sin plugin)</summary>

```bash
git clone https://github.com/gabrielviza/seo-360.git
mkdir -p ~/.claude/skills
cp -R seo-360/skills/seo-360 ~/.claude/skills/seo-360
```
En Windows (Git Bash) el destino es `%USERPROFILE%\.claude\skills\seo-360`.
</details>

**Paso 2 · Crea una carpeta para tus reportes** (por ejemplo `Documentos/SEO-mi-negocio`) y ábrela en Claude Code.
Ahí quedan la base de datos, los Excel y los reportes.

**Paso 3 · (Opcional) Exporta Search Console.** Rendimiento → Fecha: últimos 16 meses → **Exportar → Descargar CSV**.
Guarda la ruta del `.zip`. ¿No tienes acceso? Sigue sin él.

**Paso 4 · Pregúntale a ChatGPT.** Haz las 3 preguntas del prompt (por ejemplo *«¿Cuáles son las mejores cafeterías de
especialidad en Miraflores?»*) y copia las respuestas completas.

**Paso 5 · Pega el prompt inicial** de [PROMPT-INICIAL.md](PROMPT-INICIAL.md) con tus datos. Claude prepara todo, corre
el escaneo y te avisa si falta algo. La primera vez instala `openpyxl` en un entorno de la carpeta (te pide permiso).

**Paso 6 · Abre tus reportes.** Claude te da las rutas. Abre el **reporte ejecutivo** en el navegador y pulsa
**«Imprimir / guardar PDF»**. Abre el **Excel** y empieza por la pestaña «Plan de tareas».

**Paso 7 · Repite en 30 días.** Mismo prompt, mismo dominio: los reportes muestran cuánto mejoró el puntaje.

> [!NOTE]
> Actualizar a la última versión: `claude plugin update seo-360@seo-360`.

## El prompt inicial

<details open>
<summary>Ver el prompt (cópialo completo)</summary>

```text
Usa la habilidad seo-360 y haz el diagnóstico SEO 360 completo de mi sitio.

DATOS DEL NEGOCIO
- Sitio web: https://
- Nombre del negocio:
- Ciudad y país:
- Idioma del sitio: español
- Qué vendo (una línea):
- ¿Atiendo en un local o zona (negocio local) o solo en línea?:
- Búsqueda local principal (cómo me buscarían en Google Maps):
- Competidores (2-3 webs, opcional):

GOOGLE BUSINESS PROFILE
- ¿Tengo perfil en Google Maps? (sí / no):
- Si sí: nombre como aparece, categoría, valoración (★) y número de reseñas:

CHATGPT (pregunta esto en ChatGPT y pega lo que responde)
1. Pregunta: ¿Cuáles son los mejores [lo que vendo] en [ciudad]?
   Respuesta de ChatGPT:
2. Pregunta: ¿Dónde puedo [comprar / contratar] [producto o servicio] en [ciudad]?
   Respuesta de ChatGPT:
3. Pregunta: [una pregunta propia de mis clientes]
   Respuesta de ChatGPT:

SEARCH CONSOLE (opcional)
- Ruta de la exportación (carpeta o .zip de Rendimiento → Exportar → Descargar CSV), o «no tengo»:

QUÉ QUIERO RECIBIR
- Informe técnico (Excel con plan de tareas) y reporte ejecutivo (para presentar al dueño o cliente).
```
</details>

¿Prisa? También funciona en una línea: *«Haz el SEO 360 de midominio.com, soy una cafetería en Miraflores»*. Claude te
pregunta solo lo que falte.

## Qué escanea

Los 8 bloques del **Módulo 2 · SEO · Gema de la Mente**. Cada hallazgo dice en qué lección se aprende a corregirlo.

| # | Bloque | La pregunta que responde | Escaneo libre | Con DataForSEO |
|---|---|---|:---:|:---:|
| 1 | Fundamentos | ¿Google puede rastrear e indexar el sitio? | ✅ | ✅ |
| 2 | Palabras clave | ¿Buscamos las palabras que sí compran? | ✅ con Search Console | ✅ volumen, gap |
| 3 | Arquitectura | ¿Cada intención tiene su URL? | ✅ | ✅ |
| 4 | On-Page | ¿Cada página responde lo que busca la persona? | ✅ | ✅ competencia |
| 5 | SEO técnico | ¿Es rápido, limpio y entendible? | ✅ PageSpeed móvil | ✅ |
| 6 | SEO local | ¿Aparecemos en el mapa? | ✅ perfil de Google | ✅ + mapa en vivo |
| 7 | GEO · IA | ¿ChatGPT nos recomienda y cita? | ✅ tus respuestas | ✅ automático + Google AI |
| 8 | Autoridad | ¿Otros sitios hablan de nosotros? | — | ✅ backlinks y spam |

Los bloques sin datos salen como **«Sin datos»**: no se califican ni bajan tu promedio. La habilidad no inventa cifras.

<details>
<summary>Ver el detalle de lo que revisa</summary>

- **Rastreo e indexación**: robots.txt, bloqueos a Google, sitemap y número de URLs, meta robots, http → https, www, versiones duplicadas de URL.
- **On-page**: title y meta descripción (largo), H1, cantidad de texto, imágenes sin alt, Open Graph para redes, texto de plantilla olvidado.
- **Schema JSON-LD**: Organization con sameAs (entidad), LocalBusiness, Product, BreadcrumbList, FAQPage.
- **Velocidad**: rendimiento, LCP, CLS, TBT, peso de la página (Lighthouse / PageSpeed Insights).
- **Search Console**: evolución de clics, búsquedas en primera página con CTR bajo, búsquedas a un paso del top 10, posición de tu marca, URLs que nunca reciben clics.
- **SEO local**: perfil de Google (existe, categoría, ★, reseñas), mapa de Google para tu búsqueda principal, NAP, página local.
- **GEO**: ¿ChatGPT te nombra?, a quién recomienda, qué fuentes cita, marca declarada como entidad, rastreadores de IA bloqueados en robots.txt.
- **Autoridad** (DataForSEO): dominios que enlazan, anchors spam, enlaces nuevos y perdidos, sitios donde pedir mención.
- **Analítica**: si hay GA4, Tag Manager, Clarity o Meta Pixel instalados.
</details>

## De dónde salen los datos

<p align="center"><img src="assets/flujo.svg" alt="Flujo: prompt inicial, escaneo 360, diagnóstico, informe técnico y reporte ejecutivo" width="100%"></p>

| Modo | Para quién | Qué necesitas | Costo |
|---|---|---|---|
| **Escaneo libre** | Alumnos y primeros diagnósticos | Python 3. Opcional: Search Console, clave gratis de PageSpeed | Gratis |
| **DataForSEO por API** | Consultores, reportes mensuales | Cuenta de [DataForSEO](https://dataforseo.com) y su API login/password en `.env` | Pago por uso |
| **MCP de DataForSEO** | Si ya conectaste el MCP en Claude Code | `npx -y dataforseo-mcp-server` configurado | Pago por uso |

Claude elige el modo solo: si encuentra credenciales de DataForSEO usa la API; si no, el escaneo libre.

## Lo que dices y lo que pasa

| Lo que dices | Lo que pasa |
|---|---|
| *«Haz el SEO 360 de midominio.com»* | Te pregunta lo que falte y corre el diagnóstico completo |
| *(pegas el prompt inicial)* | Arma la configuración, escanea y entrega los dos reportes |
| *«Aquí está mi Search Console: ~/Downloads/…zip»* | Suma clics, impresiones y posiciones reales al diagnóstico |
| *«¿ChatGPT recomienda mi negocio?»* | Analiza tus respuestas de ChatGPT: si te nombra, a quién recomienda y qué fuentes cita |
| *«Dame solo el reporte ejecutivo»* | Regenera el ejecutivo de la última corrida |
| *«Actualiza el reporte de midominio.com»* | Nueva corrida y comparación con la anterior |
| *«Marca la tarea op-h1 como hecha»* | Guarda el estado en la base; si el problema vuelve, la reabre |
| *«Explícame este hallazgo»* | Te dice por qué importa, cómo corregirlo en tu plataforma y en qué lección del M2 se ve |

<details>
<summary>Comandos que usa la habilidad por dentro</summary>

```bash
run.sh init [carpeta]                 # prepara la carpeta de trabajo
run.sh libre config/<dominio>.json    # escaneo libre → Excel + reporte ejecutivo
run.sh auto  config/<dominio>.json    # con DataForSEO → Excel + dashboard + ejecutivo
run.sh run   snapshots/<dominio>/<fecha>.json
run.sh ejecutivo <dominio>            # solo el reporte ejecutivo
run.sh status <dominio>               # corridas guardadas
run.sh mark <dominio> <clave> hecho   # estado de una tarea
```
</details>

## Llaves y conectores

> [!WARNING]
> Nunca pegues claves ni contraseñas en el chat. Van en el archivo `.env` de tu carpeta de trabajo, que escribes tú.
> Si pegaste una por error, regénérala en el panel del servicio.

| Conector | Para qué | Variable en `.env` | ¿Obligatorio? |
|---|---|---|---|
| PageSpeed Insights | Velocidad y Core Web Vitals | `PAGESPEED_API_KEY` | No. Sin clave funciona, pero Google limita las consultas; en una sala con muchas personas conviene crear una gratis |
| DataForSEO | Palabras clave, competencia, backlinks, mapa, Google AI, ChatGPT automático | `DATAFORSEO_LOGIN`, `DATAFORSEO_PASSWORD` | No |
| Search Console | Datos reales de Google | — (exportas un .zip) | No |

<details>
<summary>Crear la clave gratis de PageSpeed (3 minutos)</summary>

1. Entra a [console.cloud.google.com](https://console.cloud.google.com) y crea un proyecto.
2. **APIs y servicios → Biblioteca** → busca **PageSpeed Insights API** → **Habilitar**.
3. **APIs y servicios → Credenciales → Crear credenciales → Clave de API**.
4. En tu carpeta de trabajo crea un archivo `.env` con la línea `PAGESPEED_API_KEY=tu_clave`.

Sin clave también puedes abrir [pagespeed.web.dev](https://pagespeed.web.dev), analizar tu home en **Móvil** y darle a
Claude los 4 puntajes y el LCP.
</details>

## Estructura del repositorio

<details>
<summary>Ver el árbol</summary>

```text
seo-360/
├── .claude-plugin/          plugin.json y marketplace.json (instalación con /plugin)
├── PROMPT-INICIAL.md        el prompt que copian los alumnos
├── assets/                  imágenes del README
└── skills/seo-360/
    ├── SKILL.md             instrucciones de la habilidad
    ├── references/          prompt inicial, reporte ejecutivo, escaneo libre, Search Console, MCP, módulo M2
    ├── assets/              guía de instalación y snapshot de ejemplo
    └── scripts/
        ├── run.sh           punto de entrada (macOS, Linux, Windows con Git Bash)
        └── seo360/          motor en Python: escaneo, reglas, Excel, reporte ejecutivo, dashboard
```
</details>

## Qué NO hace

- No toca tu sitio: solo lee páginas públicas. Las correcciones las haces tú o tu equipo con el plan de tareas.
- No inventa datos: lo que no pudo medir aparece en «Límites de esta revisión».
- No reemplaza a Search Console ni a una consultoría: es el punto de partida para priorizar.
- El escaneo libre revisa la home a fondo y el sitemap completo, pero no rastrea todas las URLs una por una.

## Preguntas frecuentes

**¿Necesito pagar algo?**
No. El escaneo libre es gratis. DataForSEO es opcional y se paga por uso.

**¿Funciona con WordPress, Shopify, Wix, Astro…?**
Sí. El diagnóstico no depende de la plataforma; las instrucciones de corrección se adaptan a WordPress, Shopify y Astro, y hay una versión general para el resto.

**¿Y si no tengo Search Console?**
Sigue igual. Los bloques que dependen de él quedan como «Sin datos» o se miden con otras fuentes.

**¿Cómo mido si ChatGPT me recomienda sin pagar?**
Haz las 3 preguntas en ChatGPT y pega las respuestas en el prompt. La habilidad detecta si te nombra, a quién recomienda y qué sitios cita. Con DataForSEO lo hace sola.

**¿Puedo hacerle el reporte a un cliente?**
Sí. El reporte ejecutivo está pensado para presentarlo. Guárdalo en PDF desde el navegador.

**PageSpeed me da error 429.**
Google limita las consultas sin clave. Crea la clave gratis (ver [Llaves y conectores](#llaves-y-conectores)) o copia los puntajes de pagespeed.web.dev.

**¿Dónde quedan mis datos?**
En tu computadora, en la carpeta de trabajo (`db/seo360.db`, `reports/`). Para medir solo se consultan servicios con tu dominio (PageSpeed Insights y, si lo usas, DataForSEO); tus reportes no se suben a ningún lado.

## Acerca de

SEO 360 es la metodología de diagnóstico del **Módulo 2 · SEO · Gema de la Mente** de la comunidad
**[Ecosistema Digital 360](https://www.skool.com/ecosistema-digital-360/about)**, creada por Gabriel Viza
(@gabriel.viza · Consultor digital). En la comunidad aprendes a corregir cada hallazgo, lección por lección.

<p align="center">
  <a href="https://www.skool.com/ecosistema-digital-360/about"><img src="assets/logo.png" alt="Ecosistema Digital 360" width="240"></a>
</p>

## Licencia

© 2026 Gabriel Viza · Ecosistema Digital 360. Todos los derechos reservados. Uso permitido para miembros y alumnos de la
comunidad y para los reportes de sus propios sitios o clientes.

---
<!-- marca:inicio -->
<sub>Hecho con Claude Code · <b>@gabriel.viza · Consultor digital</b> · <a href="https://www.skool.com/ecosistema-digital-360/about">Comunidad Ecosistema Digital 360</a></sub>
<!-- marca:fin -->
