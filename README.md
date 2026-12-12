# Asociación Gremial de Tecnología del Eje Cafetero

Sitio web de trabajo para la estructuración jurídica, el acta de constitución, los estatutos, el reglamento interno y la puesta en marcha de una asociación sin ánimo de lucro del sector tecnológico en el Eje Cafetero colombiano.

## Contenido

- Diagnóstico del acta y la guía originales, redactadas para una S.A.S.
- Marco jurídico colombiano aplicable a una entidad sin ánimo de lucro.
- Modelo de acta de constitución de la asociación.
- Estatutos con 47 artículos.
- Reglamento interno con 16 artículos.
- Estructura de gobierno con junta directiva provisional.
- Ruta de puesta en marcha por fases.
- Checklist interactivo de 41 requisitos.
- Visor de PDF integrado con PDF.js para el acta, los estatutos, el reglamento y el documento completo.
- Menú de navegación flotante que se despliega desde un botón circular.
- Manual de marca Tecnología Eje Cafetero con símbolo, colorimetría, tipografía, componentes UI, aplicaciones, voz y descargas.
- Ejemplos de merchandising sobre productos: polo, pocillo, lapicero, termo, toalla, gorra y carné, con fichas de producción.
- Capa infográfica: portada editorial, secciones numeradas, mapa del documento, línea de tiempo, placas de imagen y cifras clave.
- Paneles con marco dorado achaflanado, placa hexagonal de título, portada con medallón y mapa 3D del Eje Cafetero con relieve real (DEM) generado en Blender.
- Riesgos, reglas de oro y requisitos por objetivo.
- Plantillas, anexos y preguntas frecuentes.

## Archivos

- `index.html`: contenido y estructura del sitio.
- `styles.css`: base funcional (layout, componentes y visor PDF).
- `infographic.css`: capa visual infográfica; se carga después de `styles.css`.
- `goldframe.css`: sistema de paneles con marco dorado de esquinas en inglete (SVG con `border-image`), placa hexagonal de título con alas diagonales y portada con medallón.
- `app.js`: pestañas, acordeones, búsqueda, checklist persistente, copiado y visor PDF.
- `assets/`: fondo de página y PDF.js.
- `assets/map/`: mapa 3D del Eje Cafetero, campo de trazas del panel, franjas fotográficas de la portada y renders en PNG/WebP.
- `tools/build-dem.py`: descarga el modelo digital de elevación y genera `tools/dem-eje-cafetero.png`.
- `tools/dem-eje-cafetero.png`: DEM normalizado del Eje Cafetero (2.400 × 2.400) usado como altura del terreno.
- `tools/mapa-3d.py`: script de Blender 5.3 que construye el terreno 3D, el material y los bordes dorados.
- `tools/colombia-departamentos.geojson`: geometría pública de los departamentos usada para el mapa.
- `assets/pdf/`: acta, estatutos, reglamento y documento completo en PDF.
- `brand.html`, `brand.css`, `brand.js`: manual de marca de Tecnología Eje Cafetero.
- `assets/brand/`: símbolo, lockups horizontal e inverso, favicons, imagen Open Graph, banner y tokens de marca (`tecnologia-eje-tokens.css` / `.json`).
- `assets/brand/merch/`: simulaciones de producto para la sección de merchandising (polo, pocillo, lapicero, termo, toalla, gorra, carné y conjunto de dotación).

## Cómo abrirlo

Abra `index.html` en un navegador moderno. No requiere servidor ni dependencias. El diseño es oscuro por decisión de arte: la portada funciona como un medallón sobre fondo verde profundo y los contenidos se organizan en paneles con marco dorado achaflanado y placa de título centrada en el borde superior.

Para leer los documentos, use los botones **Ver PDF**. El visor integrado permite cambiar de página, ampliar, ajustar al ancho, descargar el archivo o abrirlo en una pestaña.

Para consultar la identidad de marca, use el botón **Marca** del encabezado, el enlace **Marca** del menú flotante o la tarjeta **Manual de marca** en Anexos. El manual incluye descargas de lockups, símbolo, favicons, banner, imagen Open Graph y tokens CSS/JSON.

## Mapa 3D

El mapa de la visión general es un terreno real de Caldas, Risaralda y Quindío: la geometría departamental define el contorno y un **modelo digital de elevación** define el relieve (nevados incluidos). Se genera con **Blender 5.3**.

1. Descargar el DEM y construir la rejilla de alturas (necesita conexión; usa teselas públicas Terrarium de AWS Open Data y las cachea en `tools/.dem-cache/`):

```bash
python tools/build-dem.py
```

2. Renderizar el mapa:

```bash
blender -b -P tools/mapa-3d.py
```

El script arma una malla regular de 760 × 760 celdas recortada con el polígono de los tres departamentos, le aplica la altura del DEM, y crea los bordes dorados siguiendo el relieve. El material del terreno combina altura (valle, cafetal, bosque, páramo, roca, nieve), pendiente y ruido, con micro relieve en el bump. Alrededor del medallón dibuja el anillo con marcas y arcos, y un **fan-out de circuito impreso**: filas de pads pegadas al aro, pistas finas a 45°, vías, buses de potencia y componentes SMD, todo en oro. El script hace **dos renders**: `mapa-eje-cafetero.png` (medallón, encuadre 2.4) y `trazas-panel.png` (campo de trazas, encuadre 4.8) que la página coloca detrás del medallón para que el circuito cubra todo el panel. Alrededor del medallón se superpone `assets/map/marco-floral.webp`, un marco ornamental dorado con fondo y centro recortados que gira lento y lleva destellos que recorren el aro; ambos efectos se desactivan con `prefers-reduced-motion`. Es un recurso licenciado para el proyecto: si se reemplaza, debe tener una licencia equivalente. El medallón ocupa el 70 % del encuadre (`MED` en el script) para dejar sitio a las trazas. Guarda `assets/map/mapa-eje-cafetero.png` con fondo transparente; la versión que usa la página es `assets/map/mapa-eje-cafetero.webp` (exportar con el mismo encuadre).

Si se cambia el encuadre, hay que actualizar los porcentajes de las etiquetas de los departamentos y los puntos de las líneas guía en `index.html`; el render imprime los valores (`LABELS`) al terminar.

## Identidad visual

La marca **Tecnología Eje Cafetero** se construye con cuatro materiales del territorio y del oficio: engranaje de plata (industria), grano de café (territorio), cinta verde (crecimiento) y circuito dorado (tecnología). Paleta base:

- Oro Eje `#D9A62E` / Oro Profundo `#8A6114`
- Verde Cafetal `#127A34` / Verde Profundo `#0A5A26`
- Tinta `#0E1210` y Papel `#F7F5F0`

La tipografía es de sistema (Segoe UI para texto y titulares, Georgia para citas editoriales), de modo que no haya costos de licencia ni dependencias de red.

## Aviso legal

Este sitio es un documento de trabajo y una guía de estructuración. No sustituye la revisión de un abogado con experiencia en entidades sin ánimo de lucro ni la de un contador público matriculado. Antes de firmar, registrar o entregar documentos a terceros, valide el paquete con profesionales y con la Cámara de Comercio de Armenia y del Quindío.

## Créditos

El visor PDF utiliza PDF.js de Mozilla, distribuido bajo licencia Apache 2.0. La licencia está en `assets/pdfjs/LICENSE`. La geometría de los departamentos proviene de un GeoJSON público de Colombia incluido en `tools/`; verifique su licencia antes de redistribuirlo por fuera de este proyecto.

## Privacidad

No se incluyen en este repositorio el acta original en Word, la guía en PDF ni las capturas de WhatsApp, porque contienen información de terceros y posibles datos personales. Si se necesitan como anexos, deben revisarse y autorizarse antes de publicarse.
