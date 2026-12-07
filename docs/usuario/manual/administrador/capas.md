---
description: "Capas en el administrador de SITMUN 3: alta de capas de un servicio y sus opciones de visualización, consulta y permisos."
---

# Capas { #admin-capas }

Las capas provienen de los servicios que se hayan definido previamente.

Cuando las capas se han cargado automáticamente desde la configuración del [servicio](servicios.md#capas), ya aparecen disponibles en la lista de capas, desde donde se pueden editar.

![Lista de capas](img/capas-lista.webp){ loading=lazy }

Se puede crear una capa nueva manualmente. Eso ofrece la posibilidad de configurarla como se desee o de unir varias capas en una sola.

![Formulario de nueva capa](img/capas-formulario.webp){ loading=lazy }

Es indispensable indicar como parámetros mínimos:

- **Nombre**: nombre identificativo del elemento.
- **Servicio**: servicio del que proviene.
- **Capa o capas del servicio utilizadas**: nombre de una o varias capas separadas por comas. Es importante tener en cuenta que el nombre o código de la capa debe estar escrito exactamente igual que como viene en el servicio.

Complementariamente, se pueden detallar otros parámetros para definir su comportamiento:

- **Escala mínima y máxima** de visualización.
- **Transparencia**.
- Acceso a los **metadatos**.
- **Orden**: orden de dibujo de la capa en el mapa.
- **Tipo de leyenda**: cómo obtiene el visor la leyenda de la capa.
- **URL del dataset de la capa**: enlace opcional al conjunto de datos de la capa; se muestra en la ventana de información de la capa.
- **Capa disponible para su uso por parte de los clientes**: activarla para que esté abierta al acceso. Si se deja desactivada, la capa estará en estado oculto.

La pestaña **Información de la feature** define los campos que muestra el visor al consultar un elemento de la capa.

## Estilos { #admin-capas-estilos }

La pestaña **Estilos** lista los estilos de la capa con su **Nombre**, **Estilo por defecto**, **Título** y **Descripción**. El título y la descripción se traducen con el símbolo de traducciones, como los demás textos (ver [Multiidioma](index.md#multiidioma)). Al registrar una capa WMS desde su [servicio](servicios.md#capas), la tabla se rellena con los estilos que anuncia el servicio.

En una capa WMS, el visor envía en GetMap el nombre del estilo marcado como **Estilo por defecto** como parámetro `STYLES`, una vez por cada nombre de **Capa o capas del servicio utilizadas**. Sin estilo por defecto, `STYLES` va vacío. WMS 1.3.0 lo admite y significa «el estilo por defecto de cada capa», pero algunos servidores lo rechazan y la capa no se dibuja; por ejemplo, el WMS de topografía del AMB (ArcGIS Server) responde `StylesNotDefined`. Un nodo del árbol puede pedir otro estilo de la capa con su campo [Estilo](arboles.md#admin-arboles-estilo).

En un servicio con proxy, una fila `STYLES` en la pestaña **Parámetros de servicio** de la capa, o en los parámetros del servicio, sustituye a ese valor. En las capas WMTS y WFS la pestaña no tiene efecto. El visor no recibe los títulos, las descripciones ni los demás estilos.

No se puede borrar un estilo que usa un nodo de árbol: el administrador lo impide y nombra el estilo. Antes se cambia el **Estilo** de esos nodos.

Si una capa WMS no se dibuja en el visor, la respuesta de su petición GetMap (en la pestaña de red de las herramientas del navegador) indica la causa. `StylesNotDefined` significa que el servidor exige un estilo, y `StyleNotDefined`, que no conoce el que se le ha enviado. Los estilos de cada capa están en el GetCapabilities del servicio, en `<Style><Name>` (en el WMS del AMB, `default`). Se añade ese estilo en la pestaña **Estilos**, o se elige uno de los que ya hay, y se marca **Estilo por defecto**: SITMUN lo repite una vez por cada nombre de capa. Con `StyleNotDefined` se revisa también el **Estilo** de los nodos de árbol de esa capa. Una fila `STYLES` en **Parámetros de servicio** (solo con proxy) queda como último recurso: hay que escribir un estilo por cada nombre de capa y sustituye a lo indicado en esta pestaña.

## Acceso

Dar acceso a las capas requiere atribuirles permisos (roles) y asignarles los territorios en los que las capas se encuentran disponibles.

Los permisos de las capas van asociados a los grupos de permisos que se generan en [Permisos sobre las capas](permisos-capas.md).
