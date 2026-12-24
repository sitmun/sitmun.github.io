---
description: "Servicios en el administrador de SITMUN 3: alta de servicios WMS, WMTS y WFS, autenticación, registro de capas y monitorización."
---

# Servicios

La funcionalidad principal de SITMUN es la visualización de cartografía mediante capas. Dicha cartografía se obtiene mediante la conexión a servicios que ofrecen datos cartográficos.

En este apartado se pueden configurar los servicios cartográficos que proporcionan la información que se puede visualizar en el visor de SITMUN.

Para añadir un nuevo servicio cartográfico se usa el formulario siguiente, indicando los datos específicos del servicio, tal y como se muestra en la captura de pantalla.

## Información general

Los primeros datos que se deben proporcionar son los datos vinculados a la información general.

![Formulario de nuevo servicio](img/servicios-formulario.webp){ loading=lazy }

- **Título del servicio\*** y **Descripción del servicio**: pueden ser cualquier texto que permita reconocer el servicio añadido. Se recomienda disponer de algún criterio de taxonomía para poder nombrar todos los elementos de SITMUN y luego facilitar su identificación.
- **Bloqueado**: si está activado, bloquea un servicio y todas sus capas, que ya no son visibles en el visor SITMUN.
- **Tipo de servicio\***: es posible añadir servicios de tipo Web Map Service (WMS), Web Feature Service (WFS) o Web Map Tile Service (WMTS).
- **Endpoint del servicio\***: será la URL de conexión del servicio cartográfico.
- **URL del metadato asociada**: se puede añadir, de manera opcional, un enlace a los metadatos correspondientes a dicho servicio.

Los campos marcados con un asterisco son obligatorios para poder crear un servicio.

Un aspecto que puede resultar de interés es que, en el momento de añadir la dirección de un servicio WMS, WFS o WMTS, aparece el botón **Obtener detalles del servicio**. Este botón permite consultar la información del propio servicio y autocompletar la información del formulario de creación del servicio; por ejemplo, puede añadir la propia descripción del servicio en el apartado de descripción.

Además, tiene la virtud de poder probar la comunicación con el servicio y comprobar que ha sido posible realizar la conexión a dicho servicio.

![Campos autocompletados con Obtener detalles del servicio](img/servicios-obtener-detalles.webp){ loading=lazy }

*Tras pulsar el botón **Obtener detalles del servicio**, se autocompletan los campos de título y descripción con los datos proporcionados por el servicio.*

### Servicios de acceso restringido

Hay que tener en cuenta que algunos servicios cartográficos pueden requerir la autenticación previa mediante usuario y contraseña. Esto depende de cómo esté configurado el propio servicio.

En SITMUN es posible realizar la conexión a servicios que requieren autenticación mediante la parte inferior del apartado **Información general**.

Para un servicio con autenticación, en el desplegable **Método de autenticación** se elige **Autenticación HTTP básica** (usuario y contraseña). La opción **Usar proxy SITMUN** se activa entonces sola y no se puede desactivar mientras haya autenticación: las conexiones con autenticación pasan por SITMUN Proxy Middleware para proteger los datos.

Al seleccionar la opción de autenticación se deben facilitar el usuario y la contraseña de conexión al servicio.

![Autenticación y uso del proxy en un servicio](img/servicios-autenticacion.webp){ loading=lazy }

### Peticiones a través del proxy { #admin-servicios-peticiones-proxy }

Debajo de la autenticación hay tres opciones más. Solo tienen efecto en un servicio que usa el proxy.

![Opciones Aceptar POST y Permitir Transaction de un servicio WFS](img/servicios-peticiones-proxy.webp){ loading=lazy }

- **Aceptar POST** (solo WFS): quién puede enviar una consulta WFS con un cuerpo XML: **No**, **Usuarios autenticados** o **Todos** (incluye al usuario público). Las peticiones `GetCapabilities` y las de WMS y WMTS nunca llevan cuerpo. El visor envía GetFeature como POST cuando la dirección pasa de 2048 caracteres o cuando el servidor solo anuncia POST. En una capa con filtro, un cuerpo pasa solo si el filtro es una fila `FILTER` **Restringido por el administrador** (ver [Parámetros de configuración](#admin-servicios-parametros)).
- **Permitir Transaction** (solo WFS): deja editar entidades con una transacción WFS (`Transaction`). Además, el usuario tiene que entrar con su usuario y contraseña y tener un rol con acceso de **Lectura y escritura** a la capa (ver [Permisos sobre las capas](permisos-capas.md#admin-permisos-capas-acceso)), y la transacción tiene que ir por la dirección de la capa. **Aceptar POST** no se aplica a las transacciones.
- **Enviar las peticiones de formulario como POST**: un cliente puede enviar una petición WMS, WMTS o WFS como formulario (`application/x-www-form-urlencoded`). El proxy la comprueba igual que la misma petición enviada con GET. Activada, llega al servidor como un formulario construido con los parámetros ya comprobados; desactivada, llega como GET, para los servidores que no aceptan formularios.

Al cambiar el tipo de un servicio WFS a otro, **Aceptar POST** vuelve a **No** y **Permitir Transaction** se desactiva.

Un servicio WFS que se edita desde la [Edición WFS](tareas/basicas/herramientas.md#wfsedit) necesita también una fila `NAMESPACES` en sus [parámetros](#admin-servicios-parametros), de tipo WFS y **Fijado por el administrador**, que declare el prefijo de sus tipos de entidad, por ejemplo `xmlns(ms,http://mapserver.gis.umn.edu/mapserver)`. Varios prefijos se separan con comas. El proxy rechaza un cuerpo que asocia un prefijo a un espacio de nombres que el servicio no declara. Con un solo prefijo declarado, el tipo `ms:roads` corresponde a una capa guardada como `roads`; con varios, la capa se guarda con su prefijo.

## Capas

Una vez configurado el servicio se pueden gestionar las capas que dicho servicio proporciona.

La pestaña **Capas** aparecerá vacía en el momento de crear el servicio. Las capas se pueden configurar automáticamente o también existe la opción de definirlas manualmente, lo que ofrece otras posibilidades de configuración. Esta segunda opción se detalla en el apartado [Capas](capas.md).

La carga automática funciona en los servicios WMS, WFS y WMTS. En un servicio WFS la pestaña se llama **Tipos de entidad** y el botón, **Obtener tipos de entidad del servicio** (**Actualizar tipos de entidad del servicio** en un servicio ya guardado). En un servicio WMTS cada capa se lista por su `ows:Identifier`.

El botón **Actualizar capas del servicio** carga las capas automáticamente (en un servicio que todavía no está guardado, se llama **Obtener capas del servicio**). Tras aceptar el aviso «Peligro», aparece la lista de todas las capas que proporciona el servicio:

![Capas ofrecidas por el servicio](img/servicios-obtener-capas.webp){ loading=lazy }

En este punto aún no hay ninguna capa añadida a SITMUN, solo el listado de las que ofrece el servicio. La última columna muestra el estado de cada capa con un punto de color; al pasar el ratón sobre él aparece su nombre. Las capas que ofrece el servicio aparecen con un punto amarillo, «Capa no registrada».

Del listado se eligen las capas que se quieren incorporar a SITMUN y se pulsa **Registrar** (símbolo **+**). Su punto pasa a naranja, «Pendiente registrar»: están preparadas, pero todavía no forman parte de SITMUN. Las capas se crean al guardar el servicio.

![Selección de capas del servicio](img/servicios-seleccionar-capas.webp){ loading=lazy }

![Capas seleccionadas pendientes de guardar](img/servicios-capas-pendientes.webp){ loading=lazy }

*Se seleccionan las capas deseadas, se pulsa **Registrar** y se guarda el servicio.*

Una vez guardado, al volver a la pestaña **Capas** esas capas ya aparecen como registradas. Posteriormente se deben configurar con las opciones descritas en el apartado [Capas](capas.md) de este manual, pero el primer paso es registrarlas en SITMUN.

![Capas registradas en el servicio](img/servicios-capas-registradas.webp){ loading=lazy }

Al registrar una capa WMS se guardan también sus estilos, con su nombre, su título y su descripción (el `Abstract` del GetCapabilities). El GetCapabilities de WMS no indica cuál es el estilo por defecto, así que no se marca ninguno y el visor pide el estilo por defecto del servidor. Se marca uno en la pestaña [Estilos](capas.md#admin-capas-estilos) de la capa. Al registrar una capa WMTS se guardan todos sus estilos, y el que el GetCapabilities marca con `isDefault="true"` queda como **Estilo por defecto**.

Se puede quitar una capa ya registrada seleccionándola de la lista y pulsando el icono de la papelera. La capa queda marcada con un punto rojo, «Pendiente eliminar», y al guardar se materializa el cambio.

![Capa marcada para quitar](img/servicios-quitar-capa.webp){ loading=lazy }

![Capas registradas tras quitar una](img/servicios-capas-registradas-2.webp){ loading=lazy }

## Parámetros de configuración { #admin-servicios-parametros }

La pestaña **Parámetros de configuración** añade parámetros a las peticiones al servicio o al visor. Cada fila tiene un nombre, un tipo, un valor de hasta 4000 caracteres y tres columnas más:

- **Usado por**: **Petición** (el proxy la envía al servidor), **Control del visor** (el visor la recibe y nunca llega al servidor) o **Ambos**. En un servicio sin proxy, el visor llama él mismo al servidor y recibe también las filas de **Petición**, pero no las añade a la petición GetMap: una fila que tiene que llegar al servidor necesita el proxy.
- **Quién lo fija**: qué hace el proxy con el valor que envía el cliente para ese parámetro.
    - **Fijado por el administrador**: el proxy envía siempre el valor de la fila.
    - **Valor por defecto, el cliente puede cambiarlo**: el proxy envía el valor de la fila si el cliente no envía ninguno, o el del cliente si es uno de los permitidos. Si no lo es, rechaza la petición.
    - **Cliente, dentro de límites**: el valor es del cliente, y el proxy rechaza el que queda fuera de los valores permitidos.
    - **Denegado**: el proxy quita el parámetro de la petición.
    - **Restringido por el administrador**: solo en filas `FILTER`, `ENV` y `VIEWPARAMS`. En `FILTER` (solo WFS), el proxy une el filtro de la fila al del cliente con `And`, o lo envía solo si el cliente no manda ninguno. En `ENV` y `VIEWPARAMS`, envía los pares `clave:valor` de la fila tal cual y añade los del cliente solo para las claves permitidas.
- **Valores permitidos al cliente**: **Cualquier valor**, **Uno de** una lista, un **Rango numérico** o un **Patrón** (expresión regular).

![Parámetros de un servicio WMS: dos fijados por el administrador y un formato de imagen que el cliente puede cambiar](img/servicios-parametros.webp){ loading=lazy }

Una fila sin uso ni regla aparece como **Inactivo** y no hace nada. Una fila `STYLES` o `STYLE` lleva el símbolo ⚠: sustituye a los estilos de la capa (ver [Estilos](capas.md#admin-capas-estilos)).

`#{…}` en el valor de una fila que va al servidor se sustituye por el usuario, el territorio y la aplicación actuales. Una fila de una capa con el mismo nombre sustituye a la del servicio cuando las dos se aplican a la misma petición, pero no puede abrir un valor que la fila del servicio fija.

El administrador rechaza al guardar una fila que solo el proxy puede aplicar en un servicio sin proxy: un filtro o una clave de proveedor (`FILTER`, `CQL_FILTER`, `FEATUREID`, `RESOURCEID`, `ENV`, `VIEWPARAMS`, `MAP`, `SLD`, `SLD_BODY`) o un valor con `#{…}`. Por el mismo motivo, no se puede quitar el proxy a un servicio que tiene esas filas.

Si el servidor rechaza una fila por una regla, el administrador muestra el motivo, por ejemplo `ENV needs a proxied service`.

En un servicio WMTS es necesario el parámetro `matrixSet` (y opcionalmente `format`), ambos de tipo WMTS; sin `matrixSet` el visor omite la capa: si es un mapa de fondo, abre el mapa con los demás y muestra un aviso. Su valor es uno de los `TileMatrixSet` que anuncia el GetCapabilities del servicio (`?SERVICE=WMTS&REQUEST=GetCapabilities`), y el nombre técnico de cada capa es su `ows:Identifier`. La guía [Añadir OpenStreetMap como mapa de fondo][mapa-fondo-openstreetmap] tiene un ejemplo completo.

## Monitorización y uso

Las pestañas **Monitorización** y **Uso** ofrecen herramientas útiles para poder realizar un seguimiento del servicio en cuestión y conocer su estado.

En concreto, la pestaña **Monitorización** permite mantener un seguimiento permanente que prueba la conexión al servicio periódicamente (cada 15 minutos por defecto; el intervalo se configura en el backend con `sitmun.service-check.interval`). Esto resulta útil, ya que se pueden detectar servicios que han dejado de funcionar sin necesidad de realizar una prueba explícita sobre el servicio.

![Pestaña Monitorización](img/servicios-monitorizacion.webp){ loading=lazy }

La pestaña **Uso** muestra estadísticas de uso del servicio. Solo se cuentan las peticiones que pasan por el proxy y las **Cargas de visor**: si el servicio no usa el proxy, el visor lo llama directamente y esas peticiones aparecen como «No medido».

![Pestaña Uso de un servicio sin proxy: periodo de 30 días, 0 cargas de visor y el aviso «No medido»](img/servicios-uso.webp){ loading=lazy }

*Estas dos capturas son de otro servicio de la instalación de demostración, «IDE Menorca - Ordenación del territorio», que ya tiene historial de comprobaciones y de uso.*
