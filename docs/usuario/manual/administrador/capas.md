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
- **Capa o capas del servicio utilizadas**: nombre de una o varias capas separadas por comas. Es importante tener en cuenta que el nombre o código de la capa debe estar escrito exactamente igual que como viene en el servicio. En una capa WMS, el administrador avisa bajo el campo de los nombres que el GetCapabilities del servicio no publica, porque el visor no los dibujará: dibuja los demás nombres de la capa y muestra un aviso con los que faltan. El aviso del administrador no impide guardar, y si el servicio no responde no se muestra ningún aviso.

![Aviso de un nombre de capa que el servicio no publica](img/capas-nombre-no-publicado.webp){ loading=lazy }

Complementariamente, se pueden detallar otros parámetros para definir su comportamiento:

- **Escala mínima y máxima** de visualización.
- **Transparencia**.
- Acceso a los **metadatos**.
- **Orden**: orden de dibujo de la capa en el mapa.
- **Tipo de leyenda**: cómo obtiene el visor la leyenda de la capa.
- **URL del dataset de la capa**: enlace opcional al conjunto de datos de la capa; se muestra en la ventana de información de la capa.
- **Capa disponible para su uso por parte de los clientes**: activarla para que esté abierta al acceso. Si se deja desactivada, la capa estará en estado oculto.

La pestaña **Información de la feature** define los campos que muestra el visor al consultar un elemento de la capa.

Cada fila es un campo de la capa, con su **Nombre**, su **Etiqueta** y su **Orden**, y dos casillas:

- **Mostrar**: el visor muestra el campo, con su etiqueta, en la consulta de información, en la [Consulta WFS](tareas/basicas/herramientas.md#wfs-query) y en el formulario de la [Edición WFS](tareas/basicas/herramientas.md#wfsedit).
- **Editar**: los usuarios con acceso de **Lectura y escritura** (ver [Permisos sobre las capas](permisos-capas.md#admin-permisos-capas-acceso)) pueden cambiar su valor en la Edición WFS. Un campo sin **Editar** se muestra como de solo lectura.

Marcar **Editar** marca **Mostrar**, y desmarcar **Mostrar** desmarca **Editar**. Las filas nuevas empiezan con **Mostrar** marcado, salvo la geometría. La pestaña muestra también el espacio de nombres del tipo de entidad, y la columna **Opciones de formato** recoge las opciones de formato de cada campo.

![Campos de una capa con las casillas Mostrar y Editar](img/capas-campos.webp){ loading=lazy }

Si la capa tiene al menos una fila, el proxy aplica estas reglas:

- Las lecturas (GetFeature y GetFeatureInfo) devuelven solo los campos con **Mostrar** y la geometría. Se rechaza una petición que filtra u ordena por otro campo. GetFeatureInfo debe pedir JSON o GML.
- DescribeFeatureType lista solo los campos con **Mostrar** o **Editar** y la geometría.
- En una transacción se descartan los valores de los campos sin **Editar**, y se rechaza la que nombra un campo que la capa no lista. Una actualización o un borrado debe elegir las entidades por identificador.

Sin proxy, el visor oculta los campos sin **Mostrar**, pero la respuesta del servicio los sigue incluyendo: solo el proxy los quita. Al actualizar a la 1.3.1, todas las filas existentes quedan con **Mostrar** marcado, así que la consulta de información no cambia.

## Estilos { #admin-capas-estilos }

La pestaña **Estilos** lista los estilos de la capa con su **Nombre**, **Estilo por defecto**, **Título** y **Descripción**. El título y la descripción se traducen con el símbolo de traducciones, como los demás textos (ver [Multiidioma](index.md#multiidioma)). Al registrar una capa desde su [servicio](servicios.md#capas), la tabla se rellena con los estilos que anuncia el servicio: en una capa WMS, sin ninguno marcado como **Estilo por defecto**; en una capa WMTS, con el que el servicio marca `isDefault` como **Estilo por defecto**.

![Pestaña Estilos de una capa, con un estilo por defecto](img/capas-estilos.webp){ loading=lazy }

En una capa WMS, el visor envía en GetMap el nombre del estilo marcado como **Estilo por defecto** como parámetro `STYLES`, una vez por cada nombre de **Capa o capas del servicio utilizadas**. Sin estilo por defecto, `STYLES` lleva una entrada vacía por cada nombre de capa (`STYLES=,,` con tres nombres, `STYLES=` con uno), la forma de WMS 1.3.0 para pedir el estilo por defecto del servidor. Algunos servidores no la aceptan con un solo nombre: el WMS de topografía del AMB (ArcGIS Server) responde entonces `StylesNotDefined`, y esa capa necesita un **Estilo por defecto**. Un nodo del árbol puede pedir otro estilo de la capa con su campo [Estilo](arboles.md#admin-arboles-estilo).

En un servicio con proxy, una fila `STYLES` en la pestaña **Parámetros de servicio** de la capa, o en los parámetros del servicio, sustituye a ese valor. En las capas WFS la pestaña no tiene efecto. El visor no recibe los títulos, las descripciones ni los demás estilos.

En una capa WMS, el estilo que se pide en GetMap es el primero de esta lista que exista:

1. Una fila `STYLES` en **Parámetros de servicio** de la capa o del servicio, si el servicio usa el proxy.
2. El **Estilo** del nodo del árbol, si la capa todavía tiene ese estilo.
3. El **Estilo por defecto** de la capa.
4. Ninguno: `STYLES` lleva una entrada vacía por cada nombre de capa y el servidor aplica su propio estilo por defecto.

La misma capa con su estilo por defecto y con el estilo que elige un nodo del árbol:

![Capa dibujada con su estilo por defecto: zonas rellenas y con etiqueta](img/capas-estilo-por-defecto.webp){ loading=lazy }

![La misma capa con el estilo de un nodo del árbol: solo el contorno](img/capas-estilo-nodo.webp){ loading=lazy }

El estilo elegido se repite una vez por cada nombre de **Capa o capas del servicio utilizadas**: una capa `1,2,3` con el estilo `default` envía `STYLES=default,default,default`.

En una capa compuesta (varios nombres en **Capa o capas del servicio utilizadas**), la tabla de **Estilos** es de la capa, no de cada nombre: el mismo estilo se pide para todos. Cada nombre tiene que ofrecer ese estilo en el GetCapabilities del servicio; si a uno le falta, el servidor puede responder `StyleNotDefined` y la capa no se dibuja. Para pedir un estilo distinto en cada nombre, se crean capas separadas o, en un servicio con proxy, se escribe una fila `STYLES` en **Parámetros de servicio** con un estilo por nombre y en el mismo orden.

Ejemplos, sin fila `STYLES` en **Parámetros de servicio** y con nodos que no eligen **Estilo**:

| Tabla de **Estilos** de la capa | Capa `1` | Capa compuesta `1,2,3` |
| --- | --- | --- |
| Sin estilos | `STYLES=` | `STYLES=,,` |
| `border` y `label`, ninguno marcado | `STYLES=` | `STYLES=,,` |
| `border` y `label`, `label` marcado como **Estilo por defecto** | `STYLES=label` | `STYLES=label,label,label` |

Tener estilos en la tabla no basta: si ninguno está marcado como **Estilo por defecto**, el visor envía lo mismo que sin estilos.

En una capa WMTS, el visor envía en GetTile, como parámetro `Style`, el **Estilo** del nodo del árbol o, si no tiene, el **Estilo por defecto** de la capa. El nombre tiene que coincidir con el `ows:Identifier` de un estilo de la capa en el GetCapabilities del servicio. Sin estilo por defecto, o con un nombre que el GetCapabilities no lista, el visor envía el estilo que el servicio marca `isDefault`.

La leyenda de la capa en el visor es la del estilo que se pide al servidor: el del nodo del árbol o, si no tiene, el **Estilo por defecto** de la capa. En una capa WMS sin estilo, se muestra la leyenda del primer estilo que lista el GetCapabilities; en una capa WMTS, la del estilo marcado `isDefault`.

No se puede borrar un estilo que usa un nodo de árbol: el administrador lo impide y nombra el estilo. Antes se cambia el **Estilo** de esos nodos.

Si una capa WMS no se dibuja en el visor, la respuesta de su petición GetMap (en la pestaña de red de las herramientas del navegador) indica la causa. `StylesNotDefined` significa que el servidor exige un estilo, y `StyleNotDefined`, que no conoce el que se le ha enviado. Los estilos de cada capa están en el GetCapabilities del servicio, en `<Style><Name>` (en el WMS del AMB, `default`). Se añade ese estilo en la pestaña **Estilos**, o se elige uno de los que ya hay, y se marca **Estilo por defecto**: SITMUN lo repite una vez por cada nombre de capa. Con `StyleNotDefined` se revisa también el **Estilo** de los nodos de árbol de esa capa. Una fila `STYLES` en **Parámetros de servicio** (solo con proxy) queda como último recurso: hay que escribir un estilo por cada nombre de capa y sustituye a lo indicado en esta pestaña.

## Acceso

Dar acceso a las capas requiere atribuirles permisos (roles) y asignarles los territorios en los que las capas se encuentran disponibles.

Los permisos de las capas van asociados a los grupos de permisos que se generan en [Permisos sobre las capas](permisos-capas.md).
