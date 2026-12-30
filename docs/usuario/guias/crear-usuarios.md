---
description: "Cómo crear usuarios en SITMUN 3 según la forma de acceso: contraseña de SITMUN, LDAP, Active Directory o Apereo CAS (OpenID Connect)."
---

# Crear usuarios según la forma de acceso { #crear-usuarios }

Una persona entra en SITMUN con una contraseña de SITMUN, con la de un directorio (LDAP o Active Directory) o con un proveedor OpenID Connect, como Apereo CAS. En todos los casos el usuario se crea en el administrador: SITMUN no lo crea solo la primera vez que alguien entra. El directorio o el proveedor solo comprueban quién es; los roles, los territorios y los permisos son siempre los de SITMUN.

La conexión con el directorio o con CAS la prepara quien instala SITMUN: ver [LDAP, Active Directory y CAS][acceso-ldap-cas].

## Qué hay que rellenar { #crear-usuarios-que-rellenar }

| La persona entra con | Nombre de usuario en SITMUN | Contraseña en SITMUN |
| --- | --- | --- |
| Contraseña de SITMUN | El que se elija | Obligatoria |
| LDAP | El mismo que en el directorio | Vacía |
| Active Directory | El nombre de inicio de sesión de Windows, sin dominio | Vacía |
| Apereo CAS u otro proveedor OpenID Connect | El que envía el proveedor, normalmente el mismo con el que se entra en él | Vacía |

El nombre tiene que coincidir también en mayúsculas y minúsculas. Active Directory no las distingue, pero SITMUN sí: si el usuario se creó como `usuario1`, entrar como `USUARIO1` se rechaza.

## Pasos { #crear-usuarios-pasos }

1. En el administrador, abre **Usuario** y pulsa **Nuevo**.
2. Escribe el **Nombre de usuario** de la tabla.
3. Rellena **Contraseña** solo si la persona va a entrar con una contraseña de SITMUN.
4. Activa **Usuario administrador de SITMUN** solo para quien vaya a usar el administrador.
5. Guarda y, en **Roles por Territorio**, añade al menos un rol en un territorio. Sin ninguno, el visor devuelve a la persona a la pantalla de inicio de sesión justo después de entrar.

## Dónde funciona cada forma de acceso { #crear-usuarios-donde }

| Forma de acceso | Visor | Administrador | App de edición |
| --- | --- | --- | --- |
| Contraseña de SITMUN | Sí | Sí | Sí |
| LDAP o Active Directory | Sí | Sí | Sí |
| Apereo CAS u otro proveedor OpenID Connect | Sí, con su botón | Sí, con su botón | No |

La app de edición solo pide usuario y contraseña. Quien solo tiene cuenta en CAS necesita, para usarla, una contraseña de SITMUN o que SITMUN esté conectado también al directorio que usa CAS.

## Usuarios con dos contraseñas { #crear-usuarios-dos }

Si un usuario del directorio o de CAS tiene además una contraseña en SITMUN, puede entrar con cualquiera de las dos. Conviene dejarla vacía: si no, quien se da de baja solo en el directorio sigue pudiendo entrar con la de SITMUN.

La [recuperación de contraseña][recuperar-contrasena] por correo también crea una contraseña de SITMUN a un usuario del directorio que tenga su correo electrónico en SITMUN. La del directorio no cambia y sigue funcionando.

## Dar de baja a una persona { #crear-usuarios-baja }

Activa **Cuenta bloqueada** en su usuario de SITMUN. Deja de entrar con cualquier forma de acceso y sus sesiones abiertas se rechazan en la siguiente petición. Bloquearla solo en el directorio no cierra las sesiones que ya tiene abiertas en SITMUN.

## Si alguien no puede entrar { #crear-usuarios-problemas }

| Qué ocurre | Causa probable |
| --- | --- |
| CAS acepta la contraseña, pero SITMUN muestra «No ha podido entrar en SITMUN con esta cuenta. Contacte con el administrador» | La persona no está creada en SITMUN, su nombre no coincide o su cuenta está bloqueada |
| La contraseña del directorio se rechaza | Lo mismo, o la contraseña no es correcta |
| Entra en el visor y vuelve enseguida a la pantalla de inicio de sesión | No tiene ningún rol en un territorio, o todos sus puestos han caducado |
| Entra, pero no ve sus aplicaciones | No tiene un rol en ningún territorio de la aplicación, o su puesto ha caducado: ver [Usuarios](../manual/administrador/usuarios.md) |
