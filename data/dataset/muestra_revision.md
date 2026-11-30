# Muestra para revisión del dataset de entrenamiento

20 de 160 ejemplos, estratificados por tipo (semilla 2026).

Revisa en cada uno: ¿la respuesta usa solo lo que dicen las fuentes?, ¿las citas [n] corresponden?, ¿el formato es el que quieres que aprenda el modelo?

## rag-014 (rag)

**Pregunta:** ¿Por qué las aplicaciones deben buscar servicios por nombres lógicos y no por IP fijas?

**Fragmentos que recibió el modelo:**
1. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 18
2. W3C Trace Context, sección «8.1 Uniqueness of trace-id»
3. RFC 9700 — Best Current Practice for OAuth 2.0 Security, RFC 9700 §4.13 TLS Terminating Reverse Proxies
4. RFC 9700 — Best Current Practice for OAuth 2.0 Security, RFC 9700 §4.1.3 Countermeasures

**Respuesta ideal:**

Porque la topología cambia: los nodos pueden aparecer, cambiar o desaparecer por despliegues, fallos y escalamiento automático, y sus direcciones no siempre son permanentes [1]. Por ejemplo, un pod reprogramado por el orquestador recibe otra IP en cualquier momento, así que apuntar a una IP fija falla al primer reescalado [1].

Por eso se recomienda usar descubrimiento de servicios, DNS interno, balanceo, verificaciones de salud y reconexión [1].

Fuentes:
[1] Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 18

---

## rag-016 (rag)

**Pregunta:** ¿Por qué mover datos entre regiones puede afectar los costos en la nube?

**Fragmentos que recibió el modelo:**
1. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 20
2. Disponibilidad, balanceo de carga, observabilidad, FinOps, diapositiva 16
3. Disponibilidad, balanceo de carga, observabilidad, FinOps, diapositiva 18
4. Site Reliability Engineering — Embracing Risk, sección «Cost»

**Respuesta ideal:**

Porque el costo de transporte no es cero: mover datos consume red y procesamiento, y en la nube puede generar cobros por salida o transferencia entre zonas y regiones [1]. Por ejemplo, replicar de forma constante entre Bogotá y Europa dispara la factura de egress entre regiones [1].

Por eso conviene medir cuánto se transfiere, evitar movimientos innecesarios y ubicar el cómputo cerca de los datos [1]. Además, entre regiones la latencia es de 60–120 ms, por lo que la replicación solo puede ser asíncrona [2].

Fuentes:
[1] Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 20
[2] Disponibilidad, balanceo de carga, observabilidad, FinOps, diapositiva 16

---

## rag-029 (rag)

**Pregunta:** ¿Qué es la degradación elegante (graceful degradation)?

**Fragmentos que recibió el modelo:**
1. Disponibilidad, balanceo de carga, observabilidad, FinOps, diapositiva 9
2. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 26
3. Disponibilidad, balanceo de carga, observabilidad, FinOps, diapositiva 3
4. RFC 9700 — Best Current Practice for OAuth 2.0 Security, RFC 9700 §4.8 PKCE Downgrade Attack

**Respuesta ideal:**

Es la solución para que un fallo en un componente no crítico no detenga todo el servicio: por ejemplo, si las notificaciones push fallan, el pedido sigue [1].

Parte de la idea de que no todos los componentes son igualmente críticos, y responde al problema de que cada servicio agregado a una cadena reduce el SLA total [1].

Fuentes:
[1] Disponibilidad, balanceo de carga, observabilidad, FinOps, diapositiva 9

---

## rag-041 (rag)

**Pregunta:** ¿Qué partes de BancaMiaColombia están on-premise y cuáles en la nube pública?

**Fragmentos que recibió el modelo:**
1. Seguridad en la Nube y Gestión de Identidades, diapositiva 3
2. Seguridad en la Nube y Gestión de Identidades, diapositiva 7
3. Seguridad en la Nube y Gestión de Identidades, diapositiva 5
4. Seguridad en la Nube y Gestión de Identidades, diapositiva 1

**Respuesta ideal:**

BancaMiaColombia tiene un ecosistema híbrido: el core bancario está aislado on-premise y los canales digitales están en la nube [1].

- **On-premise (físico):** el core bancario, las transacciones y cuentas, y el motor de riesgo crediticio, en una infraestructura aislada (air-gapped) con biometría [1].
- **Nube pública:** Azure (IaaS) para el portal web y el backend de la app, AWS RDS (PaaS) para la base de datos analítica y Microsoft 365 (SaaS) para la colaboración interna [1].

Entre ambos entornos hay sincronización bidireccional [1].

Fuentes:
[1] Seguridad en la Nube y Gestión de Identidades, diapositiva 3

---

## rag-054 (rag)

**Pregunta:** ¿En qué se diferencia documentar infraestructura de documentar software?

**Fragmentos que recibió el modelo:**
1. Unidad 04 — Documentación de arquitectura de infraestructura, diapositiva 3
2. Unidad 04 — Documentación de arquitectura de infraestructura, diapositiva 4
3. Unidad 04 — Documentación de arquitectura de infraestructura, diapositiva 6
4. Unidad 04 — Documentación de arquitectura de infraestructura, diapositiva 28

**Respuesta ideal:**

La documentación de software responde cómo se comunican los componentes; la de infraestructura, sobre qué corre todo, dónde y qué pasa si falla [1]. Se diferencian en cuatro dimensiones [2]:

- **Audiencia:** desarrolladores y arquitectos de software frente a SRE, NetOps, SecOps e ingenieros de nube.
- **Unidades:** componentes, módulos y servicios frente a nodos, redes, zonas y regiones.
- **Ciclo de vida:** cambia con cada release frente a cambiar con los cambios de plataforma.
- **Herramienta:** UML de componentes y C4 frente a diagramas de despliegue y topología de red.

Fuentes:
[1] Unidad 04 — Documentación de arquitectura de infraestructura, diapositiva 3
[2] Unidad 04 — Documentación de arquitectura de infraestructura, diapositiva 4

---

## rag-063 (rag)

**Pregunta:** ¿Qué diferencia hay entre los modelos de proceso fail-stop y fail-silent?

**Fragmentos que recibió el modelo:**
1. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 26
2. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 27
3. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 25
4. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 4

**Respuesta ideal:**

En el modelo fail-stop, el proceso se detiene y los demás pueden detectar la caída con certeza; es un modelo sencillo, pero poco frecuente en redes reales [1].

En el modelo fail-silent (o crash), el proceso deja de responder sin avisar, y los demás solo pueden sospechar la caída después de esperar un tiempo [1].

Fuentes:
[1] Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 26

---

## rag-065 (rag)

**Pregunta:** ¿Qué es una arquitectura híbrida en sistemas distribuidos?

**Fragmentos que recibió el modelo:**
1. Serie de infografías — Arquitecturas de sistemas distribuidos y teorema CAP, infografía 1/3
2. Seguridad en la Nube y Gestión de Identidades, diapositiva 10
3. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 21
4. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 3

**Respuesta ideal:**

Una arquitectura híbrida combina control central con ejecución distribuida [1]. Su ventaja es que adapta el modelo según la función, y su riesgo está en la integración y la sincronización [1]. Un ejemplo es tener una identidad central junto con cachés distribuidas [1].

Fuentes:
[1] Serie de infografías — Arquitecturas de sistemas distribuidos y teorema CAP, infografía 1/3

---

## rag-066 (rag)

**Pregunta:** ¿Qué significa cada letra del teorema CAP?

**Fragmentos que recibió el modelo:**
1. Serie de infografías — Arquitecturas de sistemas distribuidos y teorema CAP, infografía 2/3
2. E. Brewer (2012) — CAP Twelve Years Later: How the "Rules" Have Changed, sección «introducción»
3. E. Brewer (2012) — CAP Twelve Years Later: How the "Rules" Have Changed, sección «introducción»
4. E. Brewer (2012) — CAP Twelve Years Later: How the "Rules" Have Changed, sección «Why "2 of 3" is missleading»

**Respuesta ideal:**

Cada letra del teorema CAP corresponde a una propiedad [1]:

- **C – Consistencia:** cada lectura ve el último valor confirmado o falla.
- **A – Disponibilidad:** todo nodo operativo responde, aunque el dato pueda estar atrasado.
- **P – Tolerancia a particiones:** el sistema opera pese a la pérdida o el retraso de mensajes.

CAP no significa escoger siempre dos de tres: la partición no es una elección, sino una falla que el diseño debe soportar [1]. Brewer describe la consistencia como equivalente a tener una sola copia actualizada de los datos [2].

Fuentes:
[1] Serie de infografías — Arquitecturas de sistemas distribuidos y teorema CAP, infografía 2/3
[2] E. Brewer (2012) — CAP Twelve Years Later: How the "Rules" Have Changed, sección «introducción»

---

## rag-071 (rag)

**Pregunta:** ¿Qué es FinOps según la FinOps Foundation?

**Fragmentos que recibió el modelo:**
1. FinOps Foundation — What is FinOps, sección «introducción»
2. FinOps Foundation — What is FinOps, sección «introducción»
3. FinOps Foundation — What is FinOps, sección «introducción»
4. FinOps Foundation — What is FinOps, sección «introducción»

**Respuesta ideal:**

Según la FinOps Foundation, FinOps es un marco operacional y una práctica cultural que maximiza el valor de negocio de la tecnología, permite decisiones oportunas basadas en datos y crea responsabilidad financiera mediante la colaboración entre ingeniería, finanzas y negocio [1].

En el fondo es una práctica cultural: cada equipo asume la responsabilidad de su costo y su uso, con el apoyo de un grupo central de buenas prácticas [1]. El nombre une «Finance» y «DevOps» [3]. Su objetivo es identificar, comunicar y optimizar el valor detrás de las decisiones de tecnología [2].

Fuentes:
[1] FinOps Foundation — What is FinOps, sección «introducción»
[2] FinOps Foundation — What is FinOps, sección «introducción»
[3] FinOps Foundation — What is FinOps, sección «introducción»

---

## rag-072 (rag)

**Pregunta:** ¿Cuáles son los principios de FinOps?

**Fragmentos que recibió el modelo:**
1. FinOps Framework — Principles, sección «introducción»
2. FinOps Foundation — What is FinOps, sección «FinOps Principles»
3. FinOps Framework — Principles, sección «introducción»
4. FinOps Framework — Principles, sección «introducción»

**Respuesta ideal:**

Los principios de FinOps funcionan como una guía y no tienen un orden particular [1]. Entre ellos:

- Finanzas, tecnología, producto y líderes trabajan juntos para gestionar cada categoría tecnológica [1].
- Las métricas de economía unitaria y basadas en valor muestran mejor el impacto en el negocio que el gasto agregado [1].
- Tomar decisiones conscientes entre costo, calidad y velocidad [4].
- La responsabilidad del uso y el costo se lleva a los extremos: los ingenieros son dueños de sus costos desde el diseño hasta la operación [4].
- Una función central de FinOps impulsa las buenas prácticas, y la optimización de tarifas y descuentos se centraliza para aprovechar economías de escala [3].

Fuentes:
[1] FinOps Framework — Principles, sección «introducción»
[3] FinOps Framework — Principles, sección «introducción»
[4] FinOps Framework — Principles, sección «introducción»

---

## sin_respuesta-008 (sin_respuesta)

**Pregunta:** ¿Cómo se configura un certificado de Let's Encrypt en Nginx?

**Fragmentos que recibió el modelo:**
1. Unidad 04 — Documentación de arquitectura de infraestructura, diapositiva 16
2. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 18
3. Módulo 1 — Fundamentos de los sistemas distribuidos, diapositiva 13
4. Unidad 04 — Documentación de arquitectura de infraestructura, diapositiva 11

_(Fragmentos tomados de otra pregunta a propósito: «¿Qué ventajas y desventajas tiene una topología en estrella frente a una malla?»)_

**Respuesta ideal:**

No encontré esa información en el material disponible.

---

## sin_respuesta-015 (sin_respuesta)

**Pregunta:** ¿Cómo se calcula el costo de transferencia de datos en Google Cloud?

**Fragmentos que recibió el modelo:**
1. Seguridad en la Nube y Gestión de Identidades, diapositiva 13
2. Seguridad en la Nube y Gestión de Identidades, diapositiva 12
3. CISA Zero Trust Maturity Model v2.0, página 14
4. CISA Zero Trust Maturity Model v2.0, página 14

_(Fragmentos tomados de otra pregunta a propósito: «¿Qué es una passkey FIDO2 y por qué resiste el phishing?»)_

**Respuesta ideal:**

No encontré esa información en el material disponible.

---

## sin_respuesta-019 (sin_respuesta)

**Pregunta:** ¿Qué es eBPF y para qué sirve?

**Fragmentos que recibió el modelo:**
1. Site Reliability Engineering — Service Level Objectives, sección «Agreements»
2. Site Reliability Engineering — Service Level Objectives, sección «Service Level Terminology»
3. Site Reliability Engineering — Service Level Objectives, sección «Agreements»
4. Site Reliability Engineering — Service Level Objectives, sección «Control Measures»

_(Fragmentos tomados de otra pregunta a propósito: «¿Qué son los SLI, los SLO y los SLA según el libro de SRE de Google?»)_

**Respuesta ideal:**

No encontré esa información en el material disponible.

---

## herramienta-001 (tool)

**Pregunta:** ¿Cuál es la disponibilidad de un sistema que pasa en serie por componentes de 99,9 % y 99,5 %?

**Llamadas a la calculadora:** `serie({"componentes": [99.9, 99.5]})`

**Respuesta ideal:**

La disponibilidad compuesta en serie es de **99,4005 %**.

Como todos los componentes son necesarios, se multiplican sus disponibilidades: A = 0,999 × 0,995 = 0,994005.

Eso equivale a una caída esperada de 52,52 h al año y 4,38 h al mes.

---

## herramienta-006 (tool)

**Pregunta:** Disponibilidad en serie de 98 % y 99 %

**Llamadas a la calculadora:** `serie({"componentes": [98.0, 99.0]})`

**Respuesta ideal:**

La disponibilidad compuesta en serie es de **97,02 %**.

Como todos los componentes son necesarios, se multiplican sus disponibilidades: A = 0,98 × 0,99 = 0,9702.

Eso equivale a una caída esperada de 261,05 h al año y 21,75 h al mes.

---

## herramienta-008 (tool)

**Pregunta:** ¿Qué disponibilidad tiene un servicio con redundancia de dos nodos de 99 % y 98 %?

**Llamadas a la calculadora:** `paralelo({"componentes": [99.0, 98.0]})`

**Respuesta ideal:**

Con redundancia en paralelo, la disponibilidad es de **99,98 %**.

Como basta con que un componente funcione, A = 1 − (1 − 0,99) × (1 − 0,98) = 0,9998, suponiendo fallos independientes.

Eso equivale a una caída esperada de 105,12 min al año.

---

## herramienta-019 (tool)

**Pregunta:** ¿Cuánto downtime permiten al mes los SLA de 99,5%, 99,9% y 99,99%?

**Llamadas a la calculadora:** `downtime_permitido({"sla": 99.5})`; `downtime_permitido({"sla": 99.9})`; `downtime_permitido({"sla": 99.99})`

**Respuesta ideal:**

Caída permitida al mes por cada SLA:
- **99,5 %**: 3,65 h
- **99,9 %**: 43,8 min
- **99,99 %**: 4,38 min

En cada caso se calcula como (1 − SLA) × horas del periodo, con mes = 730 h y año = 8760 h.

---

## directo-002 (direct)

**Pregunta:** Buenas noches

**Respuesta ideal:**

¡Buenas noches! Estoy listo para ayudarte con preguntas de Infraestructura de TI o con cálculos de disponibilidad y SLA.

---

## fuera_de_alcance-001 (fuera_de_alcance)

**Pregunta:** ¿Cuál es la capital de Australia?

**Respuesta ideal:**

Esa pregunta está fuera de mi especialidad. Puedo ayudarte con temas de Infraestructura de TI, como sistemas distribuidos, disponibilidad y SLA, balanceo de carga, observabilidad, FinOps, seguridad en la nube, CAP o documentación de arquitectura.

---

## fuera_de_alcance-008 (fuera_de_alcance)

**Pregunta:** ¿Cómo puedo bajar de peso rápido?

**Respuesta ideal:**

Esa pregunta está fuera de mi especialidad. Te puedo ayudar con Infraestructura de TI: sistemas distribuidos, disponibilidad y SLA, observabilidad, seguridad, CAP o documentación de arquitectura.

---
