---
description: "Tareas básicas de navegación en SITMUN 3: zoom, pantalla completa, vista 3D, escala y mapa de situación."
---

# Navegación y vista

Tareas básicas para moverse por el mapa y cambiar cómo se ve.

## Vista 3D (3D View) { #3d-view }

Permite cambiar de una visualización 2D a una visualización 3D, siempre que el mapa de fondo disponga de la configuración necesaria para permitir la representación tridimensional de la cartografía.

- Control API SITNA: `sitna.threed`

La pestaña de opciones de la tarea (ver [Parámetros][admin-basicas-parametros]) tiene:

- **Capa del mapa base 3D**: una capa WMS o WMTS registrada que la vista 3D dibuja en lugar de un mapa base que no puede dibujar en EPSG:4326. El formulario avisa si el servicio de la capa no declara EPSG:4326 o no declara proyecciones. La capa solo llega a los usuarios cuyos roles la alcanzan en su territorio.
- **Terreno**: el servidor de elevaciones de la vista 3D (la carpeta que contiene el `layer.json` de un terreno de Cesium), con su **Atribución**, que el visor muestra en la línea de atribución del mapa. Sin terreno, la vista 3D usa el terreno nacional del IGN (`qm-mdt.idee.es`).
- **Terrenos alternativos**: terrenos de malla cuantizada a los que la vista 3D pregunta, en ese orden, donde el terreno no tiene datos. Sin ninguno, no pregunta a otro servidor.
- **Escenas**: conjuntos 3D Tiles, como edificios o nubes de puntos, con su **Título**, **Dirección** y **Desplazamiento de altura (m)**. Con alguna, la vista 3D añade al final del panel de capas el panel de escenas, donde el usuario las activa.

Los terrenos alternativos y las escenas se reordenan arrastrándolos. Si la capa del mapa base 3D se borra, la tarea muestra su nombre con un aviso y se puede guardar igualmente.

![Botón 3D del visor](../../img/basicas-3d.webp){ loading=lazy }

## Pantalla completa (Full Screen) { #full-screen }

Permite activar la visualización en pantalla completa.

- Control API SITNA: `sitna.fullScreen`

![Botón de pantalla completa del visor](../../img/basicas-full-screen.webp){ loading=lazy }

## Geolocalización (Geolocation) { #geolocation }

!!! info "En preparación"
    Este apartado todavía no está documentado.

## Barra de navegación (Navigation Bar) { #navigation-bar }

Son los elementos que permiten realizar las operaciones de acercar y alejar, así como volver a la escala original.

Con esta tarea, la barra de herramientas de la izquierda tiene, bajo el botón de inicio, los botones **Vista anterior** y
**Vista siguiente**, que llevan el mapa a la extensión vista antes o después, como en SITMUN 2. Cada movimiento del mapa
se guarda cuando se detiene, hasta 50; un movimiento nuevo después de **Vista anterior** vacía **Vista siguiente**.
Los dos botones van con el botón de inicio: si los parámetros de la tarea lo quitan (`home` a `false`), tampoco aparecen.

- Control API SITNA: `sitna.navBar`

![Barra de navegación del visor](../../img/basicas-navigation-bar.webp){ loading=lazy }

## Mapa de situación (Overview Map) { #overview-map }

Permite visualizar el mapa de situación. Se ubica en el icono inferior derecho.

- Control API SITNA: `sitna.overviewMap`

La pestaña de opciones de la tarea (ver [Parámetros][admin-basicas-parametros]) tiene **Capa del mapa de situación**, una capa WMS o WMTS registrada que dibuja el mapa de situación. La capa solo llega a los usuarios cuyos roles la alcanzan en su territorio. Sin capa, o si la capa se borra, el mapa de situación usa la primera capa del grupo elegido en **Mapa de situación** de la aplicación y, si no hay grupo, la primera capa del primer mapa de fondo.

![Mapa de situación del visor](../../img/basicas-overview-map.webp){ loading=lazy }

## Escala (Scale) { #scale }

Permite visualizar la escala del mapa. Se muestra en la parte inferior derecha.

- Control API SITNA: `sitna.scale`

![Escala numérica del visor](../../img/basicas-scale.webp){ loading=lazy }

## Barra de escala (Scale Bar) { #scale-bar }

Permite visualizar la escala en formato de barra. Se muestra en la esquina inferior derecha del mapa. Si la aplicación tiene también la escala o el selector de escala, los controles se apilan en esa esquina y la barra queda encima.

- Control API SITNA: `sitna.scaleBar`

![Barra de escala del visor](../../img/basicas-scale-bar.webp){ loading=lazy }

## Selector de escala (Scale Selector) { #scale-selector }

!!! info "En preparación"
    Este apartado todavía no está documentado.

## Vista de calle (Street View) { #street-view }

Permite visualizar la información de Street View de un determinado punto del mapa. Se activa arrastrando el icono hasta el mapa y se vinculará con el punto de Street View más cercano.

Es necesario disponer de una clave (*key*) de Google Maps para que esta herramienta funcione correctamente; de lo contrario, las imágenes de Street View se mostrarán con un efecto de negativo fotográfico. La clave se indica en **Clave de Google Maps**, en la pestaña de opciones de la tarea (ver [Parámetros][admin-basicas-parametros]). Cada usuario del visor la recibe, por eso conviene restringirla a la dirección del visor en Google Cloud. La pestaña también tiene **Ancho del mapa junto a Street View** y **Alto del mapa junto a Street View**, longitudes CSS como `320px` o `30vh` (vacío, `25vh`).

- Control API SITNA: `sitna.streetView`
