---
name: ghost
description: "Publica o actualiza un artículo del atlas biosemiotics en Ghost (www.biosemiotics.net) mediante el navegador. Úsala siempre que la tarea toque Ghost — \"publica X en Ghost\", \"sube el artículo\", \"pon la imagen destacada\", \"pega el cuerpo en Ghost\", \"configura tags/excerpt/pie\", \"envía a los suscriptores\", \"obtén el ghost_id\", \"revisa el post en Ghost\" — y también en inglés (\"publish on Ghost\", \"Ghost admin\", \"featured image\"). Contiene las tres compuertas que se incumplían una y otra vez: imagen solo de Wikimedia Commons (nunca generada con IA), pie pegado una sola vez y publicación con envío por email a los suscriptores."
---

# Publicar en Ghost — biosemiotics

`CLAUDE.md` es la autoridad: esta skill es su lista de ejecución para el rol
**publicador**. Si algo aquí contradice a `CLAUDE.md`, gana `CLAUDE.md`. Lee sus
secciones «Ciclo de publicación en Ghost» y «Traspaso atómico del índice» antes
de empezar; no se repiten aquí.

## Las tres compuertas — no se negocian

Estos tres errores ya ocurrieron varias veces. Cada compuerta tiene una
comprobación que la cierra; sin esa comprobación en verde, no avances.

### 1. Imagen: SOLO Wikimedia Commons. NUNCA generada con IA.

- La imagen destacada sale de una página `https://commons.wikimedia.org/wiki/File:…`.
  No generes imágenes con ninguna herramienta de IA, no las dibujes, no las
  compongas, y no las tomes de otro sitio aunque parezcan libres.
- Si no encuentras en Commons una imagen adecuada con licencia compatible,
  **detente y pregúntale a Alcy**. No la sustituyas por una generada.
- Descarga el archivo desde Commons —el original o una miniatura que sirva
  Commons si el original es muy pesado; nunca lo reescales tú—, guárdalo en
  `assets/img/` y decláralo en `medios` con `tipo: imagen`, `destacada: true`,
  `id: "wikimedia:<título exacto del archivo en Commons>"`, `descripcion`,
  `credito`, `fuente` (`Wikimedia Commons`), `fuente_url` (la página `File:`),
  `licencia_img`, `licencia_url` y `archivo_local`.
- Describe solo lo que se ve de verdad en la imagen: amplíala antes de afirmar
  un control, un valor o una estructura. La descripción es también el alt y el
  inicio del pie.
- **Comprobación:** `python scripts/auditar_medios.py --verificar --id <id>`
  debe salir con código 0: resuelve la imagen contra la API de Commons (por
  SHA-1 si es el original, por el título del `id` si es una miniatura) y exige
  que coincida con `fuente_url`. Luego `python scripts/build.py`, que **falla**
  si la `fuente_url` no es una página `File:` de Commons. No se arregla con una
  exención: las exenciones son solo históricas y las decide Alcy.

### 2. Pie de la imagen: el canónico, pegado UNA sola vez.

- No compongas el pie ni el alt a mano. Sácalos del canónico:

  ```bash
  python scripts/auditar_pegado_ghost.py --canon build/ghost/<carpeta>/<archivo>.qmd
  ```

  Copia `pie_esperado` y `alt_esperado` tal cual. El pie tiene el formato
  «descripción. crédito, vía fuente. licencia.».
- Pégalo de forma idempotente: abre el campo de pie desde la interfaz (nunca
  hagas clic por coordenadas: puede caer dentro del primer encabezado del
  cuerpo), selecciona todo, borra, **confirma que quedó vacío**, inserta una
  vez. No encadenes `fill()` y `type()`: así se duplicaba.
- **Comprobación:** lee el pie visible en Ghost y pásalo al auditor. Debe salir
  con código 0:

  ```bash
  python scripts/auditar_pegado_ghost.py --canon build/ghost/<carpeta>/<archivo>.qmd \
    --pie "<pie observado en Ghost>"
  ```

  Si reporta «duplicada» o «no coincide», vuelve a vaciar el campo y repite.
  Haz lo mismo con el cuerpo usando `--captura` (ver `CLAUDE.md` §1.4).

### 3. Publicación: web **y email a los suscriptores**.

- Toda publicación **nueva** sale como «Publish and email» / «Publicar y enviar
  por email» a los suscriptores. «Publish only» / solo web **no** es la opción
  del atlas. (Actualizar un post ya publicado no reenvía email; eso es normal.)
- En el diálogo de publicación, lee el **número exacto** de destinatarios que
  muestra Ghost. Justo antes del último botón, díselo al usuario y pide su
  confirmación: «Publicaré en web y enviaré por email a N suscriptores.
  ¿Confirmas?». Publicar requiere ese sí explícito.
- Si Ghost no ofrece el envío por email (newsletter desactivada, 0
  destinatarios), **detente y repórtalo**: no publiques solo en web en silencio.
- **Comprobación:** después de publicar, Ghost debe mostrar
  `Published and sent` (no solo `Published`). Registra ese estado y el número
  de destinatarios en el informe y en el PR.

## Flujo

### 0. Antes de abrir Ghost

1. `git status` limpio y `git worktree list` con un solo worktree. Crea la rama
   de publicación desde `main`.
2. La ficha ya existe, está `revisado` y validada en la fase proveedora. Si
   falta la ficha o el cuerpo canónico, o fallan sus referencias, detente
   (`CLAUDE.md`, «Límite de responsabilidad»).
3. Compuerta 1 (imagen) y `python scripts/build.py` en verde.
4. `python scripts/auditar_pegado_ghost.py --canon build/ghost/<carpeta>/<archivo>.qmd`:
   anota la huella y todos los campos `*_esperado`.

### 1. En Ghost

Usa el navegador donde ya está abierta la sesión de Ghost del usuario
(normalmente Claude in Chrome). Si aparece `/ghost/#/signin`, **detente**: nunca
introduzcas credenciales ni resuelvas 2FA.

1. **Busca duplicados primero:** busca el título entre borradores y publicados.
   Si ya existe, ábrelo; nunca crees un segundo post.
2. **Título:** el `title` del canónico.
3. **Cuerpo:** el de `build/ghost/<carpeta>/<archivo>.qmd`, sin la cabecera,
   pegado una sola vez. Si el editor ya tiene texto: `Ctrl/Cmd+A`, `Backspace`,
   confirma longitud cero y pega una vez. Si ya coincide con el canónico, no lo
   toques. No regeneres el canónico.
4. **Ajustes del post** (panel lateral):
   - **Slug:** no lo edites. Ghost lo genera del título y así se hizo en todos
     los artículos; nunca lo adivines ni lo cambies por el `id` de la ficha.
   - **Tags:** `tags_esperado`, en ese orden.
   - **Excerpt:** `excerpt_esperado` (ya recortado al límite de 300 caracteres
     de Ghost). No pegues el abstract completo.
   - **Autor:** Alcy Edmundo Torres Guerrero. **Acceso:** público.
   - **Imagen destacada:** sube `imagen_esperado` con la carga de archivos de
     la herramienta del navegador sobre el `<input type="file">`; no abras el
     diálogo nativo del sistema. Alt: `alt_esperado`. Pie: compuerta 2.
   - Meta title/description y tarjetas sociales: vacíos, para heredar título,
     excerpt e imagen como en los artículos anteriores.
5. **Vistas previas web y email:** título, excerpt, imagen, atribución,
   evidencia y enlace al Reto. El contador de palabras no debe haber aumentado
   al doble y cada encabezado canónico aparece una vez. Tras cualquier edición,
   repite esta revisión.
6. **Publicar:** compuerta 3.

### 2. Después de publicar

1. Para una publicación **nueva**, conserva la respuesta JSON exacta de Ghost
   Admin API al publicar (`posts` con un post `status: published`, `id`, `url`
   y `published_at`). No deduzcas la fecha de la interfaz ni del reloj local.
   Si falta `published_at`, detente: no adivines ni publiques otra ficha.
2. Registra todos los metadatos juntos mediante:

   ```bash
   python scripts/registrar_publicacion.py --id <id-banco> --respuesta <respuesta-admin.json>
   ```

   La ficha debe estar `revisado`. El comando escribe atómicamente `estado`,
   `url`, `ghost_id`, `numero`, `volumen` y `fecha_publicacion`; conserva los
   demás bytes. Asigna máximo global del banco + 1, sin rellenar huecos ni
   reiniciar por volumen. Volumen = año de `published_at` − 2025 (2026 → 1).
   Conserva el timestamp exacto entre comillas, como cadena YAML.
   Falla si falta fecha, ya existe `numero` en la ficha, hay colisión o cambia
   el banco durante el registro. Nunca reintentes calculando otro número para
   ocultar un conflicto. El bloqueo serializa registros de este checkout;
   no publiques simultáneamente desde ramas o checkouts distintos. Actualiza
   desde `main` antes de cada publicación nueva y conserva las designaciones
   incluso al retirar una ficha: no se reutilizan números.
   Al actualizar un post existente, conserva su designación; este comando es
   solo para la primera publicación. El asignador conserva cuerpo, `refs`,
   PMID y DOI. Registra después el DOI de artículo en el paso 3.
3. Completa la edición académica de la sección siguiente antes de congelar el PR.
4. `python scripts/build.py` y `python scripts/libro.py --salida build/libro.pdf --solo-publicados`.
   **No** ejecutes `indice.py` ni toques `build/index.json` en este rol.
5. Abre el **PR padre en borrador** y luego cambia al rol proveedor para el PR
   hijo de regeneración, según `CLAUDE.md` §2–3.

### Edición académica de la ficha nueva

Sigue «Edición académica por ficha nueva» y «Scholar, Atlas, Search Console
y ORCID» de `CLAUDE.md`. Usa solo el ID publicado. Durante el experimento
deja e2, e17, e45, e65 y e3 (control) en modo lectura, sin reindexar ni
usar `--piloto`. Comprueba las autorizaciones externas y reanuda desde el
último paso verificado si ya hay un depósito o despliegue.

- [ ] Contrasta el QMD completo con Ghost. Genera la prueba mediante
  `python scripts/articulo.py --id ID`. Devuelve discrepancias editoriales
  al proveedor.
- [ ] Busca duplicados en Zenodo. Coteja autoría, ORCID, revista, fecha,
  eN, licencia y resumen. Reserva el DOI de versión en el borrador.
  Para corregir un PDF publicado usa *New version* del mismo registro.
- [ ] Escribe solo `doi_articulo` en el QMD para este paso. Regenera con
  el mismo comando, revisa el PDF y registra páginas y SHA-256. Sube el
  definitivo, coteja la huella y publica el depósito autorizado.
- [ ] Verifica el destino en doi.org y los metadatos y estado `findable`
  en DataCite. Si está pendiente, consérvalo como pendiente sin duplicar.
- [ ] Genera los fragmentos de citas y Atlas con
  `python scripts/verificar_scholar.py generar --id ID --cotejar-publico`.
  Publica los mismos bytes en `gh-pages` junto con la página eN, su
  enlace en portada y el sitemap. Comprueba HTTPS, HTTP 200, SHA-256,
  resumen, `citation_doi` y `citation_pdf_url` en el Atlas académico.
- [ ] En Ghost usa los fragmentos verificados.
  Enlaza «Descargar artículo en PDF» al archivo real del registro de
  versión de Zenodo con `?download=1`. Incluye eN y las páginas. Conserva
  «PDF académico y DOI» en el pie hacia la página eN del Atlas y deja
  `citation_pdf_url` en Pages apuntando a la copia del mismo dominio.
  Para fichas nuevas actualiza también la cabecera y «Todas las fichas».
  Si solo cambia la descarga, edita únicamente su URL. Usa **Update** sin
  otro correo. Comprueba ambos enlaces únicos y el SHA-256 de la descarga
  pública frente a Pages y al PDF depositado. Verifica además con
  `python scripts/verificar_scholar.py verificar --id ID`.
- [ ] Solicita la indexación autorizada de las URL de Ghost y Pages en
  sus propiedades de Search Console. Comprueba Scholar por separado.
- [ ] Sigue el paso f de `CLAUDE.md`. Genera el BibTeX de control con
  `python scripts/bibtex_seriado.py --id ID --salida build/biosemiotica-ficha.bib`.
  Confirma el DOI de versión `findable`, el ORCID y el ISSN 3144-7813
  en `IsPartOf`. Conserva esa relación aunque impida la carga automática.
- [ ] Busca por DOI, título y URL en toda la cuenta ORCID. Si falta la obra
  y hay autorización, usa **Add to ORCID Record** en DataCite Commons
  una sola vez. Si hay dudas, detente. No dupliques el alta con BibTeX.
  Verifica la obra en ORCID y registra fuente, visibilidad y discrepancias.
- [ ] Retoma los pasos 4 y 5 de «Después de publicar». El proveedor
  regenera el índice en el PR hijo una vez congelado el DOI del padre.

## Informe final

Incluye versión, DOI, URL de Zenodo, resultado de DataCite, enlaces HTML y
PDF de Pages, páginas, SHA-256, commit de despliegue, comprobaciones de
Ghost, Search Console y ORCID y cualquier paso pendiente.

`id`, título, URL pública, `ghost_id`, estado de Ghost (`Published and sent`),
fecha/hora, **audiencia y número de destinatarios del email**, tags, excerpt,
autor, acceso, imagen (`archivo_local` y `fuente_url` de Commons), alt, pie
(con la salida en verde de `auditar_pegado_ghost.py --pie`), crédito, fuente,
licencia, archivos cambiados y PR.

## Nunca

- Generar, dibujar o componer imágenes con IA, ni usar imágenes que no vengan de Commons.
- Escribir el pie o el alt a mano, o pegarlos dos veces.
- Publicar solo en web una publicación nueva.
- Inventar o editar el slug, o usar URLs del editor o de vista previa como `url`.
- Repetir `fill`/`type`/pegar sobre un campo que ya contiene texto.
- Introducir credenciales, o publicar sin el sí explícito del usuario.


**Garantía de integración del seriado.** `python scripts/verificar_numeracion.py`
exige que los números de todas las fichas publicadas, sin separar por volumen,
sean únicos y exactamente 1..N, sin huecos. CI lo ejecuta tanto sobre el merge
de prueba de cada PR como en cada push a `main`, dentro de la matriz cuyo
agregador «Integridad del banco e índice» es obligatorio. La protección de
`main` exige además actualizar la base (`strict: true`): si otra rama publicó
el mismo número, la rama pendiente debe actualizarse y volver a pasar el
control combinado antes de fusionarse. No se corrige un conflicto recalculando
una designación ya publicada.
