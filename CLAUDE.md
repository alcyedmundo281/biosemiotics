# CLAUDE.md — Manual de operación del atlas biosemiotics

Este archivo le enseña a cualquier sesión de Claude Code cómo trabajar en este repositorio. **Léelo completo al arrancar.** No improvises el flujo: está escrito aquí por una razón.

---

## Qué es este proyecto

Un atlas educativo de POCUS (ecografía en el punto de atención) para el médico de primer contacto, en español. Su tesis es semiótica: cada hallazgo ecográfico es un **signo** que une un **significante** (lo que se ve), un **significado** (la realidad clínica) y una **decisión** (qué cambia en el manejo).

Autor y responsable clínico: Dr. Alcy Torres. Toda decisión clínica final es suya.

## Identidad del seriado e ISSN

El título **biosemiotics — atlas de POCUS para el médico de primer contacto**,
subtítulo incluido, está vinculado al **ISSN 3144-7813 (en línea)**, asignado
el 04/11/2026 por el U.S. ISSN Center (solicitud APPL0007942).
Cambiar ese título exige avisar previamente a la Library of Congress y puede
requerir un ISSN nuevo. **No se modifica sin decisión explícita de Alcy.**

El ISSN identifica el seriado en línea, no las ediciones del libro con ISBN:
no se añade a sus créditos ni a su línea de filiación. En el sitio se exhibe
como «ISSN 3144-7813 (en línea)». En JSON-LD las fichas son `ScholarlyArticle`
con `isPartOf` hacia el nodo `Periodical`, que lleva el título exacto e `issn`.
La licencia editorial es CC BY 4.0; las licencias `licencia_img` de Commons
pertenecen a las imágenes y no se sustituyen por la licencia del texto.

## Regla de oro del sistema

**Una fuente, muchas salidas.** El banco de archivos `.qmd` es la ÚNICA fuente de verdad. Todo lo demás (`build/`, el índice, el HTML, el XML experimental de `build/jats/`, el proyecto Quarto de `build/quarto/`) es **derivado** y se regenera. NUNCA edites archivos en `build/` a mano: el siguiente `indice.py` o `qmd.py` los sobrescribe. Si algo está mal en una salida, se arregla en el `.qmd` de origen y se recompila.

## Mapa del repositorio

```
proyecto-biosemiotics/
├── CLAUDE.md                    ← este archivo
├── mapa-maestro-biosemiotics.md ← QUÉ escribir y en qué orden (léelo siempre)
├── conceptos/*.qmd              ← el "por qué" (física, artefactos, técnica)
├── signos/*.qmd                 ← el "qué hago" (significante→significado→decisión)
├── casos/*.qmd                  ← casos sintéticos con fines docentes
├── scripts/                     ← build.py, qmd.py, epub.py, libro.py, indice.py, refs.py
├── refs.bib                     ← bibliografía (SOLO desde PubMed vía refs.py)
├── paratextos/                  ← textos fijos del libro (declaración de uso de IA)
├── assets/                      ← plantillas para nuevo.py
└── build/                       ← GENERADO; solo se versionan index.json
                                    y atlas-inject.html
```

La documentación de referencia está incorporada en [docs/atlas/README.md](docs/atlas/README.md): esquema de entidades, metadatos e instructivo del artículo. Consúltala para el detalle de campos y secciones. No requiere instalar la antigua skill `biosemiotics-atlas` ni conservar su archivo externo.

## Compilar el libro en PDF (`build/libro.pdf`)

```bash
python scripts/libro.py --salida build/libro.pdf --solo-publicados
```

**El LaTeX ya no se escribe a mano.** `build_latex()` y sus auxiliares
—`markdown_a_latex()`, `escape_latex()`, `figura_latex()`— se jubilaron: eran
~350 líneas que reimplementaban la conversión y el escape en paralelo al
ensamblado del EPUB, con el riesgo permanente de que las dos ediciones
divergieran. Ahora el PDF sale del **mismo proyecto Quarto** que el EPUB, y
`libro.py` solo renderiza y valida.

El compilador sigue siendo **LuaLaTeX, no pdflatex**. El banco escribe umbrales
y decisiones con símbolos Unicode estructurales (`≥`, `→`, `±`) porque así se
leen en la clínica. `_quarto.yml` fija `pdf-engine: lualatex` y
`mainfont: Libertinus Serif` (con `Libertinus Sans` para encabezados), que
cubren esos glifos, griego y cirílico sin fallback silencioso. Con pdflatex
verías `Missing character` en cuanto el texto traiga `≥`/`→`/`±`: no es un
error del banco, es el compilador equivocado.

**Diseño del libro impreso.** Vive en `assets/libro/`: `preambulo.tex`
(KOMA-Script `scrbook`, 170 × 244 mm (6,69 × 9,61 in, catálogo KDP/IngramSpark; caja de texto 132 × 192 mm), paleta de la portada, cabeceras, cajas) y
`diseno-pdf.lua`, un filtro de Quarto declarado solo bajo `format: pdf`. El
filtro no añade ni quita texto: convierte la Portadilla en portadilla impresa,
saca créditos y declaración del índice, abre página en cada órgano y ficha,
y envuelve la tríada del signo, «Dónde NO confiar» y «Evidencia» en sus
entornos. EPUB y HTML reciben el mismo Markdown que antes. Se numera hasta la
ficha y el índice impreso lista las fichas. Las figuras van `[H]`, bajo su
título, topadas al 62 % de la altura útil: así las 50 quedan en la página de
apertura de su ficha. Si cambias ese tope, mide de nuevo que ninguna salte.

**La fuente LaTeX es un entregable, no un intermedio.** `keep-tex` la deja en
**`build/quarto/libro.tex`** —no en `build/libro.tex`, que ya no existe— junto
a las imágenes que `qmd.py` copió al proyecto. Ese directorio compila tal cual,
sin depender del checkout:

```bash
cd build/quarto
lualatex -halt-on-error -interaction=nonstopmode libro.tex
```

**Declaración de uso de IA.** Su única fuente es
`paratextos/declaracion-ia.md`. `qmd.py` la inserta en la Portadilla, detrás de
«Créditos, licencia y uso», y sustituye `{N}` por las citas de **esta edición**,
no por las entradas de `refs.bib`. Los marcadores `{FICHAS_EDICION}` y
`{FECHA_CORTE}` describen únicamente las fichas y el corte de esa edición.
El colofón no incluye inventarios vivos del banco: esos conteos permanecen
en la instantánea fechada de `AI-USE.md`. La generación aborta
si falta el archivo, si `{N}` no aparece exactamente una vez, si queda un
marcador `{MAYÚSCULAS}` sin resolver o si alguna cita no es un `@article` con
PMID y DOI sin exención de Crossref: es lo que hace cierta la frase «verificadas
contra PubMed y Crossref». Para que créditos y declaración precedan al índice
del PDF, el índice automático de Quarto está apagado (`toc: false`) y
`portadilla()` emite `\tableofcontents` en LaTeX crudo, que EPUB y HTML ignoran.
`AI-USE.md` remite a ese archivo: si cambias uno, revisa el otro.

**Altura de figuras en el PDF.** El tope del 62 % es `qmd.ALTURA_MAXIMA_FIGURA`;
`qmd.preambulo_libro()` lo añade al final de `preambulo-libro.tex`. Alcy eligió
este diseño (#130: cada ficha abre página) frente al 90 % de #129, que solo
quitaba el desborde manteniendo la paginación anterior. El tope se aplica en
`\AtBeginDocument` a la macro que exista: `\pandocbounded` en las plantillas
recientes de Quarto y `\maxheight` en la de Quarto 1.5, que es la de la CI. Un
`\renewcommand\pandocbounded` directo compila en local y rompe la CI con
«Command \pandocbounded undefined».

Eso es lo que empaqueta `paquete_latex.py`: el proyecto entero menos `_salida/`.
El ZIP anterior mezclaba `build/libro.tex` con el árbol `assets/` del
repositorio y traía rutas `../assets/...` que solo resolvían desde `build/`.

**Dependencias de sistema:** `texlive-latex-recommended`,
`texlive-latex-extra`, `texlive-lang-spanish`, `texlive-luatex`,
`fonts-freefont-ttf` (portada SVG del EPUB) y Libertinus 7.051, que CI
descarga del release oficial porque Ubuntu 24.04 no la empaqueta.
**`biber` ya no hace falta**: el `.tex` de Quarto no usa
biblatex porque la bibliografía se emite ya resuelta por
`bibliografia.referencia_ghost()`.

## Compilar el EPUB (`build/atlas.epub`)

La primera edición citable incluye solo fichas que ya pasaron por la revisión
editorial en Ghost:

```bash
python scripts/build.py
python scripts/epub.py --salida build/atlas.epub --solo-publicados
```

**El manuscrito ya no se ensambla a mano.** `scripts/qmd.py` proyecta el banco a
un proyecto **Quarto book** en `build/quarto/` (`_quarto.yml` + un capítulo por
capítulo temático u órgano) y `epub.py` solo elige motor, renderiza y valida.
De ese mismo árbol salen EPUB, PDF y HTML con `quarto render build/quarto --to
<formato>`; ya no hay tres renderizadores del mismo contenido.

`epub.py` prefiere `quarto` y cae a `pandoc` sobre `build/quarto/libro-plano.md`
—el mismo libro aplanado, derivado de las mismas funciones— cuando Quarto no
está instalado. Fuerza uno u otro con `--motor quarto|pandoc`. Si las dos
salidas difieren en contenido, es un fallo de `qmd.py`, no una variante
editorial aceptable.

**Destinos de generación:** `qmd.py --destino` y las opciones `--proyecto`
de EPUB/PDF solo aceptan subdirectorios del `build/` real del repositorio;
no aceptan `build/` entero, enlaces ni junctions. Un directorio no vacío debe
ser un proyecto reconocido por `.biosemiotics-quarto`. Los proyectos anteriores
en `build/quarto/` se reconocen por sus archivos generados característicos.
El ensamblado se prepara en un temporal antes de reemplazar el proyecto previo.
Si falla también la restauración, el error indica la copia conservada para
recuperarla; no la borres. Esto no protege de ejecuciones concurrentes ni
convierte el render posterior de Quarto en una transacción.

La jerarquía es **parte (`#`) → capítulo temático u órgano (`##`) → ficha
(`###`) → cuerpo (`####`)**. El ensamblado anterior ponía la ficha en `###`
dejando el cuerpo en `##`, así que "La pregunta clínica" quedaba por encima del
título de su propia ficha y `--split-level=2` partía el EPUB dentro de cada
signo. No lo reintroduzcas.

**No uses la clave `part:` de Quarto.** Su escritor de EPUB no emite páginas
divisorias de parte: "Fundamentos" y las ocho partes de sistema desaparecían
del contenedor y del índice, y solo sobrevivían en la barra lateral del HTML.
Por eso `_quarto.yml` lleva una lista plana de capítulos y la parte se convierte
en el capítulo del libro. Tampoco declares `identifier` ni `rights` bajo
`book:`: no son propiedades válidas de ese esquema, y al nivel superior Quarto
las pasa a pandoc *además* del `epub-metadata.xml`, dejando dos
`dc:identifier` en el OPF.

Las citas **no** pasan a citeproc: el banco cita poco en línea y su evidencia
vive en `refs`, así que se sigue usando `bibliografia.resolver_citas()` +
`bibliografia.referencia_ghost()`, que numeran por ficha y emiten el estilo de la casa
con DOI y PMID. Cada ficha conserva su sección «Evidencia» y el libro cierra
con la bibliografía en orden de aparición.

El piso soportado del repositorio es Python 3.9. El generador requiere Python
3.9 o posterior, PyYAML y Quarto o Pandoc. El job de integridad debe probar
tanto 3.9 como la versión moderna fijada en CI; el job de citas no se duplica
para evitar repetir llamadas a PubMed. El generador lee el banco de
forma dinámica y hereda de `configuracion.py` el orden de capítulos y sistemas; no usa
listas manuales. El archivo resultante vive en `build/` y no se versiona. El
workflow `.github/workflows/epub.yml` se ejecuta automáticamente en cada cambio
relevante fusionado a `main`: instala Quarto, valida con EPUBCheck, compila el PDF
con LuaLaTeX desde el mismo proyecto y publica EPUB, PDF, TEX y ZIP LaTeX como
artifacts durante 90 días. En un release, además los adjunta al release. `workflow_dispatch` queda
solo como recuperación o para generar una edición de prueba.

**El EPUB es el puente con Ghost, no una copia muerta.** Cada ficha publicada
abre con `*Edición en línea:* <url>`, de modo que el lector salta del libro al
artículo vivo —donde están los loops y las correcciones posteriores—. Las
figuras salen como `<figure>` con `<figcaption>`, y el pie conserva fuente y
licencia **como enlaces**. Esto obliga a usar el lector `markdown` de pandoc:
`gfm` acepta `implicit_figures` pero la ignora, y aplana el pie a un `alt=` de
texto plano, con lo que los enlaces de crédito y licencia desaparecen sin que
falle nada.

El CSS del EPUB **no usa unidades `vh`**: los lectores basados en Adobe Digital
Editions las resuelven como 0 y la imagen queda embebida pero invisible.

El OPF declara el DOI dereferenciable (`https://doi.org/…`, con
`identifier-type` ONIX 06), la licencia con su URL en `dc:rights`, descripción,
fuente y los términos MeSH del banco como `dc:subject`. Título, autor, fecha,
idioma y editorial los aporta pandoc por `--metadata`; **no los dupliques** en
`epub-metadata.xml` o el OPF sale con dos `dc:title` y dos `dc:identifier`.
`validar_epub()` verifica todo esto —incluidos el recuento de `figcaption`, los
enlaces a Ghost y la portada declarada— y aborta si algo se perdió.

Cada figura debe declarar en `medios`: descripción, crédito, fuente y URL,
licencia y URL, y `archivo_local`. La ausencia de cualquiera de esos datos o
del archivo local aborta la compilación: no se omiten imágenes ni se infiere su
atribución. El libro con ISBN siempre usa fichas publicadas hasta FECHA_CORTE, incluido
el día de corte completo en UTC. El selector del seriado no tiene ese límite.
--solo-publicados se conserva por compatibilidad: omitirlo no abre el alcance
de la primera edición. Cambiar el corte para otra edición requiere una decisión
editorial y los identificadores que correspondan.

Metadatos actuales: DOI `10.5281/zenodo.21435362`; ISBN EPUB pendiente. La
portada tipográfica es original, CC BY 4.0, sin logos ni identidad visual del
HECAM/IESS. El EPUB incluye el aviso de uso exclusivamente educativo y una
página final de créditos de imágenes. Zenodo archiva el snapshot del
repositorio, no el asset del release; incorporar el binario al registro DOI
requiere una carga separada.

**Cicatriz de licencia (23/08/2026).** El atlas nació CC BY-NC 4.0 y pasó a
**CC BY 4.0** el 15/08/2026 por decisión explícita de Alcy (#41: "El atlas
pasa a CC BY 4.0"), que tocó los seis lugares donde vivía la licencia —fichas,
`indice.py`, `.zenodo.json`, README y el texto legal de `LICENSE`—. El
depósito de Zenodo de v0.1.0 (19/07/2026) es **anterior** a esa decisión y
quedó correctamente archivado con la licencia de su momento, CC BY-NC 4.0; lo
que pasó es que ningún release posterior volvió a depositar hasta ahora, así
que el DOI de concepto siguió resolviendo a esa versión desactualizada durante
más de una semana. v0.2.0 (23/08/2026) cierra esa brecha: hereda
`.zenodo.json` con CC BY 4.0 y es lo que resuelve hoy el DOI de concepto.
Zenodo no permite editar los metadatos de una versión ya publicada, así que
v0.1.0 conserva la licencia de su momento para siempre —verificable en
`https://api.datacite.org/dois/10.5281/zenodo.21435363`—, y eso es correcto,
no un error a corregir. **Lección:** un cambio de licencia en el repositorio
no se propaga solo al DOI ya acuñado; exige un release nuevo el mismo día,
o el registro citable queda diciendo algo que el repositorio ya no dice.

## Lo primero al arrancar una sesión

### Raíz y rutas de los comandos

Los scripts usan por defecto la raíz real del repositorio, obtenida desde su
propio archivo; el directorio actual no cambia el banco ni la carpeta `build/`.
Para otro banco usa `--raiz <ruta>`. Una raíz explícita relativa se resuelve
desde el directorio actual; `--destino`, `--proyecto`, `--salida` y `--db`
relativos se resuelven desde esa raíz. Las rutas absolutas se conservan.
`indice.py <raiz>` y `atlas.py <raiz>` siguen admitiendo la forma posicional
antigua, pero no se puede combinar con `--raiz`. La forma canónica es la bandera.

`consultas.py` y `senuelo.py` leen una única base, `build/atlas.db` bajo la raíz,
y aceptan `--db` para una ruta distinta. Si falta, fallan con la ruta exacta y
el comando de compilación. `nuevo.py` escribe siempre en la raíz seleccionada.
Este contrato no cambia la protección de `qmd.py`: el proyecto Quarto todavía
debe estar bajo el `build/` real del banco y no se amplía ningún permiso de borrado.

Instala la dependencia Python exacta y ejecuta el preflight de solo lectura:

```bash
python -m pip install -r requirements.txt
python scripts/preflight.py
```

Ese comando comprueba Python 3.9+, PyYAML, la estructura, el contrato editorial
y la coherencia de publicación e índice. Antes de generar EPUB/PDF/LaTeX usa
`python scripts/preflight.py --publicacion`; exige además Quarto, LuaLaTeX,
Java, `rsvg-convert` y EPUBCheck. Las versiones de referencia viven en CI.

1. Corre `git status` y reporta el estado. Si hay cambios sin commitear, avísalo antes de empezar.
2. Lee `mapa-maestro-biosemiotics.md` y di **qué signo toca según la oleada** (no saltes de oleada sin que Alcy lo pida).
3. Corre `python scripts/build.py` y reporta las alertas actuales (qué falta: abstracts, refs, urls).

## Flujo para agregar un signo

1. **Ubícalo en el mapa maestro.** Copia su fila: `sistema`, `organo`, `nivel`, oleada. No inventes estos valores — están definidos en la taxonomía del mapa.
2. **Crea el archivo** con `python scripts/nuevo.py signo <id> "<título>"` o partiendo de la plantilla.
3. **Contenido:** sigue la estructura estándar del instructivo (encabezados `##` LITERALES, que el XML de intercambio mapea automáticamente). Registro: permiso para el principiante, frases cortas, español claro.
4. **Abstract obligatorio:** 40-80 palabras, patrón qué se ve → qué significa → qué decide → dónde falla.
5. **`falsos_positivos` obligatorio:** un signo sin límites enseña a reconocer sin enseñar a dudar. Distingue *falso positivo* (algo que imita el signo sin serlo) de *variante* (el signo real con otra textura) — van en campos distintos.
6. **Referencias:** ver la regla dura abajo.
7. **`url` vacía por ahora.** La plantilla ya trae el campo `url: ""`. Déjalo vacío hasta que el artículo exista en Ghost — el atlas lo mostrará como "(sin publicar)", que es la verdad. **No inventes ni adivines el slug:** el de líneas B resultó ser `lineas-b-ultrasonido-pulmonar`, no `lineas-b`. La URL la da Alcy después de publicar.
8. **Valida:** `python scripts/build.py`. No continúes con errores.

## Reglas duras (no se rompen nunca)

### Contrato editorial antes de generar

`build.py`, `indice.py`, `atlas.py` y `qmd.generar()` bloquean la generación
antes de escribir si alguna ficha seleccionada incumple el contrato. Los errores
identifican archivo, entidad y campo o encabezado. EPUB/PDF heredan este control
mediante `qmd.generar()`; `--solo-publicados` valida las fichas seleccionadas.

Todos los tipos requieren título, cuerpo, nivel válido, abstract de 40–80 palabras
y una lista no vacía de claves existentes en `refs.bib`. Los conceptos requieren
dominio; conservan su estructura libre. Los signos requieren sistema válido,
órgano, ventana, sondas, significante, significado, decisión y falsos positivos,
además de las ocho secciones literales del instructivo. Los casos requieren
órgano, decisión semiótica, signos y sus siete secciones. Las secciones obligatorias
deben aparecer una sola vez y contener texto; los campos obligatorios no admiten
`TODO`. Las listas deben contener textos no vacíos.

Las fichas con `estado: borrador` pueden estar incompletas y quedan fuera de
Ghost, índice, atlas HTML y Quarto. `build.py` las conserva en SQLite y el grafo
de trabajo con alertas, también con `--solo db|grafo`. No distribuyas la base o
el grafo de trabajo como una edición revisada. Toda ficha seleccionada para un
derivado público debe cumplir el contrato editorial.

Este control comprueba estructura, no calidad clínica, veracidad de citas ni
autorización para publicar; una ficha estructuralmente válida aún necesita
revisión clínica y editorial.

### Estado de publicación y trazabilidad

`estado` es la autoridad común; la URL debe concordar con él:

| Estado | URL | Salidas públicas |
|---|---|---|
| `borrador` | Vacía | Excluido; solo trabajo local |
| `revisado` | Vacía | Ghost, índice y edición completa |
| `publicado` | URL pública real | Lo anterior y edición `--solo-publicados` |

Solo se pasa a `revisado` después de la aprobación editorial. Para un caso,
Los casos docentes del atlas son sintéticos: viñetas ficticias que no corresponden a pacientes reales. Declara `sintetico: true`, `consentimiento: no_aplica` y el aviso visible «Caso sintético con fines docentes». Las imágenes de Commons son ilustraciones independientes, no estudios del paciente ficticio, y conservan sus créditos y licencias. Esto no convierte una imagen de un paciente real en una imagen sintética ni sustituye la verificación de su procedencia. No atribuyas al caso una evolución observada. Si se incorpora un caso real en el futuro, se exige consentimiento obtenido y desidentificación; `composite: true` tampoco equivale a un caso sintético. La revisión clínica sigue siendo obligatoria antes de publicar.
Tener consentimiento no convierte por sí solo un borrador en revisado. Esto no
sustituye comprobar de-identificación y autorización real para publicar.

Registra `fecha_revision` (YYYY-MM-DD) cuando se aprueba la ficha y `ghost_id`
(ID real del post, 24 caracteres hexadecimales) cuando se crea en Ghost.
La migración histórica deja ambos en `null` cuando no constan en la fuente;
no usa la fecha del commit ni deduce un ID del slug. Estos campos se conservan
en SQLite e índice para completarlos con evidencia durante el flujo editorial.
Una fecha o ID sintácticamente válido no demuestra por sí solo una revisión.
El índice añade `ghost_sha256`, calculado sobre el mismo cuerpo canónico que
`build.py` deja en `build/ghost/`. `verificar_publicacion.py` vuelve a calcularlo
y bloquea una deriva entre fuente, bibliografía y registro. Para comparar ese
cuerpo con el editor de Ghost usa `auditar_pegado_ghost.py`.

Compatibilidad: si falta `estado`, una URL implica `publicado`; sin URL se
interpreta `borrador`. El booleano antiguo `publicado` solo se acepta si coincide
con estado y URL, y debe retirarse al migrar. SQLite conserva esa columna como
valor derivado para consultas existentes. Nunca hay dos autoridades de estado.

Para retirar una ficha, cambia a `borrador`, vacía la URL y regenera: Ghost-ready,
índice, atlas y libro la excluyen; el índice retira sus JSON-LD/XML anteriores.
Esto no retira automáticamente un artículo ya publicado en Ghost ni una edición
archivada. La operación de Ghost requiere su propio flujo editorial.

### Alcance del XML de `build/jats/`

Es un intercambio experimental que conserva metadatos, secciones clínicas,
medios y claves bibliográficas con vocabulario JATS. Las fichas se marcan como
material educativo, no como artículos de investigación. El XML no declara una
DTD, no expande las referencias y no se valida contra las reglas de PMC,
Crossref ni otro repositorio. Nunca lo llames «listo para depósito»: adapta y
valida cada archivo contra el perfil concreto del destino antes de enviarlo.

### Reglas clínicas y de publicación

- **CITAS: solo desde PubMed, verificadas.** Usa `scripts/refs.py`. NUNCA escribas una referencia de memoria ni aceptes una que produjo un LLM sin verificar el PMID. Cualquier cifra clínica (umbral, tasa, fórmula) debe tener una fuente que la diga *exactamente*. Si un LLM "recuerda" una cita, trátala como falsa hasta probar lo contrario en PubMed. Este proyecto ya fue salvado de tres referencias inventadas — no repitas el episodio.
- **Verifica que la fuente diga la cifra.** No basta con que el paper trate el tema. Abre el abstract; si dice 1.2%, tu texto dice 1.2%, no "1-4%". Ajusta el texto a la fuente, nunca al revés.
- **Un DOI que Crossref no resuelve no se publica.** `verificar_citas.py` distingue un 404 (Crossref no conoce ese DOI: verificación fallida, sale con código 1) de un error de red transitorio (timeout, 429, 5xx: reintenta). Si la revista es real y simplemente no deposita en Crossref, decláralo en `refs-sin-crossref.txt` con su razón por escrito; esa exención renuncia a la segunda autoridad, así que confirma el PMID a mano antes de usarla. Lo que no se hace es dejar pasar un 404 en silencio.
- **Verificación incompleta bloquea la integración.** `verificar_citas.py` es
  siempre estricto; `--estricto` se conserva como alias compatible. Código 0
  significa verificación completa o exención declarada de Crossref con PubMed
  correcto; 1 indica entrada inválida o discrepancia; 2, servicio no disponible
  o respuesta inválida. Nunca se acepta 2 como éxito ni se añade una exención
  para resolver un timeout. Hay hasta tres intentos por consulta, con esperas
  de 1 y 2 segundos. Agotados los intentos de Crossref se detiene el banco y se
  informa qué quedó sin consultar; volver a ejecutar cuando se recupere el servicio.
  El job obligatorio de integridad exige también citas correctas en PR, ejecución
  manual y semanal. En push a `main` no repite la red; exige la integridad local.
  El job de citas tiene un límite total de diez minutos.
- **Exenciones acotadas y revisadas.** Requieren una razón no vacía y una clave
  existente o prefijo de registrador DOI (`10.NNNN/`). Solo pueden justificar un
  404 de Crossref, nunca un 400/422, un fallo de red ni un PMID/DOI inconsistente.
  La identidad DOI se compara conservando puntuación; las variantes de título
  son informativas únicamente cuando el DOI coincide en ambas autoridades.
- **Sección de límites obligatoria** ("Dónde NO confiar"). Sin ella, el signo no se publica. Es el firewall clínico.
- **Casos sintéticos declarados.** Los casos docentes del atlas son sintéticos: viñetas ficticias que no corresponden a pacientes reales. Declara `sintetico: true`, `consentimiento: no_aplica` y el aviso visible «Caso sintético con fines docentes». Las imágenes de Commons son ilustraciones independientes, no estudios del paciente ficticio, y conservan sus créditos y licencias. Esto no convierte una imagen de un paciente real en una imagen sintética ni sustituye la verificación de su procedencia. No atribuyas al caso una evolución observada. Si se incorpora un caso real en el futuro, se exige consentimiento obtenido y desidentificación; `composite: true` tampoco equivale a un caso sintético. La revisión clínica sigue siendo obligatoria antes de publicar.

- **Consentimiento antes de publicar un caso real.** El consentimiento clínico para escanear NO es consentimiento para publicar: son dos "sí" distintos. Sin `consentimiento: obtenido`, el caso no se publica. Verifica de-identificación: sin DICOM metadata, sin rostro, sin identificadores, sin señalética institucional.
- **Nada que implique aval del HECAM/IESS.** La plataforma es independiente.
- **Imágenes: SOLO Wikimedia Commons, NUNCA generadas con IA.** La `fuente_url`
  de toda imagen es una página `https://commons.wikimedia.org/wiki/File:…`. No
  se generan, dibujan ni componen imágenes con IA, ni se toman de otro sitio
  aunque parezcan libres. Si Commons no tiene una adecuada, se detiene y se
  pregunta a Alcy. `build.py` bloquea cualquier otro origen; la única excepción
  es histórica (VTI, figura CC BY 4.0 de acceso abierto publicada el
  2026-09-09) y vive en `validacion.IMAGENES_EXENTAS`. Una excepción nueva
  requiere decisión explícita de Alcy.
- **Toda publicación nueva sale en web y por email a los suscriptores.**
  «Publish only» no es la opción del atlas: así salieron todas las
  publicaciones registradas desde #75 hasta #99 (11 suscriptores). La evidencia es `Published and sent`. Si Ghost no
  ofrece el envío, se detiene y se reporta; no se publica solo en web en
  silencio. Actualizar un post ya publicado no reenvía el email.
- **No edites `build/` a mano.** Regenéralo.
- **Casos raros → composite.** Un diagnóstico infrecuente en comunidad pequeña re-identifica. Usa caso representativo y decláralo.

## Ciclo de publicación en Ghost

La skill `ghost` es la lista de ejecución de este ciclo para el rol
publicador: vive en `.claude/skills/ghost/` (Claude Code) y en
`.agents/skills/ghost/` (Codex), con el mismo contenido, que un test obliga a
mantener idéntico. Si la skill y este manual difieren, gana este manual.

Una misma sesión conserva los dos roles del ciclo, pero nunca los mezcla en un
mismo paso ni en un mismo commit:

- **Publicador:** opera Ghost y registra imagen, licencia, URL definitiva,
  DOI de versión y salidas editoriales.
- **Proveedor:** valida la fuente, regenera índice, mapa y metadatos derivados.

La separación es operativa, no personal: cada rol usa su propia rama y su PR
apilado. El cambio de rol ocurre solo después de crear y congelar el PR padre
del publicador. Se trabaja de forma secuencial en el único worktree principal;
no se crea un segundo worktree para simular otra sesión.

### Límite de responsabilidad — obligatorio

Esta sección prevalece sobre las instrucciones generales de creación,
compilación y Git cuando la tarea solicitada sea publicar un artículo.

El publicador puede usar la sesión autorizada de Ghost y, sobre una ficha `.qmd`
**ya creada, revisada y validada durante la fase proveedora**, modificar `url`,
`estado`, `ghost_id`, `numero`, `volumen` y `fecha_publicacion` para registrar
la publicación real, además de `medios` y, en el paso académico, `doi_articulo`;
puede añadir el archivo licenciado a `assets/img/`, ejecutar
`build.py`, verificar el libro con `libro.py` y entregar esos cambios en
una rama/PR de publicación.

No puede crear fichas, modificar el cuerpo editorial, `refs`, PMID, DOI bibliográficos, DOI de la obra o
Crossref, ni ejecutar `indice.py` o modificar `build/index.json`. Tampoco
actualiza el mapa maestro ni purga la caché: esas acciones pertenecen al flujo
separado del **proveedor del índice**.

Si falta la ficha o el cuerpo canónico, o si fallan sus referencias, la fase
publicadora se detiene. La misma sesión vuelve explícitamente a una rama de
proveedor para crear o reparar ese contenido, lo integra y solo después inicia
de nuevo la publicación. `build.py` se permite en la fase publicadora únicamente
después de añadir `medios` o la URL para validar la imagen y su salida
LuaLaTeX; `indice.py` sigue prohibido hasta el cambio de rol.

### 0. Preflight — evitar colisiones

Antes de abrir Ghost:

```bash
python scripts/auditar_pegado_ghost.py \
  --canon build/ghost/<carpeta>/<archivo>.qmd
```

- Busca el título en Ghost entre borradores y publicados. Si ya existe,
  **detente** y abre el artículo existente; nunca crees un segundo post.
- Confirma que el artefacto canónico existe y que su huella es válida. Esta
  auditoría es de lectura; no genera ni reescribe archivos.
- Confirma que la ficha fuente ya existe y no tiene cambios editoriales
  pendientes. Crea una rama de publicación; en ella solo podrán cambiar
  `url`, `estado`, `ghost_id`, `numero`, `volumen`, `fecha_publicacion`,
  `medios`, `assets/img/` y las salidas LuaLaTeX correspondientes.

### 1. Preparar y revisar Ghost

1. Usa exclusivamente `build/ghost/<carpeta>/<archivo>.qmd` como cuerpo. No lo
   regeneres. Antes de tocar Ghost, guarda su huella esperada:

   ```bash
   python scripts/auditar_pegado_ghost.py --canon build/ghost/<carpeta>/<archivo>.qmd
   ```

   **Pegado idempotente (obligatorio).** El cuerpo de Ghost usa Lexical y
   `fill()` sobre un editor no vacío puede **anexar** en lugar de reemplazar.
   Nunca repitas `fill`, `type` o pegar sobre un cuerpo que ya contiene texto.
   Si hay que restaurarlo: enfoca el cuerpo, `Ctrl/Cmd+A`, `Backspace`, confirma
   longitud cero, pega una sola vez y vuelve a leer el texto visible. Si el
   cuerpo ya coincide con el canónico, no lo toques.
2. Selecciona una imagen de **Wikimedia Commons** (nunca generada con IA), verifícala
   con `auditar_medios.py --verificar --id <id>`, guarda una copia auditable en
   `assets/img/` y declárala en `medios` con `destacada: true`, descripción,
   crédito, fuente y URL, licencia y URL de licencia, y `archivo_local`. Esta
   es responsabilidad exclusiva del publicador porque debe ser exactamente la
   misma imagen subida a Ghost. Ejecuta `build.py` y confirma que aparece en
   `build/quarto/libro.tex`; compílalo con `libro.py` cuando el entorno lo permita.
3. En Ghost configura: título, cuerpo, imagen, pie y texto alternativo, tags,
   excerpt, autor y acceso. Meta title/description y tarjetas sociales pueden
   quedar vacíos solo cuando se quiere heredar título, excerpt e imagen, como
   en los artículos anteriores.
   Tags, excerpt, alt y pie **no se componen a mano**: se copian de los campos
   `*_esperado` que imprime `auditar_pegado_ghost.py --canon …`, calculados por
   `build.py` desde la ficha. El pie canónico es «descripción. crédito, vía
   fuente. licencia.», el formato publicado en VExUS.
   El pie también se reemplaza de forma idempotente: selecciona todo su valor,
   bórralo, confirma que quedó vacío e insértalo **una vez**. No encadenes
   `fill()` y `type()`. Si el control colapsado de Ghost mide 0 px, ábrelo desde
   la interfaz antes de escribir; nunca hagas clic por coordenadas porque puede
   insertar el crédito dentro del primer encabezado del cuerpo.
4. Revisa las vistas previas web y email: título, excerpt, imagen, atribución,
   evidencia y enlace al Reto.
   La revisión debe confirmar además que el contador de palabras no aumentó
   aproximadamente al doble y que cada encabezado canónico aparece una vez.
   Ante cualquier edición posterior, repite esta comprobación antes de abrir
   el diálogo de publicación. Para auditar una captura textual del editor:

   ```bash
   python scripts/auditar_pegado_ghost.py \
     --canon build/ghost/<carpeta>/<archivo>.qmd \
     --captura <texto-visible-del-editor.txt> \
     --pie "<pie observado>"
   ```
   Sin `--pie-esperado`, el auditor compara con el pie canónico de la cabecera.
   Debe salir con código 0 antes de publicar: detecta el pie duplicado.
5. Antes de publicar una ficha nueva, comprueba que el banco declare
   `autores` explícitos y que el crédito visible coincida. Si falta la
   autoría, solicita la información antes de publicar.
   Una publicación nueva sale como **«Publish and email»**. Justo antes del
   último botón, confirma explícitamente con el usuario que se publicará en web
   **y** se enviará por email, con el número exacto de suscriptores que muestra
   Ghost.
6. Después de publicar, exige evidencia de Ghost (`Published and sent` en una
   publicación nueva; `Published` solo al actualizar un post existente) y copia
   la URL pública definitiva. Nunca uses la URL
   del editor (`/ghost/#/...`) ni una vista previa (`/p/...`).

### 2. Registrar los artefactos y cerrar la fase publicadora

1. Para una publicación nueva, conserva el JSON exacto de respuesta de Ghost
   Admin API al publicar y ejecuta:

   ```bash
   python scripts/registrar_publicacion.py --id <id> --respuesta <respuesta-admin.json>
   ```

   En una sola escritura atómica registra `estado: publicado`, `url`,
   `ghost_id`, `numero`, `volumen` y `fecha_publicacion`. La fecha es el
   `published_at` exacto de la respuesta, completo, con zona y entre comillas.
   Si falta, falla sin escribir: nunca usa el reloj, el título ni el slug.
   El número es máximo global existente + 1, incluidos números de fichas
   retiradas; no rellena huecos ni reinicia por volumen. El volumen es el año
   de esa fecha menos 2025: 2026 es volumen 1. Una ficha con `numero` previo
   o una colisión bloquean el registro; no se recalcula ni se reintenta con
   otro número. Actualiza desde `main` y serializa las publicaciones entre
   ramas/checkouts; el comando bloquea registros simultáneos del mismo checkout.
   Conserva la designación al retirar una ficha. Actualizar un post existente
   conserva sus campos y no pasa por este asignador de primeras publicaciones.
   En este registro solo se admite además ajustar `medios`.
   Completa la edición académica descrita abajo antes de congelar el padre.
   Registra por separado únicamente el DOI de versión en `doi_articulo`.
2. Ejecuta `build.py` y `libro.py`, y valida que `build/quarto/libro.tex` use exactamente el
   `archivo_local` subido a Ghost y compila LuaLaTeX si está disponible. La
   misma imagen debe poder entrar en el EPUB. **No ejecutes `indice.py` ni
   agregues `build/index.json`: esa regeneración sigue en el PR hijo.**
3. Abre un **PR borrador de publicación** limitado a la ficha existente,
   `assets/img/` y las salidas LuaLaTeX que correspondan. Es normal que el
   check de deriva del índice señale que aún falta la regeneración; no la
   resuelvas desde el rol publicador.
4. Registra en el PR el `id`, la URL definitiva y el nombre de la rama. Cambia
   explícitamente al rol proveedor y crea desde esa rama el PR hijo de
   regeneración. El traspaso no termina con una nota: debe existir ese PR hijo.
5. Devuelve un informe con: `id`, título, URL pública, id de Ghost, estado,
   fecha/hora, audiencia y destinatarios, tags, excerpt, autor, acceso, imagen,
   alt, crédito, fuente, licencia, archivos cambiados y PR.

Esta división evita mezclar autoridades: la fase proveedora crea contenido y
verifica PMID/Crossref; la fase publicadora nunca toca esos campos. El rol
publicador aporta lo que no existe antes de Ghost —URL e imagen finales— y el
rol proveedor lo propaga después a los derivados.

#### Edición académica por ficha nueva

**Alcance.** Aplica este flujo a las próximas publicaciones, una ficha por vez.
No migres el archivo histórico en bloque. Conserva e2, e17, e45 y e65 y el
control e3 en observación durante las cuatro semanas desde el 22 de diciembre
de 2026. Consulta Scholar en modo lectura. No edites esas fichas, sus PDF,
depósitos ni metadatos, ni solicites nuevos rastreos de ellas. El informe
del 18 de enero de 2027 no autoriza cambios posteriores. Evita `--piloto`.

**Orden.** Ghost aporta la URL y fecha reales tras el envío inicial. Registra
primero la designación con el paso 1. Después, el publicador completa A–D
y los pasos a–g de abajo antes del traspaso al proveedor. Confirma el alcance
autorizado para cada escritura externa, incluida la publicación definitiva
en Zenodo y el despliegue en Pages. No repitas una autorización vigente.
Si se interrumpe el proceso, anota ID, URL, versión y último paso comprobado
y reanuda desde ahí. Nunca guardes credenciales en el repositorio o el PR.

**A. Conciliar antes de depositar.** Sustituye `ID` por el identificador del
banco y `N` por el número publicado, sin la letra e. Contrasta el QMD con
Ghost, incluido el texto completo, resumen, decisiones, límites, referencias,
autoría, imagen y licencias. Si difieren clínicamente, devuelve la ficha
al proveedor para revisión antes de distribuirla. Genera una prueba con
`python scripts/articulo.py --id ID` y revisa `build/articulos/eN-ID.pdf`.
El generador exige una ficha publicada con autor explícito, texto
CC BY 4.0 e imagen local acreditada. No anticipes número, URL ni fecha
para adjuntar el PDF al correo inicial.

**B. Zenodo y PDF definitivo.** Busca primero el título, autor, URL y DOI
en registros y borradores. Reanuda el depósito existente si lo hay.
Para un artículo nuevo sin DOI crea un borrador con acceso final público de tipo *Journal
article* y [reserva el DOI](https://help.zenodo.org/docs/deposit/describe-records/reserve-doi/).
Si ya tiene DOI externo, evita duplicarlo y revisa su compatibilidad con
el generador, que admite DOI de Zenodo. Para una revisión de un PDF
publicado usa *New version* en el mismo registro y conserva el historial.

- Coteja título, autores y ORCID verificados, fecha original UTC de Ghost,
  revista, ISSN 3144-7813, volumen, localizador eN, idioma español, resumen,
  palabras clave, versión, URL canónica y licencia. Respeta las licencias
  particulares de los medios. No reutilices el depósito del libro.
- Copia el **DOI de la versión** sin prefijo URL en `doi_articulo` del QMD.
  Distingue el DOI de concepto, `doi` y los DOI de `refs`. El registro
  inicial de Ghost no escribe este campo. Ejecuta de nuevo
  `python scripts/articulo.py --id ID`. Revisa todas las páginas, texto
  extraíble, cita, DOI, créditos y bibliografía. Anota páginas y huella
  con `Get-FileHash build/articulos/eN-ID.pdf -Algorithm SHA256`.
- Sube solo el PDF definitivo y comprueba nombre, tamaño y suma de control
  en el borrador (usa MD5 local si Zenodo muestra MD5). Publica con la
  autorización correspondiente. Una reserva todavía no confirma el registro.

**C. DataCite.** Zenodo registra el DOI al publicar el depósito. Generar
un PDF o alojarlo en Pages por sí solo no lo registra. Abre
`https://doi.org/DOI` y comprueba que resuelve a la versión pública correcta.
Consulta `https://api.datacite.org/dois/DOI` sustituyendo DOI por el valor
completo. Verifica `data.attributes.state` igual a `findable`, título,
creadores, año y URL del registro. Si falta propagación, informa «pendiente»
y vuelve a consultar sin reservar otro DOI. Si hay diferencias, concilia
los metadatos antes de difundir el enlace. [Estados de DataCite](https://support.datacite.org/docs/doi-states).

**D. GitHub Pages.** Genera primero los fragmentos del paso a con
`python scripts/verificar_scholar.py generar --id ID --cotejar-publico`.
Reserva la actualización de Ghost hasta verificar el despliegue. Prepara el despliegue desde la última `origin/gh-pages`
con un índice Git temporal separado del checkout principal. Revisa el diff
antes de subir sin forzar. Conserva `CNAME`, HTTPS, verificación de Google,
`.nojekyll` y las demás fichas. Limita el cambio a los siguientes archivos.

- `eN/eN.pdf`, copia byte por byte del archivo depositado. No recompiles
  entre destinos ni agregues PDF al historial de `main`.
- `eN/index.html`, una página por artículo con título, autores, fecha,
  revista, ISSN, volumen, eN, DOI, resumen completo visible, licencia y
  enlaces HTML a Ghost y al PDF. Usa como canónica la propia página
  `https://atlas.biosemiotics.net/eN/`. Reutiliza el bloque de citas
  generado en el paso a y añade solo aquí
  `<meta name="citation_pdf_url" content="https://atlas.biosemiotics.net/eN/eN.pdf">`.
  [Directrices de Scholar](https://scholar.google.com/intl/en/scholar/inclusion.html).
- Agrega la ficha una sola vez a `index.html` y su URL a `sitemap.xml`.
  Comprueba el despliegue sin sesión, HTTP 200, HTTPS, acceso de rastreadores,
  enlace desde la portada, tipo `application/pdf` y SHA-256 del PDF descargado
  igual al original. Si falla la entrega, corrige Pages antes de enlazarlo.

#### Scholar, Atlas, Search Console y ORCID por ficha nueva

Este flujo empieza después de publicar en Ghost y registrar la designación
en el banco (paso 1). En Ghost Starter se usa el editor de la ficha y sus
ajustes, sin tema propio ni escritura por Admin API. La fuente pública para
el título y la fecha es el h1 y `article:published_time` del artículo.
El `titulo` y el día UTC de `fecha_publicacion` del banco deben coincidir.
Coteja ambos también con la URL canónica. Si hay una discrepancia, detén
el flujo y concilia el banco con el artículo antes de preparar el pegado.

Para cada ficha real, presenta el cambio propuesto y espera la aprobación
explícita de Alcy antes de **cada** modificación en Ghost, cada solicitud
en Search Console y la importación en ORCID. La lectura de HTML y la
generación local solo preparan la revisión.

a. **Post Header.** Usa los fragmentos generados en D para esta versión.
   En **Post Settings → Code Injection → Post Header** pega el primer
   fragmento y guarda con **Update**. Conserva el contenido previo y añade
   o sustituye solo el bloque entre `<!-- citation:start -->` y
   `<!-- citation:end -->`. Si hay marcadores ambiguos, revisa el contenido
   antes de editar. Comprueba los siete campos básicos y el DOI cuando esté registrado.

   | Etiqueta | Valor |
   | --- | --- |
   | `citation_title` | h1 publicado |
   | `citation_author` | Una etiqueta por autor, en orden |
   | `citation_publication_date` | Día UTC en `AAAA/MM/DD` |
   | `citation_journal_title` | biosemiotics — atlas de POCUS para el médico de primer contacto |
   | `citation_issn` | 3144-7813 |
   | `citation_volume` | Año UTC de publicación menos 2025 |
   | `citation_language` | es |
   | `citation_doi` | `doi_articulo` de la versión publicada, si existe |

   **Descarga en Ghost y copia académica en Pages.** Para cada ficha:

   1. En el registro público de Zenodo que resuelve el DOI de versión,
      copia el enlace de descarga del PDF definitivo. La forma habitual es
      `https://zenodo.org/records/{registro}/files/{archivo}?download=1`.
      Usa el nombre real del archivo. No lo deduzcas de eN ni uses el DOI
      de concepto. Verifica sin sesión que devuelve HTTP 200 y bytes PDF
      con el mismo SHA-256 que el original y la copia de Pages. Si falla,
      conserva el enlace vigente e informa la discrepancia.
   2. En Ghost Starter deja al inicio un único enlace «Descargar artículo
      en PDF» a esa descarga de Zenodo con eN y el número real de páginas.
      En Post Footer conserva «PDF académico y DOI · eN» hacia
      `https://atlas.biosemiotics.net/eN/`. El PDF de Scholar y la etiqueta
      `citation_pdf_url` de la página académica siguen en Pages según D.
   3. Para cambiar solo el destino, edita el enlace existente en su sitio.
      Conserva texto, pie de imagen, DOI, etiquetas de cita y código ajeno.
      Guarda con **Update** sin reenviar el boletín. Revisa en el HTML
      público que hay una descarga y un enlace académico, ambos correctos.
      Sigue la URL publicada, incluidos los parámetros añadidos por Ghost,
      y coteja la huella del PDF. Registra ambos destinos en el informe.

b. **Autoría.** Comprueba las etiquetas de autor y el byline visible. Las etiquetas
   salen de `autores` en el orden del banco, en formato `Apellido, Nombre`.
   Declara `nombre`, `apellido` y el `orcid` verificado si existe. Para
   Alcy usa `Torres Guerrero, Alcy Edmundo`. El generador se detiene si
   falta `autores` o la lista está vacía. La auditoría de las fichas
   históricas conserva el aviso y coteja la atribución publicada con
   el autor por defecto. En Starter, los coautores se acreditan también en
   el byline visible. Si necesita cambios, presenta la corrección para aprobación.
c. **Atlas.** Inserta el segundo fragmento en el `<ol>` de la tarjeta HTML
   **Todas las fichas** (`id="fichas-del-seriado"`) de
   [Atlas](https://www.biosemiotics.net/atlas/), en la posición de `numero`.
   La línea contiene un enlace real con la URL canónica y el h1 como texto.
   Guarda con **Update** tras la aprobación de ese cambio.
d. **HTML público.** Ejecuta
   `python scripts/verificar_scholar.py verificar --id ID`. Comprueba el
   único bloque y sus campos esperados, incluido el DOI si consta, el h1 frente a `citation_title` y el
   banco, el día UTC de `article:published_time`, el enlace único y ordenado
   en Atlas y la ausencia de `citation_*` en la portada y las páginas
   estáticas del sitemap. Verifica que Atlas siga accesible desde la portada.
   Omite `--id` para auditar todas las fichas publicadas manualmente o en
   una ejecución programada. CI ejecuta las pruebas offline del formato y
   la validación con HTML simulado. El rastreo público queda fuera de CI.
e. **Search Console.** En la propiedad `https://www.biosemiotics.net/`,
   inspecciona la URL canónica y solicita indexación después de que Alcy
   apruebe la solicitud. Si cambió Atlas, prepara también su solicitud y
   espera aprobación. En la propiedad `https://atlas.biosemiotics.net/`
   inspecciona también la página eN y solicita su indexación autorizada.
   Distingue solicitud aceptada, indexación en Google y aparición en Scholar.
   Usa la sesión de Google ya abierta. Si no hay sesión,
   detente y avisa a Alcy. Hay un cupo diario (referencia operativa de unas
   diez solicitudes). Registra el resultado de cada solicitud. Google
   decide cuándo rastrea e indexa. [Guía de Google](https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl).
f. **ORCID mediante DataCite Commons.** Completa esta comprobación para cada
   ficha nueva antes de congelar el PR padre. Conserva la revista y su ISSN
   3144-7813. DataCite [excluye de ORCID Auto-Update](https://support.datacite.org/docs/orcid-auto-update-not-working)
   los DOI con relación `IsPartOf`, incluso cuando identifica el ISSN.

   1. Genera una referencia de control con
      `python scripts/bibtex_seriado.py --id ID --salida build/biosemiotica-ficha.bib`.
      Coteja la clave `biosemioticaAAAAeN` (año UTC), autoría explícita, título,
      revista con raya U+2014, ISSN, volumen, eN, URL de Ghost y DOI de versión.
      En DataCite confirma el estado `findable`, el ORCID del creador y la
      relación `IsPartOf` con el ISSN. Si hay discrepancias, informa y detén el alta.
   2. En la cuenta ORCID correcta revisa todas las páginas de obras, incluidas
      las privadas y las versiones agrupadas. Compara título, URL canónica y
      DOI actual y anteriores, sin distinguir mayúsculas ni prefijos de
      resolución. Si existe, conserva la obra y registra su fuente. Si solo
      coincide el DOI de concepto, hay una coincidencia parcial o no puedes
      revisar la cuenta completa, aclara la duda antes de añadir nada.
      Commons puede ofrecer el botón de alta para una obra de otra fuente.
   3. Solo si falta y con aprobación vigente de Alcy, abre el DOI de versión
      en [DataCite Commons](https://commons.datacite.org/). Comprueba la cuenta,
      el título y el DOI. Espera el estado de vinculación y usa una sola vez
      [Add to ORCID Record](https://support.datacite.org/docs/orcid-claiming).
      Se requiere *Link Works to ORCID* en DataCite Profiles. Si ya figura
      vinculada, pasa a verificar. Ante un error o demora, vuelve a consultar
      ORCID antes de reintentar. No importes además el BibTeX.
   4. Recarga ORCID. Verifica una sola obra, DOI de versión, título, autor,
      fecha, tipo, fuente y visibilidad sin cambiar la privacidad. Informa
      si ORCID muestra Zenodo u omite revista, volumen, eN o ISSN. Conserva
      los metadatos originales y evita duplicar la obra para completar campos.
      Registra en el informe el DOI y el resultado (existente, añadida y
      verificada o pendiente con motivo). Al reanudar, repite la búsqueda.
g. **Informe.** Adjunta URL y versión de Zenodo, DOI, estado DataCite,
   enlaces de Pages y Ghost, páginas y SHA-256, commit del despliegue,
   resultado de ORCID y Search Console por URL. Indica pendientes.
   Registra una línea por paso (A–D y a–g), con el resultado
   observado, las aprobaciones pendientes y el aviso de autor por defecto
   cuando corresponda.

**Identidad y alcance.** Conserva el título del sitio y el ISSN 3144-7813.
Este flujo se hace sin GitHub Release ni tags. El webhook de Zenodo está
desactivado deliberadamente. `citation_firstpage` para el e-locator queda
para la fase 2. Google Scholar decide la indexación. Cuando Scholar proponga
artículos, Alcy revisa el correo y los aprueba en su perfil
(`user=UuP3GoQAAAAJ`). No añadas artículos al perfil por tu cuenta.

Comprobaciones locales del código de este flujo:

```bash
python -m unittest discover -s tests
python -m ruff check --target-version py39 scripts/verificar_scholar.py scripts/bibtex_seriado.py tests/test_verificar_scholar.py tests/test_bibtex_seriado.py
python -m mypy --strict --follow-imports=silent scripts/verificar_scholar.py scripts/bibtex_seriado.py tests/test_verificar_scholar.py tests/test_bibtex_seriado.py
```

### 3. Traspaso atómico del índice — obligatorio

Para que el buscador nunca quede mostrando «(sin publicar)» después de que el
artículo ya está vivo, los dos PR se apilan:

1. El PR padre del publicador contiene URL, `medios`, `doi_articulo`, imagen y LuaLaTeX, pero
   no `build/index.json`; permanece en borrador.
2. La misma sesión, ahora declarada en rol proveedor, crea una rama desde la
   rama del publicador, ejecuta
   `indice.py`, actualiza índice, mapa y metadatos globales, y abre un **PR hijo
   de regeneración cuya base es la rama del publicador**, no `main`.
   Antes de regenerar, compara la rama padre con `origin/main`. Si el padre se
   quedó atrás, fusiona `origin/main` en la rama hija con un **merge real, no
   squash**; verifica que sobrevivan tanto la URL/imagen del padre como los
   datos vigentes del banco y solo entonces ejecuta `indice.py`. Antes de
   commitear el hijo debe pasar `python scripts/verificar_publicacion.py` para
   la entidad publicada.
   La regeneración se hace después de congelar **todos** los campos del padre:
   tanto `url` como `medios` alimentan `build/index.json`. Si el publicador
   corrige una atribución, licencia o `fuente_url` después de crear o fusionar
   el hijo, ese hijo queda obsoleto y debe regenerarse otra vez antes de cerrar
   el padre.
3. Cuando la CI del PR hijo pasa, el rol proveedor lo fusiona en la rama del
   publicador. El PR padre incorpora así el índice regenerado sin mezclar los
   commits ni los límites de cada fase.
4. Se vuelve a ejecutar la CI del PR padre. Solo entonces se marca listo y se
   fusiona a `main`.

5. El flujo de publicación no está completo hasta regenerar y verificar las
   **ocho salidas** posteriores a Ghost:

   ```bash
   python scripts/build.py
   python scripts/indice.py
   python scripts/epub.py --salida build/atlas.epub --solo-publicados
   python scripts/libro.py --salida build/libro.pdf --solo-publicados
   python scripts/paquete_latex.py --salida build/biosemiotics-latex.zip
   python scripts/verificar_publicacion.py --id <id> --url <url> \
     --verificar-derivados --epub build/atlas.epub
   ```

   La verificación de derivados va **al final**: comprueba
   `build/quarto/libro.tex`, que solo existe una vez renderizado el PDF.

   Las salidas son `index.json`, `atlas-inject.html`, `jsonld/`, el XML
   experimental de `jats/`,
   el proyecto Quarto `build/quarto/` (con `libro.tex` dentro), `libro.pdf`,
   `atlas.epub` y el paquete `biosemiotics-latex.zip`. Se versionan
   **dos**: `build/index.json` y `build/atlas-inject.html` —ambos los escribe
   `indice.py` y CI comprueba la deriva de los dos—; las demás se regeneran. La verificación
   compara la URL en los cuatro derivados web/metadatos y exige que cada
   imagen publicada sea la declarada en `archivo_local`, tanto en LaTeX como
   dentro del contenedor EPUB. El ZIP debe conservar `libro.tex`,
   `refs.bib` y las imágenes del proyecto para recompilar sin depender del
   checkout original. El workflow `epub.yml` reproduce este contrato en cada PR
   que toca contenido, imágenes o generadores y vuelve a generarlo
   automáticamente al fusionarse en `main`; no requiere una ejecución manual.

Antes de fusionar el padre, su CI debe mostrar en verde **todas** las variantes
del job de integridad (Python 3.9 y 3.13) y el job de citas. El piso 3.9 no es
solo documentación: evita fusionar sintaxis que funcione en CI moderna pero no
en el runtime local compartido.

Esta secuencia mantiene un único dueño de `build/index.json` en cada fase,
evita conflictos de responsabilidad y reduce a **cero** la ventana visible de
desincronización en `main`. La misma sesión debe completar ambos PR; no puede
declarar terminado el flujo únicamente porque Ghost ya publicó.

## Fase proveedora — separada de la fase publicadora

Lo que sigue documenta el rol proveedor del índice. La misma sesión solo queda
autorizada a ejercerlo después de congelar el PR padre y crear una rama hija;
no autoriza al rol publicador activo a ejecutar `indice.py` ni a tocar
`build/index.json`. En la fase proveedora, `build.py` NO regenera
`index.json` — eso lo hace `indice.py`. Si el proveedor modifica un `.qmd`, debe
correr ambos scripts antes de commitear para no servir entradas obsoletas.
Cuando recibe un PR de publicación, el proveedor crea el PR hijo de
regeneración descrito arriba y lo fusiona sobre la rama del publicador antes de
que el PR padre llegue a `main`.

**Verifica antes de commitear.** Después de `indice.py`, confirma que la ficha quedó como esperas:
```bash
python -c "import json; d=json.load(open('build/index.json',encoding='utf-8'))['fichas']; print([f['url'] for f in d if f['id']=='<id>'])"
```
El contador `⚠ N sin url` es solo informativo: puede quedarse igual si otra
rama añade simultáneamente una ficha sin publicar. La autoridad es
`verificar_publicacion.py`, que compara la entidad concreta con el índice.

**Distinción crítica de URLs.** Hay dos clases y NO son lo mismo:

- **URLs de artículos** (campo `url` de cada `.qmd`, y las del JSON-LD) → `www.biosemiotics.net`.
- **URL del índice** que consume el buscador → **siempre desde GitHub, JAMÁS desde `biosemiotics.net`.** El `index.json` vive en el repositorio, no en el sitio. Apuntar el buscador al dominio lo rompe.

**El índice se pide con dos fuentes, primario y respaldo** (`var IDX` e `IDX2` en atlas-inject.html):

| | URL | Caché |
|---|---|---|
| **Primario** | `raw.githubusercontent.com/alcyedmundo281/biosemiotics/main/build/index.json` | 5 min |
| **Respaldo** | `cdn.jsdelivr.net/gh/alcyedmundo281/biosemiotics@main/build/index.json` | 12 h |

Las dos sirven **el mismo archivo del mismo repositorio**. El buscador pide la primaria con `cache: 'no-cache'` y solo cae a la segunda si falla (rate-limit de GitHub, corte).

**Por qué este diseño, y no solo jsDelivr:** jsDelivr cachea las rutas de RAMA (`@main`) durante 12 horas (`s-maxage=43200`). Purgar no siempre basta, y está comprobado que **ni `@latest` ni un `?v=<timestamp>` la esquivan** —jsDelivr ignora los query strings, y `@latest` resuelve al último *tag*, que congelaría el atlas en el release en vez de seguir a `main`. El resultado era publicar un signo y que el atlas siguiera diciendo "(sin publicar)" medio día. Por eso raw va primero: se actualiza en 5 minutos.

Las dos URLs (primaria raw, respaldo jsDelivr) son **constantes fijas en `indice.py`** (`URL_PRIMARIA` / `URL_RESPALDO`); NO se pasan por argumento. El comando es `python scripts/indice.py .` a secas —si le pasas una URL, falla con `unrecognized arguments` en vez de ignorarla en silencio. `indice.py` imprime las dos al terminar; verifícalas ahí. Si algún día hay que reconfigurarlas, será una bandera explícita, no un positional.

**Cuándo hay que repegar `atlas-inject.html` en Ghost:** solo si cambia la estructura del buscador (diseño, facetas, lógica de fetch). Para publicar contenido NO hace falta —basta el ciclo de arriba.

**Pie global e identidad del seriado:** `artefactos/ghost-pie.html` es la
fuente del bloque pegado manualmente en **Ghost → Settings → Code injection
→ Site footer**. Incluye el pie visible y el JSON-LD estático `Periodical`
con ISSN. Ghost sirve esa copia guardada: fusionar un PR o ejecutar
`indice.py` **no la actualiza**. Si cambia el archivo, hay que repegar el
bloque completo una sola vez y guardar, igual que con `atlas-inject.html`
y `reto.html` cuando cambian sus fuentes. Después se verifica el HTML crudo
público: una sola copia de `Periodical`, `issn` igual a `3144-7813` y `name`
exactamente «biosemiotics — atlas de POCUS para el médico de primer contacto»
(inicial minúscula y raya U+2014). `tests/test_seriado.py` comprueba que esta
fuente y el nodo generado por `indice.py` conservan la misma identidad.
Las fichas JSON-LD de `build/jsonld/` tampoco se instalan automáticamente en
Ghost; regenerarlas no sustituye los bloques nativos `Article` del sitio.

**El Reto sigue la misma regla.** La página `/reto/` de Ghost ejecuta pegado el
script de `artefactos/reto.html`; si ese archivo cambia, hay que repegarlo.
`verificar_publicacion.py --id <id> --comprobar-web` recorre artículo → Reto
enfocado → índice público y avisa si la página del Reto quedó con otra versión
o si el índice aún no trae la ficha. La lógica del Reto la prueba
`tests/test_reto.py`, que ejecuta ese mismo script en Node.

## Flujo del proveedor: ramas y Pull Requests

**`main` está protegida: no se le hace push directo.** Todo cambio entra por un Pull Request que la CI debe aprobar antes de fusionar. Los dos roles se representan con ramas y PR distintos, aunque los ejecute la misma sesión.

El ciclo, para cualquier cambio:

```bash
git switch -c <rama-descriptiva>        # p. ej. signo-neumotorax, fix-url-ecogenicidad
# ...editas .qmd, corres build.py + indice.py, commiteas...
git push -u origin <rama-descriptiva>
gh pr create --fill                     # abre el PR
# espera a que la CI pase (gh pr checks --watch)
gh pr merge --merge --delete-branch     # merge real; nunca squash
git switch main                          # abandona la rama ya fusionada
git pull --ff-only                       # trae el merge commit de GitHub
git fetch --prune                        # elimina referencias origin/* ya borradas
gh pr list --state open                  # confirma que no quedan PR pendientes
git branch -vv                           # detecta ramas locales cuyo remoto está gone
git worktree list                        # no borres ramas ocupadas por un worktree
git status -sb                           # main debe coincidir con origin/main
```

**Los PR hacia `main` se fusionan con merge real, nunca con squash.** Así los
commits revisados de la rama quedan como ancestros de `main`; después de
actualizar el repositorio, Git no los presenta como trabajo pendiente ni obliga
a reconciliar una historia equivalente con SHA distintos. La misma regla rige
los PR hijo apilados. No termines el flujo desde la rama de trabajo: vuelve
siempre a `main`, actualiza, poda y verifica. Una rama todavía asociada a un
worktree no se borra a ciegas; primero identifica ese worktree y conserva
cualquier cambio que no pertenezca al PR.

Reglas:
- **Una rama por unidad de trabajo** (un signo, un arreglo). PRs chicos se revisan y se fusionan sin fricción.
- **No fusiones con la CI en rojo.** El job *Integridad* es obligatorio: si falla, algo real está mal (índice sin regenerar, arista rota, caso sin consentimiento).
- **Trabajo concurrente excepcional:** cada unidad permanece en su rama. Si dos ramas tocan lo mismo, la que fusiona segundo actualiza desde `main` y resuelve en su rama —nunca en `main`. Y **nunca fusiones contenido con citas sin re-verificar** que sobrevivieron intactas (`python scripts/verificar_citas.py`).

## Higiene de Git

Después de cada tarea significativa: `git add`, `git commit` con mensaje claro. Es el punto de restauración. Con un agente editando de forma autónoma, commitear seguido no es opcional — es la red de seguridad. El `push` va a **tu rama**, no a `main` (ver arriba).

### Worktree único y ramas por rol

El flujo normal usa exclusivamente el worktree principal. Publicador y
proveedor se separan mediante ramas/PR apilados y cambios secuenciales de rama,
no mediante worktrees adicionales. Antes y después de cada tarea se ejecuta
`git worktree list`: cualquier worktree extra debe identificarse y retirarse
solo con autorización explícita, después de comprobar que no contiene cambios
sin guardar. Nunca se usa `--force` ni se borra manualmente su directorio. Las
ramas remotas ya fusionadas sí puede eliminarlas quien fusiona el PR.

## Lo que NO debes hacer

- No reescribir arquitectura que ya funciona "para mejorarla" sin que Alcy lo pida.
- No saltar de oleada en el mapa maestro por iniciativa propia.
- No publicar, borrar, ni hacer push destructivo sin confirmación.
- No completar contenido clínico "de tu conocimiento general" — este atlas se apoya en fuentes verificadas y en el criterio de un médico, no en lo que un modelo recuerda.

## El norte

Cada cifra verificada. Cada signo con sus límites. El orden por oleada mantiene vivo el mensaje del proyecto: *empezar POCUS es más fácil de lo que te dijeron.* La arquitectura ya está hecha; tu trabajo es hacerla crecer sin degradar su rigor.


**Garantía de integración del seriado.** `python scripts/verificar_numeracion.py`
exige que los números de todas las fichas publicadas, sin separar por volumen,
sean únicos y exactamente 1..N, sin huecos. CI lo ejecuta tanto sobre el merge
de prueba de cada PR como en cada push a `main`, dentro de la matriz cuyo
agregador «Integridad del banco e índice» es obligatorio. La protección de
`main` exige además actualizar la base (`strict: true`): si otra rama publicó
el mismo número, la rama pendiente debe actualizarse y volver a pasar el
control combinado antes de fusionarse. No se corrige un conflicto recalculando
una designación ya publicada.
