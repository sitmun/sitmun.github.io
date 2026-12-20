---
description: "Tareas básicas de herramientas en SITMUN 3: dibujar, medir, descargar, imprimir, compartir y buscar."
---

# Herramientas

Tareas básicas con herramientas de trabajo sobre el mapa: dibujar, medir, descargar, imprimir, compartir y buscar.

## Atribución (Attribution) { #attribution }

- Control API SITNA: `sitna.attribution`

!!! info "En preparación"
    Este apartado todavía no está documentado.

## Descarga (Download) { #download }

Permite descargar información de las capas de SITMUN. La descarga puede realizarse como una imagen del mapa que se está consultando o como una capa vectorial en el formato deseado (GML, GeoJSON, KML, SHP, GeoPackage o DXF).

Para poder descargar la capa en formato vectorial, el servicio que proporciona la capa debe estar configurado para permitir las descargas.

- Control API SITNA: `sitna.download`

![Herramienta de descarga del visor](../../img/basicas-download.webp){ loading=lazy }

## Dibujar, Medir y Modificar (Draw, Measure and Modify) { #draw-measure-and-modify }

Permite utilizar las siguientes herramientas:

- Dibujar elementos en el mapa (puntos, líneas o polígonos) y modificarlos posteriormente.
- Medir distancias o áreas.

<!-- separa las dos listas -->

- Control API SITNA: `sitna.drawMeasureModify`

La pestaña de opciones de la tarea tiene **Elevación**: **Valor por defecto del visor**, **Desactivada**, **Ajustes de SITNA** o **Personalizada**. **Personalizada** tiene **Resolución (m)** o **Número de puntos** y la tabla **Servicios de elevación** (IDENA, IGN España e IGN Francia, cada uno con una dirección `https` opcional): para cada punto, el visor se queda con el valor del primer servicio de la tabla que responde. Las filas se reordenan arrastrándolas. Los puntos dibujados muestran la elevación del mapa y las líneas, un perfil de elevación.

![Herramienta de dibujo y medición del visor](../../img/basicas-draw-measure.webp){ loading=lazy }

## Indicador de carga (Loading Indicator) { #loading-indicator }

!!! info "En preparación"
    Este apartado todavía no está documentado.

## Medir (Measure) { #measure }

Se trata de una herramienta de medición sencilla que permite medir distancias o áreas. Para tareas de medición más complejas existe la herramienta [Draw, Measure and Modify](#draw-measure-and-modify), con más opciones.

- Control API SITNA: `sitna.measure`

La pestaña de opciones de la tarea tiene **Elevación**, como [Dibujar, Medir y Modificar](#draw-measure-and-modify).

![Herramienta de medición del visor](../../img/basicas-measure.webp){ loading=lazy }

## Creador de mapas sin conexión (Offline Map Maker) { #offline-map-maker }

Permite crear, del lado del cliente, mapas que estarán disponibles sin conexión.

!!! warning "Desactivada en el visor 1.3.0"
    El visor de la versión 1.3.0 desactiva este control en su configuración (`disabledControls` de
    `app-config.json`), así que la tarea no aparece en el visor aunque se asigne a una aplicación.

- Control API SITNA: `sitna.offlineMapMaker`

## Imprimir mapa (Print Map) { #print-map }

Permite configurar la impresión de un mapa. Se pueden seleccionar parámetros básicos como la orientación y el tamaño, e incrustar un código QR que permite visualizar el mapa impreso.

- Control API SITNA: `sitna.printMap`

La pestaña de opciones de la tarea (ver [Parámetros][admin-basicas-parametros]) tiene:

- **Id del elemento**: id del elemento de la página donde SITNA crea el control.
- **Logotipo**: la imagen impresa en la hoja: **Por defecto del visor**, **Logotipo de la aplicación** (el de la aplicación que abre el visor; si no tiene, el del visor), **URL de la imagen** (una URL http(s) o una ruta relativa al visor) o **Sin logotipo**.
- **Página de leyenda**, **Orientación**: **Vertical** u **Horizontal**. La página se imprime cuando una capa visible tiene leyenda.

![Cuadro de diálogo de impresión](../../img/basicas-print-dialogo.webp){ loading=lazy }

Mediante este cuadro de diálogo se configura la impresión y se activa la vista siguiente, donde se acaba de situar el mapa deseado e imprimir cuando sea correcto.

![Vista previa de impresión con código QR](../../img/basicas-print-vista.webp){ loading=lazy }

## Buscar (Search) { #search }

Permite visualizar la función de búsqueda general en el mapa: el usuario escribe en el cuadro y elige una de las sugerencias, que el mapa dibuja y centra.

- Control API SITNA: `sitna.search`

La pestaña de opciones de la tarea (ver [Parámetros][admin-basicas-parametros]) tiene:

- **Texto de ejemplo**, **Instrucciones** y **Mínimo de caracteres** (los caracteres escritos antes de buscar; vacío, 3).
- **Buscar coordenadas**: unas coordenadas escritas llevan el mapa a ese punto.
- **Buscar en España con IGN CartoCiudad**: municipios, núcleos de población, calles, direcciones, topónimos y códigos postales de España, en un único grupo. A CartoCiudad solo se envían el texto escrito y el identificador del resultado elegido.
- **Tipos de búsqueda**: una tabla con un estado por tipo, **Sin definir** (lo que hace el visor por defecto), **No** o **Sí**. Con **Añadir tipo de búsqueda propio** se añaden tipos propios, que necesitan un **Patrón**.

Una tarea sin tipos de búsqueda guardados busca coordenadas y busca en España con CartoCiudad. Los tipos de IDENA (Navarra) quedan desactivados salvo que la tarea los configure.

**Sí** abre un diálogo para elegir una **Capa WFS**, es decir, una capa de un servicio WFS registrado. El diálogo carga sus campos y en cada uno se marca **Palabra 1** a **Palabra 3** (dónde se buscan la primera, segunda y tercera palabras escritas), **Mostrar** (lo que muestra la sugerencia) y **Clave** (lo que identifica la entidad). También se configuran el **Texto de la sugerencia**, la **Cabecera de la lista**, el **Color de la cabecera** y los **Estilos**, y **Otros ajustes** guarda en JSON el resto de ajustes de SITNA. Sirve también un WFS INSPIRE, como el de topónimos del IGN, cuyos campos se nombran por su ruta.

- Si el servicio de la capa pasa por el proxy, el visor busca a través del proxy, y un tipo que el proxy rechazaría al usuario no se le envía. Si la capa tiene filas en [Información de la feature][admin-capas], el diálogo solo ofrece los campos con **Mostrar**.
- Si el servicio de la capa está bloqueado, o el perfil del usuario no incluye la capa, el visor no usa ese tipo.
- La columna **Comprobación** de la tabla dice si el tipo llega al mapa (**Enviado al mapa**) o no (**Omitido**), con el motivo por el que el proxy lo rechazaría, por ejemplo una fila `FILTER` fijada que impide el filtro del cliente. El diálogo muestra la misma comprobación, el rol y el territorio con los que se ha hecho, que se cambian con **Cambiar**, y en cuántos pares de rol y territorio de la tarea un rol llega a la capa.
- Un tipo guardado con su nombre de la 1.2, como `placename`, aparece con la marca «Nombre 1.2: placename» y el botón **Usar el nombre actual**, que lo guarda con el nombre actual.

La columna **Comprobación** de la tabla dice si el visor recibe cada tipo con una capa: **Enviado al mapa**, **Omitido** con el motivo debajo (por ejemplo, una fila `FILTER` fija en la capa) o **Sin comprobar** (la tarea aún no está guardada, la capa no existe o no es de un servicio WFS). Se comprueba como uno de los roles de la tarea en uno de los territorios donde está disponible, con los ajustes sin guardar, y se vuelve a comprobar tras cada cambio. El diálogo muestra la misma comprobación: el motivo con la petición rechazada, «Comprobado como *rol* en *territorio*» con **Cambiar** para elegir otro rol y territorio de la tarea, en cuántos pares de rol y territorio de la tarea llega la capa, y **Comprobar de nuevo**. Los motivos están en inglés. Un tipo omitido se puede guardar igualmente.

Si el proxy deniega o rechaza una búsqueda, la lista de resultados dice «No tiene permiso para hacer esta búsqueda.» o «No se ha podido hacer esta búsqueda.» en lugar de no mostrar resultados.

![Buscador del visor](../../img/basicas-search.webp){ width="464" loading=lazy }

## Compartir (Share) { #share }

La opción Share permite compartir un determinado mapa (entendiendo mapa como un conjunto de capas seleccionado y visible a una determinada escala).

Se ofrecen varias formas de compartir el mapa: enlace, código HTML para insertarlo en otra web, correo electrónico, código QR, redes sociales y marcadores. Para obtener una imagen del mapa se usa la tarea **Descarga**.

Un enlace creado en la vista 3D abre el mapa en 3D, con la misma cámara; uno creado en la vista plana lo abre en 2D.

- Control API SITNA: `sitna.share`

![Herramienta Compartir del visor](../../img/basicas-share.webp){ loading=lazy }

## Consulta WFS (WFS Query) { #wfs-query }

Permite consultar por atributos una capa WFS cargada en el mapa y ver las entidades encontradas en una tabla.

- Control API SITNA: `sitna.WFSQuery`

La pestaña de opciones de la tarea tiene **Elevación en descargas**, con los mismos valores que **Elevación** en [Dibujar, Medir y Modificar](#draw-measure-and-modify): las descargas de los resultados ofrecen añadir elevaciones. El valor por defecto del visor no las ofrece.

Si la capa tiene filas en la pestaña [Información de la feature][admin-capas], la consulta ofrece solo los campos con **Mostrar**, con su etiqueta, y la tabla de resultados muestra solo esos campos, con la etiqueta como encabezado. Las columnas de números y fechas se alinean según su tipo.

## Edición WFS (WFSEdit) { #wfsedit }

Permite añadir, modificar y borrar entidades de una capa WFS cargada en el mapa, con sus atributos, y guardar los cambios en el servicio.

- Control API SITNA: `sitna.WFSEdit`

La tarea no elige capa. La lista de capas de la herramienta muestra solo las capas cargadas que el usuario puede editar, las que le llegan con acceso de **Lectura y escritura** (ver [Permisos sobre las capas][admin-permisos-capas-acceso]). Las demás capas no aparecen en la lista.

Al dibujar una entidad se abre su formulario de atributos. Si la capa tiene filas en la pestaña [Información de la feature][admin-capas], el formulario muestra los campos con **Mostrar** o **Editar**, en su orden y con su etiqueta, y un campo sin **Editar** es de solo lectura. Al sincronizar los cambios, el visor los envía al servicio. Si el servicio usa el proxy, el proxy comprueba el acceso y los campos (ver [Capas][admin-capas]), y el servicio necesita **Permitir Transaction** y una fila `NAMESPACES` con el prefijo de sus capas (ver [Peticiones a través del proxy][admin-servicios-peticiones-proxy]); si no, solo la lista de la herramienta limita qué capas se editan, y el servicio aplica su propio control de acceso.

En la tarea se pueden configurar **Elevación en descargas** (con los mismos valores que **Elevación** en [Dibujar, Medir y Modificar](#draw-measure-and-modify)), **Resaltar cambios**, **Mostrar entidades originales** y **Ajuste a vértices**.

En una entidad nueva, el formulario no muestra los campos de solo lectura, porque todavía no tienen valor; al modificar una entidad existente se muestran con su valor. En una capa sin filas en [Información de la feature][admin-capas], el formulario, tanto de una entidad nueva como de una existente, muestra cada campo del esquema del servicio una vez, con su nombre sin prefijo, y no ofrece propiedades GML como `gml:boundedBy`. Ningún campo se puede quitar de una entidad.
