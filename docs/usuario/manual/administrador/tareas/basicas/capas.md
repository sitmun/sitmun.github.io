---
description: "Tareas básicas de capas en SITMUN 3: selector de mapa base, catálogo, gestor de capas, leyenda y carga de datos."
---

# Tareas de capas

Tareas básicas para elegir el mapa de fondo y gestionar las capas del mapa.

## Selector de mapa base (Basemap Selector) { #basemap-selector }

Permite seleccionar el mapa de fondo que se desea utilizar entre los disponibles. «Selector de mapa base» es el nombre de la tarea; en el visor se llama selector de mapas de fondo.

Este control únicamente permite seleccionar entre los mapas de fondo disponibles. Cómo configurar una capa para que actúe como mapa de fondo se explica en el apartado [Capas de fondo][admin-capas-de-fondo].

- Control API SITNA: `sitna.basemapSelector`

![Selector de mapas de fondo del visor](../../img/basicas-basemap-selector.webp){ loading=lazy }

## Cargador de datos (Data Loader) { #data-loader }

Permite añadir capas externas a SITMUN mediante la URL de un servicio de datos geográficos proporcionado por el usuario.

La pestaña de opciones de la tarea (ver [Parámetros][admin-basicas-parametros]) tiene:

- **Arrastrar y soltar archivos**: los usuarios pueden soltar archivos en el mapa, además de abrirlos desde el diálogo.
- **Servicios WMS sugeridos**: una fila por sugerencia, con el **Nombre mostrado**, un **Servicio WMS** elegido entre los servicios de SITMUN y un **Nombre del grupo** opcional. El visor las muestra en «Añadir mapas», en este orden, con las del mismo grupo juntas; las filas se reordenan arrastrándolas. Los usuarios pueden seguir escribiendo cualquier dirección WMS.

El visor no recibe un servicio con proxy ni uno bloqueado: el buscador los lista aparte y elegirlos muestra un aviso. Las sugerencias guardadas como direcciones escritas tampoco se envían y aparecen como no enviadas.

- Control API SITNA: `sitna.dataLoader`

![Opción Añadir mapas del visor](../../img/basicas-data-loader.webp){ loading=lazy }

## Catálogo de capas (Layer Catalog) { #layer-catalog }

Permite visualizar el catálogo de capas disponibles en el [árbol de capas][admin-arboles].

- Control API SITNA: `sitna.layerCatalog`

![Catálogo de capas disponibles del visor](../../img/basicas-layer-catalog.webp){ loading=lazy }

## Leyenda (Legend) { #legend }

Permite visualizar la leyenda de las capas cargadas. La leyenda que se muestra se reconfigura con las capas cargadas y visibles. Si, por ejemplo, una capa está cargada pero aún no es visible porque no está dentro del rango de escalas de visualización, la leyenda de esa capa no se mostrará. Lo que muestra cada capa depende de su **Tipo de leyenda** en [Capas][admin-capas] y del [estilo][admin-capas-estilos] que se pide al servidor.

- Control API SITNA: `sitna.legend`

![Leyenda del visor](../../img/basicas-legend.webp){ loading=lazy }

*Captura de una versión anterior de SITMUN.*

## Gestor de capas de trabajo (Work Layer Manager) { #work-layer-manager }

Permite gestionar las capas activadas: quitarlas, ocultarlas, cambiar el orden, la transparencia, etc.

- Control API SITNA: `sitna.workLayerManager`

![Gestor de capas cargadas del visor](../../img/basicas-work-layer-manager.webp){ loading=lazy }
