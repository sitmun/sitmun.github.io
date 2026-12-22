---
description: "Tareas de SITMUN 3: qué son y qué tipos de tarea ofrece el administrador."
---

# Tareas { #tareas }

Las tareas de SITMUN 3 son un conjunto de elementos que permiten realizar determinadas acciones de interacción con el usuario.

La base de la mayoría de las tareas son los controles de la API SITNA. Esta API permite realizar determinadas acciones de interacción con el usuario, y SITMUN 3 aprovecha estas funcionalidades para implementar nuevas tareas más adaptadas a las necesidades y requisitos de SITMUN 3.

Las tareas se clasifican en [grupos de tareas](../grupos-de-tareas.md). Los tipos de tarea son:

- [Tareas básicas](basicas/index.md): las herramientas básicas del visor (selector de mapas de fondo, leyenda, impresión, medición…).
- [Tareas de consulta](consulta.md): consultas a bases de datos y otras fuentes, que utilizan otras tareas.
- [Tarea de localizador](localizador.md): sitúa un elemento en el mapa del visor.
- [Plantillas](plantillas.md): dan formato a la información obtenida con las consultas.
- [Tarea de más información avanzada](mas-informacion-avanzada.md): amplía la información de un elemento seleccionado en el mapa.

## Nombre y título visible { #titulo-visible }

Todas las tareas tienen un **Nombre** y un **Título visible**, y los dos se pueden traducir. El nombre identifica la tarea en el administrador. El título visible es el texto que ve el usuario del visor:

- en el desplegable del [localizador](localizador.md);
- en la fila y el enlace de una tarea de más información, dentro de la ventana de información;
- en las pestañas de [más información avanzada](mas-informacion-avanzada.md), cuando un elemento tiene más de una;
- en las opciones del menú **Exportar** de una exportación documental.

Si el título visible está vacío, el visor muestra el nombre. En las [plantillas](plantillas.md) este campo se llama **Título**. En las tareas que el visor no muestra, como las consultas, el título visible no tiene efecto.

![Campos Nombre y Título visible de una tarea de localizador](../img/tareas-titulo-visible.webp){ loading=lazy }

Estos tipos de tarea también existen y aparecen en el menú **Tarea** del administrador,
pero su documentación todavía no está escrita. Lo esencial de cada una:

- **Tarea de imagen de mapa**: genera una imagen del mapa para usarla en [plantillas](plantillas.md); el visor no la muestra directamente.
- **Exportación documental**: genera documentos PDF a partir de [plantillas](plantillas.md). Se configuran el motor, la salida,
  el tamaño y la orientación de la página. No es una tarea hija: se asigna a roles y territorios
  como cualquier tarea. Cuando un usuario tiene acceso a ella, el visor muestra el menú **Exportar** en los resultados de plantillas de las ventanas de [más información avanzada](mas-informacion-avanzada.md).
- **Tarea de edición**: edición de datos, en base de datos o en servicios WFS. Solo la usa la aplicación
  móvil SITMUN Mobile Editor; el visor web no la muestra.
- **Tarea de más información**: necesita una capa, una tarea de consulta y la correspondencia entre los parámetros de la
  consulta y los campos de la capa. El resultado aparece dentro de la ventana de información (GetFeatureInfo) de esa capa.
