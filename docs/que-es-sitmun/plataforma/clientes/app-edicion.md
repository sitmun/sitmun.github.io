---
description: "App móvil de edición de SITMUN 3 (Android): edición de cartografía en trabajo de campo, online y offline, multiusuario y multiproyecto."
---

# App móvil de edición { #app-edicion }

La app móvil de edición (SITMUN Edition) permite **editar cartografía en trabajo de campo**, tanto con conexión como sin ella (online y offline). Es multiusuario y multiproyecto.

| | |
| --- | --- |
| **Para quién** | Personal de campo |
| **Plataforma** | Solo Android |
| **Funcionalidad actual** | Edición de puntos |
| **Carpeta en el repositorio** | `sitmun-mobile/sitmun-edition` |

!!! note "Alcance actual"
    En estos momentos la app solo permite la edición de **puntos**.

## Instalación

La app no se publica con la instalación de SITMUN. Se compila desde su carpeta del repositorio (ver su README) y se conecta al backend de una instalación.

## Inicio de sesión

Antes de iniciar sesión se registra la dirección del backend de la instalación (la instancia), por ejemplo
`https://sitmun.example.org/backend`, y se confirma con «Registrar». Cerrar el diálogo sin registrarla descarta el cambio.

El diálogo se abre con el botón de la rueda dentada, arriba a la derecha:

![A la izquierda, el diálogo con la dirección del backend y el botón «Registrar»; a la derecha, el inicio de sesión con la instancia registrada](img/app-edicion-inicio-sesion.webp){ loading=lazy }

- La dirección debe usar `https://`. La app rechaza una dirección que no es una URL y una `http://`, salvo `localhost`,
  `127.0.0.1` y `10.0.2.2` (el equipo anfitrión visto desde el emulador de Android). Una instancia `http://` guardada
  antes no recibe la contraseña: la pantalla de inicio de sesión muestra el mismo mensaje.
- La pantalla de inicio de sesión muestra la instancia a la que va, como «Instancia: sitmun.example.org».
- Mientras se inicia la sesión, el botón de acceso queda desactivado y muestra un indicador de carga, así que una
  segunda pulsación no inicia otra sesión.
- Si se agota el [límite de intentos fallidos][api-de-autenticacion-funcionalidades], la app muestra «Demasiados intentos
  fallidos de inicio de sesión. Vuelva a intentarlo más tarde».
- En la pantalla de inicio de sesión, el botón «atrás» de Android pregunta «¿Salir de la aplicación?» en el idioma
  elegido, y «Salir» cierra la app.

### Sin conexión { #inicio-de-sesion-sin-conexion }

Sin conexión, la app también pide el usuario y la contraseña. «Acceder» sigue desactivado hasta que se rellenan los dos.

- Cada usuario debe haber iniciado sesión con conexión en ese teléfono al menos una vez. La contraseña válida es la de su
  último inicio de sesión con conexión en él.
- Si la contraseña no coincide, o el usuario aún no ha entrado con conexión en ese teléfono, la app no abre sus datos y
  muestra «Usuario o contraseña incorrectos, o este usuario aún no ha iniciado sesión con conexión en este teléfono».

!!! warning "Al actualizar desde la 1.3.0"
    La app se actualiza en todos los teléfonos a la vez que el servidor: la app 1.3.0 no puede enviar ediciones a través
    del proxy de la 1.3.1 y muestra «No tiene permiso para cambiar esta capa». Las ediciones pendientes siguen en el
    teléfono y se envían con la app 1.3.1.

    Cada usuario debe iniciar sesión una vez con conexión después de actualizar la app y antes de salir a campo. Hasta
    entonces no puede entrar sin conexión, aunque ya lo hiciera con la versión anterior. La lista de usuarios anteriores
    que la app mostraba sin conexión ya no aparece.

## Qué aplicaciones muestra

Solo muestra las aplicaciones de tipo «Edition application» (código `ED`) a las que el usuario tiene acceso. Si no tiene ninguna, el inicio de sesión responde 403.

## Configuración en el administrador

La app usa las [tareas de edición][tareas], que se configuran desde el [cliente de administración](administrador.md) como el resto de tareas.
