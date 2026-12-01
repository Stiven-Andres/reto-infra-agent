---
id: C6
titulo: Serie de infografías — Arquitecturas de sistemas distribuidos y teorema CAP
fuente: corpus/curso/C6_*.webp (1/3 transcrita de una imagen que no está en el repositorio)
metodo: transcripción manual de infografías (texto literal; los diagramas se describen solo con sus etiquetas)
---

<!-- Convenciones: el texto va literal. Los comentarios HTML como este son notas de revisión y NO se indexan. -->

## Infografía 1/3 — Arquitecturas de Sistemas Distribuidos

¿Dónde reside el control y cómo colaboran los nodos?

CENTRALIZADA:
- Control en un centro lógico.
- Ventaja: gobierno simple.
- Riesgo: punto único de falla.
- Ejemplo: sistema institucional único.

DESCENTRALIZADA:
- Autonomía local entre varios centros.
- Ventaja: resiliencia.
- Riesgo: coordinación compleja.
- Ejemplo: sedes federadas.

PEER-TO-PEER (P2P):
- Cada par consume y comparte.
- Ventaja: distribuye la carga.
- Riesgo: disponibilidad variable.
- Ejemplo: distribución de archivos.

HÍBRIDA:
- Combina control central y ejecución distribuida.
- Ventaja: adapta el modelo por función.
- Riesgo: integración y sincronización.
- Ejemplo: identidad central + cachés.

No confundir: descentralizada ≠ necesariamente P2P.

## Infografía 2/3 — Teorema CAP

¿Qué ocurre cuando la red se divide?

- C – Consistencia: Cada lectura ve el último valor confirmado o falla.
- A – Disponibilidad: Todo nodo operativo responde, aunque el dato pueda estar atrasado.
- P – Tolerancia a particiones: El sistema opera pese a pérdida o retraso de mensajes.

Durante una partición: Se prioriza C o A según la operación o el servicio.

- CP: Protege invariantes. Puede bloquear, rechazar o poner en espera.
- AP: Mantiene la respuesta. Puede aceptar divergencia y reconciliar después.

CAP NO significa escoger siempre dos de tres. La partición no es una elección: es una falla que el diseño debe soportar.

## Infografía 3/3 — Decisiones CAP durante una partición

¿Cómo elegir el comportamiento por servicio?

Flujo de decisión:
1. ¿Existe pérdida de comunicación entre nodos?
   - NO: CAP no decide: analice latencia y consistencia con PACELC.
   - SÍ: continuar con la pregunta 2.
2. ¿La operación protege una invariante que no puede violarse?
   - SÍ → CP: Bloquear, rechazar o poner en espera.
   - NO: continuar con la pregunta 3.
3. ¿El servicio debe seguir respondiendo con datos posiblemente atrasados?
   - SÍ → AP: Responder, versionar y reconciliar.
   - NO → CP: Degradar el servicio de forma segura.

Ejemplos:
- Matrícula — CP: Evitar doble asignación de cupos.
- Identidad — Mixta: Priorizar revocaciones; limitar vigencia.
- Cartelera — AP: Disponible aunque un aviso llegue tarde.
- Contenido — AP: Servir cachés y copias locales.
- Progreso — AP: Guardar localmente y sincronizar.

Compruebe: Decisión + comportamiento visible + riesgo + recuperación.
