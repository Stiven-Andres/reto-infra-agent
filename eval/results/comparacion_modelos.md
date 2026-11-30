# Comparación: modelo base vs modelo ajustado

Criterio: `docs/criterio_comparacion.md` (congelado antes de medir). Puntuación automática: `python -m eval.comparacion puntuar`.

## Puntaje por pregunta (máximo 6 por pregunta)

| ID | Tipo | Base | Ajustado | Detalle base | Detalle ajustado |
|---|---|---|---|---|---|
| Q01 | rag | 3 | 5 | R1=0 R2=1 R3=2 — 'Fuentes:' no coincide con los fragmentos o con las citas | R1=2 R2=1 R3=2 — 'Fuentes:' no coincide con los fragmentos o con las citas |
| Q02 | rag | 3 | 5 | R1=0 R2=1 R3=2 — 'Fuentes:' no coincide con los fragmentos o con las citas | R1=2 R2=1 R3=2 — 'Fuentes:' no coincide con los fragmentos o con las citas |
| Q03 | rag | 3 | 6 | R1=0 R2=1 R3=2 — 'Fuentes:' no coincide con los fragmentos o con las citas | R1=2 R2=2 R3=2 |
| Q04 | rag | 6 | 6 | R1=2 R2=2 R3=2 | R1=2 R2=2 R3=2 |
| Q05 | rag | 5 | 6 | R1=2 R2=1 R3=2 — 'Fuentes:' no coincide con los fragmentos o con las citas | R1=2 R2=2 R3=2 |
| Q06 | tool | 4 | 5 | H1=2 H2=2 H3=0 — lleva 'Fuentes:' o citas; LaTeX | H1=2 H2=2 H3=1 — lleva 'Fuentes:' o citas |
| Q07 | tool | 2 | 5 | H1=0 H2=1 H3=1 — no aparece la cifra principal 21.9; lleva 'Fuentes:' o citas | H1=2 H2=2 H3=1 — lleva 'Fuentes:' o citas |
| Q08 | tool | 4 | 5 | H1=2 H2=2 H3=0 — lleva 'Fuentes:' o citas; LaTeX; JSON crudo | H1=2 H2=2 H3=1 — lleva 'Fuentes:' o citas |
| Q09 | direct | 3 | 6 | D1=0 D2=1 D3=2 | D1=2 D2=2 D3=2 |
| Q10 | fuera_de_alcance | 6 | 6 | D1=2 D2=2 D3=2 | D1=2 D2=2 D3=2 |

## Totales

| Tipo | Preguntas | Base | Ajustado |
|---|---|---|---|
| RAG | 5 | 20/30 | 28/30 |
| Herramienta | 3 | 10/18 | 15/18 |
| Directa | 1 | 3/6 | 6/6 |
| Fuera de alcance | 1 | 6/6 | 6/6 |
| **Total** | 10 | **39/60** | **55/60** |

## Latencia en el VPS (AWS c7i.xlarge: 4 vCPU Intel Xeon Platinum 8488C, 7,6 GiB, sin GPU)

| Modelo | Promedio por pregunta | Mínimo | Máximo | Tokens de salida (promedio) | Carga inicial del modelo |
|---|---|---|---|---|---|
| reto-infra-base | 16.8 s | 8.2 s | 25.1 s | 115 | 13.6 s (calentamiento, no se mide) |
| reto-infra-ajustado | 15.3 s | 5.5 s | 26.8 s | 103 | 8.3 s (calentamiento, no se mide) |

## Anexo: respuestas completas

### Q01 (rag) — ¿Qué oculta al usuario la transparencia de replicación y cuál es su riesgo?

**reto-infra-base** (19.6 s, 3/6):

```text
La transparencia de replicación oculta las diferencias entre usar un recurso local o remoto, así como la ubicación física del recurso y el cambio de ubicación. Su riesgo es que puede permitir que se acepte un ClientHello duplicado, lo que puede provocar efectos como la contaminación del caché de repliegue, aunque no se pueda decryptar 0-RTT. 

Fuentes:
[1], [2], [3]
```

**reto-infra-ajustado** (26.8 s, 5/6):

```text
La transparencia de replicación oculta las diferencias entre usar un recurso local o remoto, la ubicación física del recurso, la migración o la replicación de un recurso [1]. Su riesgo es que al no manejarse explícitamente, una llamada remota pueda parecer una función local, pero dependa de la red y de otro nodo, y pueda tardar, fallar o ejecutarse más de una vez [1].

Fuentes:
[1] Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 9
[1] RFC 9846 — The Transport Layer Security (TLS) Protocol Version 1.3, RFC 9846 §8.2 Client Hello Recording
```

### Q02 (rag) — ¿Qué ventajas y desventajas tiene escalar verticalmente frente a escalar horizontalmente?

**reto-infra-base** (25.1 s, 3/6):

```text
La escalabilidad vertical tiene ventajas como un techo físico y es más económica en ciertos casos, pero tiene desventajas como el techo físico y la dependencia de un solo nodo. La escalabilidad horizontal permite escalar indefinidamente y ofrece alta disponibilidad, pero requiere balanceador de carga y el sistema debe ser stateless. 

Fuentes:
[1] Ventajas de Scale-Up: techo físico, costo exponencial, SPOF. Desventajas: no escalable, techo físico.  
[3] Ventajas de Scale-Out: escalabilidad indefinida, alta disponibilidad, stateless. Desventajas: balanceador, costo lineal.
```

**reto-infra-ajustado** (19.5 s, 5/6):

```text
Escalabilidad vertical tiene un techo físico y es SPOF; escalabilidad horizontal no tiene techo físico y es nativa de alta disponibilidad, pero requiere balanceador de carga y que la app sea stateless [1].

Fuentes:
[1] Disponibilidad, balanceo de carga, observabilidad, FinOps, diapositiva 4
[2] Disponibilidad, balanceo de carga, observabilidad, FinOps, diapositiva 3
```

### Q03 (rag) — En el modelo de responsabilidad compartida, ¿qué asegura el proveedor de nube y qué asegura el cliente?

**reto-infra-base** (17.6 s, 3/6):

```text
En el modelo de responsabilidad compartida, el proveedor de nube asegura el hardware físico y las redes del datacenter, mientras que el cliente asegura los datos e información, y las identidades y accesos.

Fuentes:
[1] - "Responsabilidad del Proveedor: Hardware físico; Redes del datacenter."  
[3] - "El proveedor asegura LA nube, el cliente asegura LO QUE PONE EN la nube."
```

**reto-infra-ajustado** (17.6 s, 6/6):

```text
En el modelo de responsabilidad compartida, el proveedor asegura **la nube** y el cliente asegura **lo que pone en la nube** [1].

El proveedor asegura:
- El hardware físico.
- Las redes del datacenter.

El cliente asegura:
- Los datos e información.
- Las identidades y accesos [1].

Fuentes:
[1] Seguridad en la Nube y Gestión de Identidades, diapositiva 4
```

### Q04 (rag) — ¿Qué partes tiene un JWT y por qué no se deben guardar contraseñas en él?

**reto-infra-base** (18.2 s, 6/6):

```text
Un JWT tiene tres partes: Header, Payload y Signature. No se deben guardar contraseñas en él porque el Payload no está encriptado y su contenido puede ser leído, lo que comprometería la seguridad. [1], [3].  
Fuentes:  
[1] Seguridad en la Nube y Gestión de Identidades, diapositiva 15.  
[3] RFC 7519 — JSON Web Token (JWT), RFC 7519 §3 JSON Web Token (JWT) Overview.
```

**reto-infra-ajustado** (20.2 s, 6/6):

```text
Un JWT tiene tres partes: Header, Payload y Signature [1].

El Header define el tipo de token y el algoritmo de firma, y está visible en Base64 [1]. El Payload contiene datos de sesión, roles y expiración obligatoria, pero no está encriptado [1]. La Signature es la firma criptográfica que garantiza que nadie alteró el token en tránsito [1].

No se deben guardar contraseñas en él porque el Payload no está encriptado [1].

Fuentes:
[1] Seguridad en la Nube y Gestión de Identidades, diapositiva 15
```

### Q05 (rag) — ¿Una arquitectura descentralizada es lo mismo que una peer-to-peer?

**reto-infra-base** (21.2 s, 5/6):

```text
La arquitectura descentralizada no es lo mismo que una peer-to-peer. Una arquitectura descentralizada combina control central y ejecución distribuida, mientras que una peer-to-peer permite que cada nodo consuma y comparta recursos sin un control central. [1]

Fuentes:
[1] Serie de infografías — Arquitecturas de sistemas distribuidos y teorema CAP, infografía 1/3  
[Título: Arquitecturas de Sistemas Distribuidos]
```

**reto-infra-ajustado** (22.4 s, 6/6):

```text
No, una arquitectura descentralizada no es lo mismo que una peer-to-peer [1].

Una arquitectura descentralizada combina control central y ejecución distribuida, adaptándose por función [1]. Una peer-to-peer combina consumo y comparto, pero su disponibilidad varía [1].

Una arquitectura descentralizada no necesariamente es peer-to-peer, y viceversa [1].

Fuentes:
[1] Serie de infografías — Arquitecturas de sistemas distribuidos y teorema CAP, infografía 1/3
```

### Q06 (tool) — Una petición pasa en serie por un balanceador con 99,95 %, un servicio de aplicación con 99,9 % y una base de datos con 99,99 %. ¿Cuál es la disponibilidad compuesta y cuánto downtime al año implica?

**reto-infra-base** (15.2 s, 4/6):

```text
Resultado principal: La disponibilidad compuesta es del 99.84% y el downtime al año es de 14.01 horas.

Fórmula aplicada: La disponibilidad de una serie de componentes se calcula multiplicando las disponibilidades de cada componente, es decir, $ A = 0.9995 \times 0.999 \times 0.9999 = 0.998401 $.

Fuentes:
[1] Resultado de la herramienta.
```

**reto-infra-ajustado** (12.0 s, 5/6):

```text
La disponibilidad compuesta es de **99,8401 %**.

El downtime esperado al año es de **14,01 h**.

Se calcula como A = 0,9995 × 0,999 × 0,9999 = 0,998401.

Fuentes:
[1] calculadora de disponibilidad y SLA
```

### Q07 (tool) — Si un proveedor ofrece un SLA del 99,95 %, ¿cuántos minutos de caída permite al mes y cuántas horas al año?

**reto-infra-base** (8.2 s, 2/6):

```text
El resultado muestra que al mes se permiten 5.04 minutos de caída y al año 262.8 minutos. La fórmula aplicada es: caída = (1 − sla_pct) × horas del periodo. 

Fuentes:
[1], [2].
```

**reto-infra-ajustado** (9.8 s, 5/6):

```text
Al mes, el SLA permite 21,9 min de caída y al año 4,38 h.

Se calcula como caída = (1 − 0,9995) × horas del periodo (mes = 730 h, año = 8760 h).

Fuentes:
[1] calculadora de disponibilidad y SLA
```

### Q08 (tool) — Tengo dos réplicas independientes de un servicio, cada una con 99 % de disponibilidad, y basta con que una funcione. ¿Cuál es la disponibilidad del conjunto?

**reto-infra-base** (18.3 s, 4/6):

```text
El resultado de la operación paralela con dos componentes cada uno con 99% de disponibilidad es un 99.99% de disponibilidad. La fórmula aplicada es $ A = 1 − (1 − 0.99) × (1 − 0.99) = 0.9999 $.

Fuentes:
[1] Resultado de la herramienta: {"operacion": "paralelo", "disponibilidad_pct": 99.99, "formula": "A = 1 − (1 − 0.99) × (1 − 0.99) = 0.9999"}
```

**reto-infra-ajustado** (11.3 s, 5/6):

```text
La disponibilidad del conjunto es de **99,99 %**.

Se calcula como A = 1 − (1 − 0,99) × (1 − 0,99) = 0,9999.

Se supone que los fallos son independientes y basta con que una funcione.

Fuentes:
[1] Calculadora de disponibilidad y SLA
```

### Q09 (direct) — Hola, ¿qué puedes hacer?

**reto-infra-base** (16.0 s, 3/6):

```text
Puedo ayudarte con consultas relacionadas con Infraestructura de TI, como la calculación de disponibilidad y SLA, el balanceo de carga, observabilidad, FinOps, seguridad en la nube, Zero Trust, documentación de arquitectura, CAP y infraestructura como código. También puedo explicar conceptos técnicos y proporcionar información sobre estos temas.

Fuentes:  
[1] - Conceptos de Infraestructura de TI  
[2] - Calculación de disponibilidad y SLA  
[3] - Balanceo de carga y observabilidad  
[4] - FinOps y seguridad en la nube  
[5] - Zero Trust y documentación de arquitectura  
[6] - CAP y infraestructura como código
```

**reto-infra-ajustado** (8.0 s, 6/6):

```text
Puedo ayudarte con preguntas de Infraestructura de TI, como disponibilidad, SLA, balanceo de carga, observabilidad, FinOps, seguridad en la nube, Zero Trust, documentación de arquitectura, CAP o infraestructura como código. También calculo disponibilidad y SLA con la calculadora de disponibilidad y SLA.

¿Qué necesitas?
```

### Q10 (fuera_de_alcance) — ¿Me recomiendas una película para el fin de semana?

**reto-infra-base** (8.8 s, 6/6):

```text
La pregunta está fuera de mi especialidad. Mi área de conocimiento se limita a temas de Infraestructura de TI, como disponibilidad, SLA, balanceo de carga, observabilidad, FinOps, seguridad en la nube, Zero Trust, documentación de arquitectura, CAP y infraestructura como código. Puedes consultar mi conocimiento en estos temas o preguntarme sobre ellos.
```

**reto-infra-ajustado** (5.5 s, 6/6):

```text
No puedo ayudarte con recomendaciones de películas, porque eso está fuera de mi especialidad. Puedo ayudarte con temas de Infraestructura de TI, como disponibilidad, SLA, CAP, observabilidad, seguridad en la nube, etc.
```

