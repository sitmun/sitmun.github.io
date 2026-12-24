---
description: "Inicio de sesión en SITMUN 3: configuraciones admitidas y cómo conectar SITMUN con LDAP, Active Directory o Apereo CAS (OpenID Connect)."
---

# Inicio de sesión: LDAP, Active Directory y CAS { #acceso-ldap-cas }

SITMUN siempre admite sus propias contraseñas. Además, el backend puede comprobar las de un directorio LDAP o Active Directory y ofrecer el acceso con uno o varios proveedores OpenID Connect, como Apereo CAS. Cada forma se activa con un perfil del backend.

## Configuraciones admitidas { #acceso-configuraciones }

| Configuración | Perfil que se añade | Cómo entra la persona |
| --- | --- | --- |
| Solo SITMUN | Ninguno | Usuario y contraseña en la pantalla de SITMUN |
| LDAP | `ldap` | La misma pantalla, con la contraseña del directorio |
| Active Directory | `ldap` | La misma pantalla, con el nombre de inicio de sesión de Windows |
| Apereo CAS u otro proveedor OpenID Connect | `oidc` | Un botón bajo el formulario lleva a la página del proveedor |
| Directorio y CAS a la vez | `ldap,oidc` | Las dos anteriores |

![Pantalla de inicio de sesión del visor: bajo «O inicia sesión con», el botón del proveedor](img/acceso-cas-boton.webp){ loading=lazy }

Al entrar con usuario y contraseña, SITMUN comprueba primero la contraseña guardada en SITMUN, si la hay. Si no es válida y hay un directorio, este la comprueba. Las contraseñas de SITMUN siguen funcionando en todas las configuraciones; así, el usuario `admin` puede entrar aunque el directorio o CAS no respondan.

En todas, el usuario tiene que existir en SITMUN: ver [Crear usuarios según la forma de acceso][crear-usuarios].

## Dónde se configura { #acceso-donde }

=== "Con Docker"

    En un `compose.override.yaml` junto a `compose.yaml`, en `environment` del servicio `backend`, con los ejemplos de esta página. `SPRING_PROFILES_ACTIVE` lleva el perfil de la base de datos (`postgres` u `oracle`) y el de la forma de acceso. Después se ejecuta `docker compose up -d --no-build`.

=== "Sin Docker"

    Las mismas variables, en el entorno del backend. `SPRING_PROFILES_ACTIVE` conserva los perfiles que ya tenía, por ejemplo `prod,postgres,ldap`.

## LDAP { #acceso-ldap }

```yaml
services:
  backend:
    environment:
      - SPRING_PROFILES_ACTIVE=postgres,ldap
      - SITMUN_AUTHENTICATION_LDAP_URL=ldap://ldap.example.org:389
      - SITMUN_AUTHENTICATION_LDAP_BASE_DN=dc=example,dc=org
      - SITMUN_AUTHENTICATION_LDAP_USER_DN_PATTERN=uid={0},ou=personas
```

- El patrón se completa con el nombre de usuario (`{0}`) y la base: `usuario1` se busca en `uid=usuario1,ou=personas,dc=example,dc=org`.
- El directorio comprueba la contraseña. SITMUN no la lee ni la guarda, y con el patrón no hace falta una cuenta de servicio.
- Si las entradas no se llaman como el nombre de usuario, o están en varias ramas, se usa una búsqueda como la de Active Directory.

## Active Directory { #acceso-active-directory }

Active Directory nombra cada entrada con el nombre completo (`CN=Nombre Apellidos`), así que SITMUN busca a la persona por su nombre de inicio de sesión. Para buscar hace falta una cuenta de servicio con permiso de lectura:

```yaml
services:
  backend:
    environment:
      - SPRING_PROFILES_ACTIVE=postgres,ldap
      - SITMUN_AUTHENTICATION_LDAP_URL=ldaps://dc1.example.org:636
      - SITMUN_AUTHENTICATION_LDAP_BASE_DN=dc=example,dc=org
      - SITMUN_AUTHENTICATION_LDAP_USER_SEARCH_FILTER=(sAMAccountName={0})
      - SITMUN_AUTHENTICATION_LDAP_USERNAME=cn=sitmun,cn=Users,dc=example,dc=org
      - SITMUN_AUTHENTICATION_LDAP_PASSWORD=<contraseña de la cuenta de servicio>
```

- `SITMUN_AUTHENTICATION_LDAP_USER_SEARCH_BASE` limita la búsqueda a una rama, por ejemplo `ou=Personal`. Es relativa a la base y opcional.
- Un dominio puede rechazar las contraseñas que llegan sin cifrar. Con `ldaps://`, el Java del backend tiene que confiar en el certificado del dominio.

## Apereo CAS y OpenID Connect { #acceso-cas }

SITMUN usa CAS como proveedor OpenID Connect, no con el protocolo propio de CAS. CAS necesita el módulo `cas-server-support-oidc`, que la imagen publicada de CAS no incluye.

En CAS se registra SITMUN como servicio OpenID Connect:

```json
{
  "@class": "org.apereo.cas.services.OidcRegisteredService",
  "clientId": "sitmun",
  "clientSecret": "<secreto>",
  "serviceId": "https://sitmun.example.org/backend/login/oauth2/code/cas",
  "name": "SITMUN",
  "id": 1,
  "bypassApprovalPrompt": true,
  "scopes": ["java.util.HashSet", ["openid", "profile", "email"]]
}
```

En SITMUN se indican las direcciones de CAS y adónde vuelve cada aplicación:

```yaml
services:
  backend:
    environment:
      - SPRING_PROFILES_ACTIVE=postgres,oidc
      - SITMUN_AUTHENTICATION_OIDC_FRONTENDREDIRECTURL=https://sitmun.example.org/viewer/#/callback
      - SITMUN_AUTHENTICATION_OIDC_FRONTENDREDIRECTURLVIEWER=https://sitmun.example.org/viewer/#/callback
      - SITMUN_AUTHENTICATION_OIDC_FRONTENDREDIRECTURLADMIN=https://sitmun.example.org/admin/#/callback
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_PROVIDERNAME=cas
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_DISPLAYNAME=Acceso corporativo
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_ISSUERURI=https://cas.example.org/cas/oidc
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_AUTHORIZATIONURI=https://cas.example.org/cas/oidc/oidcAuthorize
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_TOKENURI=https://cas.example.org/cas/oidc/oidcAccessToken
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_USERINFOURI=https://cas.example.org/cas/oidc/oidcProfile
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_JWKSETURI=https://cas.example.org/cas/oidc/jwks
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_CLIENTID=sitmun
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_CLIENTSECRET=<secreto>
      - SITMUN_AUTHENTICATION_OIDC_PROVIDERS_CAS_REDIRECTURI=https://sitmun.example.org/backend/login/oauth2/code/cas
```

- `DISPLAYNAME` es el texto del botón.
- La dirección de vuelta (`REDIRECTURI`) tiene que ser igual al `serviceId` de CAS.
- SITMUN busca al usuario por el dato `preferred_username` que envía el proveedor y, si no llega, por `sub`. CAS envía en los dos el nombre con el que se ha entrado.
- CAS se publica con HTTPS. Sin él, el navegador descarta una cookie de CAS y la persona vuelve a la pantalla de SITMUN sin haber entrado.
- El backend también llama a CAS, así que tiene que llegar a esas direcciones y confiar en su certificado.

## Comprobar la configuración { #acceso-comprobar }

1. `https://sitmun.example.org/backend/api/auth/enabled-methods` muestra las formas de acceso activas.
2. Entra con un usuario creado en SITMUN sin contraseña. Si entra, el directorio o CAS funcionan.
3. Si no entra, el registro del backend da más detalle con `LOGGING_LEVEL_ORG_SPRINGFRAMEWORK_SECURITY=DEBUG`. Se quita después: ese registro es muy extenso.

Los demás ajustes están en [sitmun-backend/README.md](https://github.com/sitmun/sitmun/blob/main/sitmun-backend/README.md).
