---
description: "Cómo recuperar la contraseña de SITMUN 3 desde el visor con un código que llega por correo electrónico, y qué hacer si no llega."
---

# Recuperar la contraseña { #recuperar-contrasena }

Quien ha olvidado su contraseña crea una nueva desde el visor, con un código que recibe por correo electrónico. Hacen falta dos cosas: que la instalación tenga configurado el [servidor de correo][docker-servidor-de-correo] y que el usuario tenga su correo electrónico en SITMUN. El administrador no tiene esta pantalla: la contraseña que se crea en el visor vale también para él.

## Pasos { #recuperar-contrasena-pasos }

1. En la pantalla de inicio de sesión del visor, pulsa **¿Contraseña olvidada?**.
2. Escribe tu correo electrónico, no tu nombre de usuario, y pulsa **Reinicia la contraseña**.
3. Cuando llegue el correo, pulsa **Introduzca el código**.
4. Escribe el código de 8 cifras y la contraseña nueva dos veces, y pulsa **Guardar**.
5. Entra con la contraseña nueva.

![A la izquierda, la pantalla que pide el correo, con «Introduzca el código» abajo; a la derecha, la que pide el código y la contraseña nueva](img/recuperar-contrasena.webp){ loading=lazy }

Al guardar la contraseña nueva se cierran las sesiones que el usuario tenía abiertas.

## Límites { #recuperar-contrasena-limites }

- El código vale una hora y admite tres intentos. Después aparece **Reenviar código**, que envía otro.
- Para un mismo correo se pueden pedir cinco códigos seguidos; después, uno cada 3 minutos. El límite es igual tenga o no cuenta ese correo.
- Desde una misma dirección de red se pueden pedir cinco códigos y hacer cinco intentos de escribirlos cada 15 minutos.
- Si se supera un límite, el visor lo avisa y hay que esperar.

![Pantalla del código después de agotar los intentos, con el botón «Reenviar código»](img/recuperar-contrasena-reenviar.webp){ loading=lazy }

## Si el correo no llega { #recuperar-contrasena-no-llega }

El visor muestra el mismo mensaje, «Si el correo electrónico existe, recibirás un código», exista o no el correo, para no revelar quién tiene cuenta. Si no llega nada:

| Causa | Qué hacer |
| --- | --- |
| El correo está en la carpeta de no deseados | Buscarlo ahí |
| El usuario no tiene ese correo en SITMUN | El administrador lo escribe en su ficha: ver [Usuarios](../manual/administrador/usuarios.md) |
| La cuenta está bloqueada | El administrador la desbloquea |
| El servidor de correo falla | Quien instala SITMUN mira el error en el registro del backend y corrige la configuración |

Si el visor muestra «Error al enviar el correo electrónico», la instalación no tiene activada la recuperación por correo.

El administrador también puede escribir una contraseña nueva en la ficha del usuario.

## Usuarios de un directorio o de CAS { #recuperar-contrasena-directorio }

La recuperación no cambia la contraseña de LDAP, de Active Directory ni de CAS: crea una de SITMUN, y desde entonces funcionan las dos. Ver [Usuarios con dos contraseñas][crear-usuarios-dos].
