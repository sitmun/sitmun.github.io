---
description: "Permisos sobre las capas en SITMUN 3: grupos de permisos que dan acceso a los roles."
---

# Permisos sobre las capas { #admin-permisos-capas }

En el menú **Permisos sobre las capas** se crean grupos de permisos: conjuntos de capas a los que se asignan roles.

Primero se crea el grupo, con su nombre y su tipo:

- **Nombre\***: puede ser cualquier nombre que permita reconocer el grupo de permisos.
- **Tipo\***: puede ser «Grupo de cartografía», «Informe» o «Mapa de situación», según el uso que se le quiera dar al grupo de permisos. Existe un cuarto tipo, «Mapa de fondo», que se crea automáticamente con cada mapa de fondo (menú [Capas de fondo](capas-de-fondo.md)); no hace falta crearlo a mano.

![Formulario de un grupo de permisos](img/permisos-formulario.webp){ loading=lazy }

En la pestaña **Capas** se pueden cargar todas las capas ya configuradas en la plataforma.

![Pestaña Capas de un grupo de permisos](img/permisos-pestana-capas.webp){ loading=lazy }

Una vez creado el grupo de permisos, ya existe en la plataforma, por lo que se podrá añadir directamente desde la definición de la capa.

![Pestaña Permisos de una capa](img/permisos-desde-capa.webp){ loading=lazy }

Desde el botón **+** de la derecha aparece un listado de los permisos sobre las capas disponibles. Se debe seleccionar el grupo y añadirlo a la lista con el símbolo **+**.

![Añadir permisos a una capa](img/permisos-anadir.webp){ loading=lazy }

La fila nueva aparece con un punto naranja (al pasar el ratón, «Pendiente crear») hasta que se guarda la capa.

## Acceso de los roles { #admin-permisos-capas-acceso }

En la pestaña **Roles** de un grupo de permisos, cada rol tiene un **Acceso**: **Lectura** o **Lectura y escritura**. Un rol añadido desde la lista empieza con **Lectura**.

- **Lectura**: los usuarios del rol ven y consultan las capas del grupo.
- **Lectura y escritura**: además, pueden editarlas con la [Edición WFS](tareas/basicas/herramientas.md#wfsedit). El proxy rechaza con un error 403 una transacción WFS (`Transaction`) sobre una capa si ningún rol del usuario llega a ella con **Lectura y escritura**. El servicio de la capa necesita además **Permitir Transaction** (ver [Peticiones a través del proxy](servicios.md#admin-servicios-peticiones-proxy)).

![Pestaña Roles de un grupo de permisos, con un rol de lectura y otro de lectura y escritura](img/permisos-roles.webp){ loading=lazy }

Si varios grupos de permisos dan acceso a la misma capa, vale el acceso más alto. Al actualizar a la 1.3.1, los roles que ya tenían los grupos quedan con **Lectura**.
