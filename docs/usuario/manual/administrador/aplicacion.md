---
description: "Aplicaciones en el administrador de SITMUN 3: configurar el visor con roles, mapas de fondo, árboles y parámetros."
---

# Aplicación { #admin-aplicacion }

La aplicación es el elemento principal para configurar el visor de SITMUN. Todos los elementos anteriores (capas, árboles, tareas, etc.) quedarán integrados en una aplicación. Cuando el usuario accede a SITMUN, visualiza un panel con todas las aplicaciones disponibles, ya sean las públicas o aquellas para las que tiene permisos con su rol.

Para configurar una aplicación se rellenan los datos de información general, encabezado, parámetros, roles, mapas de fondo y árboles, cada uno en su pestaña.

## Información general

En este apartado se facilitan los datos generales de la aplicación, como el nombre y la descripción.

El **tipo de aplicación** se selecciona de una lista. Existen aplicaciones específicas para determinados propósitos, como la **Aplicación turística** o la «Edition application» (`ED`) que usa la aplicación móvil SITMUN Mobile Editor (ver [App móvil de edición][app-edicion]), pero para configurar un visor estándar se selecciona el tipo **Aplicación interna**. La aplicación externa sirve para enlazar con otra aplicación definida en otro sistema de visor de mapas.

También se puede indicar un **punto de contacto** (el formulario no lo exige), que será alguno de los usuarios de SITMUN (se recomienda que el punto de contacto sea un usuario corporativo y no una persona física).

También se puede especificar la **institución responsable**, así como la URL de la imagen del logotipo. En la versión actual la aplicación de administración no permite subir esa imagen: hay que publicarla antes, por FTP o un sistema similar, en un servidor web desde el que sea accesible por su URL.

Finalmente, existe la posibilidad de indicar que una aplicación es **privada** (solo accesible cuando se accede con un usuario registrado) y también la posibilidad de poner la aplicación en **modo de mantenimiento**. Una aplicación en mantenimiento sigue en la lista de los clientes, con su mensaje de mantenimiento, pero su mapa, sus servicios y sus tareas se deniegan a todos los usuarios. Los usuarios verán la siguiente pantalla:

![Aplicación en mantenimiento en la lista del visor](img/aplicacion-mantenimiento.webp){ loading=lazy }

Cabe señalar que, en función del tipo de aplicación seleccionado, se requerirá información adicional. En el caso de la aplicación interna, se deberá facilitar el **título** de la aplicación (nombre con el que el usuario la va a identificar).

También se puede personalizar el estilo de la aplicación indicándolo en el campo **Estilo de mapa utilizado**. Si se deja en blanco, la aplicación utilizará los estilos CSS definidos en la carpeta por defecto (carpeta `sitmun-base`, ubicada en la ruta `sitmun-viewer/src/assets/map-styles/` del repositorio), pero se puede crear otra carpeta con los mismos estilos CSS y personalizarlos para cumplir con los estilos corporativos de cada institución. En ese caso, el campo lleva el nombre de la nueva carpeta.

También se puede especificar un CRS concreto con el que trabajará la aplicación.

También se permite seleccionar el **mapa de situación** que se desea utilizar en esta aplicación. La lista de mapas de situación se obtiene de todos aquellos grupos que se han etiquetado como mapas de situación en el apartado [Permisos sobre las capas](permisos-capas.md).

El mapa de situación usa la primera capa del grupo elegido en **Mapa de situación** y, si no hay grupo, la primera capa del primer mapa de fondo.

Por último, se puede definir cuál va a ser el comportamiento de la aplicación con los territorios hijos del territorio de referencia de dicha aplicación.

## Encabezado

En el apartado **Encabezado** se definen aspectos relacionados con la visualización de la aplicación.

Se ofrecen diversas opciones de activación y desactivación para personalizar dicho aspecto:

- **Mostrar el logotipo de Sitmun**
- **Mostrar el botón del menú de inicio**
- **Mostrar el botón de cambio de territorio**
- **Mostrar el botón de cambio de idioma**: en un mapa, el visor pide confirmación antes de cambiar el idioma, porque el mapa se recarga en su estado inicial y se pierden las capas añadidas, las mediciones y las capas externas.
- **Mostrar el botón de perfil**: da acceso a la página **Mi perfil** del visor, donde el usuario registrado puede cambiar su
  contraseña, su correo electrónico principal y sus datos en cada territorio.
- **Mostrar el botón de desconexión**

![Aviso del visor antes de cambiar el idioma de un mapa abierto](img/aplicacion-cambio-idioma.webp){ loading=lazy }

En la misma pestaña se pueden añadir logotipos, por ejemplo el de la institución. Cada logotipo es una fila con **Nombre**, **Url** (la dirección de la imagen), **Posición** (**Izquierda** o **Derecha** del encabezado) y **Mostrar**.

## Parámetros

La pestaña **Parámetros** guarda pares de nombre y valor. Cada fila tiene **Nombre**, **Valor** y **Tipo**, con tres tipos posibles: «Parámetro de aplicación móvil», «Parámetro de nomenclátor» y «Plantilla de impresión».

SITMUN guarda estos parámetros, pero ningún componente los usa: ni el visor, ni el proxy, ni las aplicaciones móviles. Añadirlos no cambia nada en la aplicación.

## Roles

A la aplicación se le asignan los roles que tendrán acceso a ella. Sin ningún rol asignado, ningún usuario (ni siquiera el usuario público) puede ver la aplicación. Una instalación nueva no trae ningún rol: para una aplicación pública, se crea un rol, se asigna al usuario `public` en su territorio (pestaña **Roles por Territorio** del usuario) y se añade a la aplicación, como explica el [Paso 1 de la guía][paso-1-territorio-rol-usuario].

## Mapas de fondo

Se pueden añadir tantos mapas de fondo como se desee, ya que el usuario podrá seleccionar en el visor el que más le interese.

Los mapas de fondo pueden ser cualquiera de los que se hayan definido como tales en el apartado [Capas de fondo](capas-de-fondo.md).

![Selector de mapas de fondo del visor](img/aplicacion-selector-fondos.webp){ loading=lazy }

*Ejemplo del selector de mapas de fondo en el visor.*

## Árboles

En la pestaña **Árboles** se añaden los [árboles](arboles.md) que mostrará la aplicación, con su **Nombre**, **Tipo** y **Orden**. Sin un árbol, el visor no muestra el panel de capas disponibles.
