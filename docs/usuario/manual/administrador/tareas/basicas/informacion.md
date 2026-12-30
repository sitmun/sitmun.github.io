---
description: "Tareas básicas de información en SITMUN 3: consultar los elementos del mapa (GetFeatureInfo, coordenadas, ventanas emergentes)."
---

# Información

Tareas básicas para consultar la información de los elementos del mapa.

## Clic (Click) { #click }

- Control API SITNA: `sitna.click`

!!! info "En preparación"
    Este apartado todavía no está documentado.

## Coordenadas (Coordinates) { #coordinates-display }

- Control API SITNA: `sitna.coordinates`

!!! info "En preparación"
    Este apartado todavía no está documentado.

## Información de entidad (Feature Info) { #feature-info }

Permite obtener información mediante las capacidades de GetFeatureInfo (GFI) de las capas visualizadas en el mapa.

- Control API SITNA: `sitna.featureInfo`

La pestaña de opciones de la tarea (ver [Parámetros][admin-basicas-parametros]) tiene **Activo al inicio** (el control responde a los clics en el mapa en cuanto se abre), **Mantener resaltado** (las entidades encontradas siguen resaltadas al cerrar los resultados), **Compartir resultados** y **Elevación** (los resultados muestran la elevación del punto consultado, con los mismos valores que **Elevación** en [Dibujar, Medir y Modificar](herramientas.md#draw-measure-and-modify)).

Además de tener esta tarea básica asignada a los roles y territorios correspondientes, para poder visualizar la información GFI es necesario realizar previamente los siguientes pasos.

**Paso 1: activar la visualización de datos alfanuméricos de la capa**

En la [capa][admin-capas] en la que se quiere mostrar información GFI se activa la opción *La capa o capas del servicio pueden ser consultadas para la recuperación de información alfanumérica*.

![Opción de consulta de información alfanumérica de la capa](../../img/basicas-feature-info-capa.webp){ loading=lazy }

**Paso 2: activar la visualización de información en el árbol**

En el menú de [árboles][admin-arboles] se localiza el nodo de la capa para la que se quiere mostrar la información GFI y, entre sus opciones de visualización, se activa **Consultable (GetFeatureInfo)**.

![Opción Consultable del nodo del árbol](../../img/basicas-feature-info-arbol.webp){ loading=lazy }

Si el nodo no es consultable, el visor no consulta la capa aunque la opción del paso 1 esté activa. En el visor, el usuario también puede desactivar la consulta de una capa desde **Capas**.

Una vez configuradas la capa y el árbol, al hacer clic sobre un elemento de la capa en cuestión, se visualizará la información GetFeatureInfo (GFI) del elemento o de los elementos seleccionados.

![Información GFI de un elemento en el visor](../../img/basicas-feature-info-resultado.webp){ loading=lazy }

## Información avanzada (More Info Advanced) { #more-info-advanced }

Esta tarea permite utilizar las funcionalidades de More Info Advanced (MIA), que permiten ampliar la información mostrada de un elemento seleccionado, más allá de la proporcionada por GetFeatureInfo (GFI), incorporando, por ejemplo, información procedente de otras fuentes de datos.

Para definir un More Info Advanced (MIA), además de asignar a esta tarea los permisos correspondientes para los roles y territorios adecuados, será necesario configurar el MIA tal como se indica en el apartado [Tarea de más información avanzada](../mas-informacion-avanzada.md).

- Control API SITNA: `sitna.moreInfoAdvanced`

## Información múltiple de entidades (Multi Feature Info) { #multi-feature-info }

Permite seleccionar varias entidades a la vez, con un punto, una línea o un polígono, y obtener su información. La selección con un punto consulta las capas WMS con GetFeatureInfo; la selección con una línea o un polígono necesita que el servidor de la capa WMS la publique también como WFS.

- Control API SITNA: `sitna.multiFeatureInfo`

La pestaña de opciones de la tarea tiene las mismas opciones que [Información de entidad](#feature-info) y **Modos de selección**: **Por punto**, **Por línea** y **Por recinto**, cada uno **Sin definir**, **Sí** o **No**. Un modo sin definir se ofrece, como en el valor por defecto del visor.

## Ventana emergente (Popup) { #popup }

!!! info "En preparación"
    Este apartado todavía no está documentado.
