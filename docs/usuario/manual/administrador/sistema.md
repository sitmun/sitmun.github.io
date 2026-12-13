---
description: "Opciones de sistema del administrador de SITMUN 3: idiomas, traducciones, tipos de territorio y de tareas, listas de códigos y parámetros."
---

# Sistema

Las opciones de sistema permiten ajustar algunos parámetros generales de SITMUN.

## Controles de interfaz de tarea { #admin-sistema-controles }

El visor de SITMUN se basa, en su parte de frontend, en la API SITNA promovida por el Gobierno de Navarra. Esta API ofrece un conjunto de controles para realizar diversas acciones con el visor.

En este apartado se gestiona de manera rápida la relación entre dichos controles de la API SITNA y la tarea de SITMUN que hace uso de ellos.

Un control que declara sus opciones tiene la pestaña **Esquema de opciones**, de solo lectura: lista las opciones que pueden guardar sus tareas básicas. Solo las actualizaciones de la base de datos lo escriben (ver [Parámetros][admin-basicas-parametros]).

## Idiomas

Permite gestionar los idiomas disponibles en SITMUN. Añadir un idioma no significa que se añadan automáticamente todas las traducciones, sino que será posible, si se desea, generar los textos en el idioma añadido.

Desde aquí también se cambia el **idioma por defecto** de SITMUN: al marcar otro idioma como idioma por defecto, el administrador muestra una vista previa de los textos afectados antes de aplicar el cambio.

El idioma por defecto es el idioma de los contenidos de SITMUN (lo que el administrador escribe) y también el idioma con el que el visor muestra su interfaz la primera vez, sea cual sea el idioma del navegador. Después, cada usuario puede cambiarlo con el selector de idioma del visor, que muestra los idiomas activos.

Cada idioma tiene además:

- **Activo**: si está desactivado, el idioma no aparece en los menús ni en los formularios de traducción, y no puede ser el idioma por defecto.
- **Orden**: el orden de los idiomas en los selectores; se cambia con el campo **Orden** del formulario de cada idioma.

Añadir un idioma no traduce los mensajes propios del visor y del administrador: solo están disponibles en los idiomas que incluye cada versión de SITMUN.

## Traducciones de literales

Esta opción permite añadir palabras o frases del sistema en diversos idiomas. Cada literal tiene un texto original en un idioma de origen y, a partir de él, se pueden proporcionar el resto de traducciones de dicha frase.

También se puede modificar el propio texto original con el símbolo de editar situado a la derecha de cada literal.

Las traducciones se pueden exportar e importar en formato CSV.

## Tipos de territorio

Permite definir y mantener las diferentes tipologías de territorio, así como la jerarquía entre ellas. Cada tipo tiene tres opciones:

- **Oficial**: el tipo corresponde a una división administrativa oficial.
- **Tipo superior**: sus territorios no tienen padres, y su ficha no muestra la pestaña **Territorios padres**.
- **Tipo inferior**: sus territorios no tienen hijos, y su ficha no muestra la pestaña **Territorios hijos**.

A un territorio que ya tiene padres no se le puede asignar un tipo superior, ni uno inferior si tiene hijos.

## Tipos de tareas

Muestra la lista de tipos de tareas. Los tipos son fijos: no se pueden añadir ni borrar, solo se puede editar su título.

## Valores de listas de códigos

En general, las listas de valores que se utilizan en SITMUN provienen de un conjunto de valores y sus descriptores. Para facilitar la comprensión de la información, normalmente se muestra al administrador el valor del descriptor, que se puede editar y modificar. No así el código del descriptor, que se mantiene fijo y que SITMUN utiliza internamente para identificar los elementos en cuestión.

## Parámetros de configuración

Permite editar y añadir parámetros de configuración general de SITMUN, por ejemplo:

- `language.default`: indica el idioma por defecto de SITMUN. Es de solo lectura: se cambia desde [Idiomas](#idiomas).
- `proxy`: dirección pública del proxy (por ejemplo `https://ejemplo.org/middleware`). Si existe, tiene prioridad sobre la variable `SITMUN_PROXY_MIDDLEWARE_URL` del backend en las direcciones de las capas y los servicios que reciben los visores. Las tareas de consulta, de localizador y de más información siguen usando `SITMUN_PROXY_MIDDLEWARE_URL`, así que conviene que las dos tengan el mismo valor.
- `srs.default.identifier`, `srs.default.x`, `srs.default.y` y `srs.default.proj4`: vienen en toda instalación nueva, pero en la versión 1.3.0 ningún componente los usa. El sistema de referencia se define en cada [aplicación](aplicacion.md).
