---
id: C3
titulo: Seguridad en la Nube y Gestión de Identidades
fuente: corpus/curso/C3_seguridad_nube_identidades.pdf
metodo: transcripción manual de diapositivas en imagen (texto literal; los diagramas se describen solo con sus etiquetas)
---

<!-- Convenciones: el texto va literal. Los comentarios HTML como este son notas de revisión y NO se indexan. -->

## Diapositiva 1 — Seguridad en la Nube y Gestión de Identidades

Seguridad en la Nube y Gestión de Identidades.
Infraestructura Cloud y On-Premise: El Caso BancaMiaColombia.
Ingeniería de Sistemas — 2026 | Arquitectura de Ciberseguridad.

<!-- La ilustración tiene etiquetas decorativas en inglés (Cloud Node Matrix, On-Premise Data Center, Dedicated Connection, Network Servers, Identity Management Hub, Global Security Framework); no se transcriben. -->

## Diapositiva 2 — Por qué esto importa ahora mismo

El perímetro físico ha muerto. La identidad es el nuevo vector de ataque principal.

- 95% de los equipos reportan brechas críticas de habilidades.
- 88% sufrieron incidentes por falta de talento.
- 36% demandan habilidades en Seguridad Cloud como prioridad.

Fuente: Estudio de Fuerza Laboral de Ciberseguridad ISC2, 2025.

## Diapositiva 3 — BancaMiaColombia: Nuestro Caso de Estudio

Ecosistema híbrido: core bancario aislado y canales digitales ágiles en la nube.

ON-PREMISE (Físico): Core Bancario. Transacciones y cuentas. Motor de riesgo crediticio. Infraestructura aislada (Air-gapped) con biometría.

CLOUD (Nube Pública): Azure (IaaS): Portal Web y App Backend. AWS RDS (PaaS): Base de datos analítica. M365 (SaaS): Colaboración interna.

Entre ambos entornos: Sincronización Bidireccional.

Escala: 1.200 empleados | 600.000 clientes | 80.000 tx/día.

## Diapositiva 4 — Modelo de Responsabilidad Compartida

La regla de oro: El proveedor asegura LA nube, el cliente asegura LO QUE PONE EN la nube.

Responsabilidad del Cliente: Datos e información; Identidades y accesos.
Responsabilidad del Proveedor: Hardware físico; Redes del datacenter.

## Diapositiva 5 — Responsabilidad según el Modelo de Servicio

Cómo se desplaza la línea divisoria en BancaMiaColombia.

| Capa | IaaS (Azure VMs) | PaaS (AWS RDS) | SaaS (Microsoft 365) |
|---|---|---|---|
| 1 | Datos | Datos | Datos e Identidad |
| 2 | Aplicaciones (App) | Aplicaciones (App) | Aplicaciones (App) |
| 3 | Sistema Operativo (OS) | Sistema Operativo (OS) | Sistema Operativo (OS) |
| 4 | Hypervisor | Hypervisor | Hypervisor |
| 5 | Hypervisor | Hypervisor | Hypervisor |
| 6 | Hardware | Hardware | Hardware |

- IaaS (Azure VMs) — Cliente gestiona: Sistema Operativo, Apps, Datos.
- PaaS (AWS RDS) — Cliente gestiona: Permisos de tabla, Cifrado, Datos.
- SaaS (Microsoft 365) — Cliente gestiona: Identidades, DLP, Datos.

<!-- nota de transcripción: la diapositiva repite "Hypervisor" en dos filas de cada columna; se transcribe tal cual. En la imagen, las capas en azul claro (gestionadas por el cliente) son: IaaS = Datos, App, OS; PaaS = Datos, App; SaaS = Datos e Identidad. -->

## Diapositiva 6 — Las 4 Responsabilidades que NUNCA se delegan

Sin importar el modelo, el banco siempre responde ante la ley y los clientes por estos pilares.

1. Datos: Confidencialidad e integridad total.
2. Identidades: Accesos y credenciales únicas.
3. Configuración: Postura de seguridad y ajustes por defecto.
4. Cumplimiento: SFC, PCI DSS, Ley 1581.

## Diapositiva 7 — IAM - Gestión de Identidades y Accesos

Quién eres y qué puedes hacer dentro de BancaMiaColombia.

- Usuarios: Credenciales individuales, nunca compartidas.
- Grupos: Colecciones por área (ej. Grupo "Cajeros").
- Roles: Permisos temporales asumidos por servicios.
- Políticas: Reglas granulares de qué y cómo se puede acceder.

## Diapositiva 8 — Principio de Menor Privilegio (Least Privilege)

Cada identidad accede solo a lo estrictamente necesario para su función. Nada más.

Acceso Total (Riesgo Crítico): Bomba de tiempo regulatoria y operativa.
Filtrado Granular: Solo transacciones de sucursal.
Filtrado Granular: Límite máximo de $5.000.000.
Filtrado Granular: Permiso exclusivo de lectura/escritura.
Resultado: Acceso de Cajero (Seguro).

<!-- nota de transcripción: en la imagen el último filtro se lee "lecturalescritura"; se transcribe como "lectura/escritura". -->

## Diapositiva 9 — Modelos de Control de Acceso: RBAC vs ABAC

De la identidad estática a la decisión dinámica contextual.

RBAC (Basado en Roles):
- Evaluación: Quién eres.
- Mecánica: Eres 'Cajero', luego pasas.
- Riesgo: Funciona en cualquier lugar si la clave es robada.

ABAC (Basado en Atributos):
- Evaluación: Contexto dinámico.
- Mecánica: 'Cajero' + Lunes 8 AM + Dispositivo corporativo limpio.
- Ventaja: Bloquea contextos anómalos automáticamente.

Atributos ilustrados en ABAC: 08:00 AM; Oficina Corporativa; Dispositivo Limpio.

## Diapositiva 10 — IAM en Híbrido: Active Directory y Azure Entra ID

Federación de identidades para evitar el caos de contraseñas múltiples.

Active Directory (On-Premise): Controla servidores físicos e impresoras. Autenticación Kerberos.
Azure Entra ID (Cloud): Controla Azure VMs, M365, AWS. Autenticación OAuth 2.0 / SAML 2.0.
Conexión entre ambos: Azure AD Connect, con sincronización en tiempo real.

## Diapositiva 11 — Autenticación y Autorización

Son dos procesos secuenciales, nunca intercambiables.

Paso 1: Autenticación (¿Quién eres?). Valida la identidad del usuario. Mecanismo: Contraseñas, Biometría, MFA, Passkeys.
Paso 2: Autorización (¿Qué puedes hacer?). Valida los permisos de acceso tras la identificación. Mecanismo: Políticas IAM, OAuth 2.1, Tokens JWT. Resultado: Permitido o Bloqueado.

## Diapositiva 12 — MFA: Factores y Tipos en Infraestructura Bancaria

The Architectural Sign-off. El estándar mínimo aceptable, exigido por PCI DSS v4.0.

- Nivel Básico (Desaconsejado): SMS / Email: Vulnerable a SIM swapping.
- Nivel Medio (Estándar): TOTP / Push: Authenticator. Vulnerable a fatiga.
- Nivel Alto (Dispositivo Físico): YubiKey / Smartcards: Resistente a phishing remoto.
- Nivel Máximo (Sin Contraseña): Passkeys FIDO2: Inmune por diseño.

## Diapositiva 13 — Passkeys FIDO2: El Futuro de la Autenticación

Eliminan el secreto compartido: nada que phishear, nada que adivinar.

69% de adopción de usuarios a nivel global (2025).

- Criptografía Asimétrica: El dispositivo genera un par de claves. La privada nunca sale del chip TPM.
- Autenticación Local: El usuario aprueba la firma criptográfica usando su biometría local o PIN.
- Sincronización vs Hardware bound: Sincronizadas para clientes, hardware físico para administradores del banco.

## Diapositiva 14 — OAuth 2.0 y la Evolución hacia OAuth 2.1

Autorización delegada segura: un sistema accede a otro sin compartir contraseñas.

Los 4 Roles Clave:
1. Resource Owner (Usuario).
2. Client (App solicitante).
3. Authorization Server (Azure Entra ID).
4. Resource Server (API del Banco).

Actualizaciones Críticas en OAuth 2.1:
- PKCE obligatorio para todos los clientes.
- Flujo Implicit completamente eliminado por inseguro.
- Tokens prohibidos en URLs (solo en headers Authorization).

## Diapositiva 15 — JWT: Estructura y Propiedades del Token

JSON Web Token: Autocontenido, verificable y con expiración obligatoria.

- Header (Encabezado): Define el tipo de token y el algoritmo de firma. Visible en Base64.
- Payload (Claims): Datos de sesión, roles y expiración obligatoria. ¡NO está encriptado! Nunca incluir contraseñas.
- Signature (Firma): Firma criptográfica que garantiza que nadie alteró el token en tránsito.

## Diapositiva 16 — Zero Trust Architecture (ZTA)

El fin del perímetro de red tradicional.

El Paradigma Obsoleto: Castillo y Foso.
- Premisa: Si estás dentro de la red corporativa, eres confiable.
- Fallo: El movimiento lateral es ilimitado si se cruza la VPN.

El Nuevo Estándar: NIST SP 800-207.
- Premisa: Nunca confíes, siempre verifica.
- Solución: Autenticación individual por recurso y sesión, sin importar la ubicación física.

## Diapositiva 17 — Los 7 Principios de Zero Trust según NIST

Las reglas inquebrantables de la arquitectura sin confianza implícita.

Principios NIST SP 800-207:
1. Todo es un recurso (laptop, API, BD).
2. Comunicación siempre cifrada.
3. Acceso otorgado por sesión individual.
4. Decisiones dinámicas y contextuales.
5. Autenticación/autorización estricta siempre.
6. Monitoreo continuo de postura del dispositivo.
7. Recolección de telemetría constante.

## Diapositiva 18 — Los 5 Pilares de CISA ZTMM v2.0

Modelo de madurez para implementación estructural en un banco.

- Identidad — ¿Quién entra? MFA y Passkeys.
- Dispositivos — ¿Con qué equipo? Parches al día y disco cifrado.
- Redes — ¿Desde dónde? Microsegmentación estricta.
- Aplicaciones — ¿A qué servicio? Autorización granular inyectada.
- Datos — ¿Qué información? Cifrado y DLP.

## Diapositiva 19 — Contención del Daño: Microsegmentación y JIT

Architectural Sign-off. Técnicas para aislar ataques y limitar la exposición.

Microsegmentación: Dividir la red en zonas diminutas. Un compromiso en el servidor de correo no permite movimiento lateral hacia el core bancario. (Ilustración: Movimiento lateral bloqueado.)

Acceso Just-In-Time (JIT): El fin de los superusuarios permanentes. Permisos elevados otorgados solo por horas bajo aprobación, auto-revocables al vencer el tiempo. (Ilustración: Acceso temporal.)

## Diapositiva 20 — Zero Trust vs VPN en BancaMiaColombia

Architectural Sign-off. De confiar en la red a a verificar cada solicitud de manera individual.

Modelo VPN Clásico: El usuario remoto se conecta a la VPN. Recibe una IP interna. Tiene acceso indiscriminado a la intranet bancaria.

Modelo ZTA: El usuario remoto no entra a la red entera. El Gateway ZTNA valida su MFA y estado del equipo, otorgando acceso exclusivo a una sola aplicación. Etapas del Gateway ZTNA: Validación MFA; Estado del equipo; Verificación continua. Resultado: Aplicación exclusiva; Acceso denegado al resto; Segmentos aislados.

<!-- nota de transcripción: el subtítulo dice literalmente "a a verificar" (palabra repetida en la diapositiva). -->

## Diapositiva 21 — Cifrado en Tránsito y en Reposo

Protección criptográfica incluso si el medio físico es comprometido.

Datos en Tránsito (La Red). Estándar: TLS 1.3.
- Elimina algoritmos obsoletos.
- Handshake más veloz de 1-RTT.
- Forward Secrecy obligatorio.

Datos en Reposo (El Almacenamiento). Estándar: AES-256.
- Protege bases de datos RDS y S3.
- Un backup sin cifrar es la mayor vulnerabilidad de una infraestructura.
