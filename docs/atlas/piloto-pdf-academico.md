# PDF académico individual

Desde la raíz del repositorio, con Python 3.9+, Quarto, LuaLaTeX y pdftotext disponibles, ejecutar en PowerShell

```powershell
. ./activar-entorno.ps1
python scripts/articulo.py --piloto
python scripts/articulo.py --id signo-lineas-b
```

La primera orden de Python genera e2, e3, e17, e45 y e65. La segunda ilustra la selección individual. Revisar los PDF de build/articulos antes de distribuirlos. Se regeneran desde el QMD y assets/articulo.tex. No se versionan. El piloto admite fichas publicadas con autor explícito, texto CC BY 4.0 y una imagen local acreditada. Verificar visualmente cortes, créditos, referencias y coincidencia con la edición web.

## Prueba en Ghost Starter

1. Registrar la situación inicial de cada título en Scholar. Mantener e3 sin cambios en la web como control.
2. Con autorización, probar e65 en un borrador de Ghost. Insertar una [tarjeta File](https://ghost.org/help/cards/) desde el menú + y seleccionar el PDF. Tratar el archivo como público desde la carga. El [plan Starter](https://ghost.org/pricing/) admite 5 MB por archivo.
3. Copiar el enlace real de la vista previa. Abrirlo sin sesión y comprobar HTTP 200, application/pdf, contenido, acceso de rastreadores y estabilidad de la URL. No deducir la ruta del nombre local.
4. Conservar el HTML completo. Las [directrices de Scholar](https://scholar.google.com/intl/en/scholar/inclusion.html) permiten texto completo HTML. Para asociar el PDF mediante citation_pdf_url verificar que la URL absoluta esté en el mismo subdirectorio que la ficha. Si Ghost usa otra ruta, dejar la tarjeta como descarga sin esa etiqueta.
5. Tras aprobación editorial, actualizar las fichas de intervención sin reenviar el boletín. Registrar fecha, URL y cambios. Revisar periódicamente por título exacto y comprobar si Scholar agrupa versiones. Este seguimiento exploratorio no identifica por sí solo una causa de indexación.
