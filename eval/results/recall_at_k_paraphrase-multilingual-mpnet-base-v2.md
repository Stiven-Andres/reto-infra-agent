# Recall@k del RAG

- Modelo de embeddings: `sentence-transformers/paraphrase-multilingual-mpnet-base-v2`
- Fragmentos indexados: 1974
- Preguntas: 18 · k declarado: **4**

| k | Aciertos | Recall |
|---|---|---|
| 1 | 6/18 | 33% |
| 4 (declarado) | 9/18 | 50% |
| 8 | 12/18 | 67% |

| ID | Tema | Posición del primer acierto | Primer fragmento recuperado |
|---|---|---|---|
| E01 | Fundamentos — falacias | 1 | C1 — diapositiva 14 |
| E02 | Fundamentos — entrega de mensajes | 1 | C1 — diapositiva 22 |
| E03 | Fundamentos — modelos de fallo | 1 | C1 — diapositiva 27 |
| E04 | Disponibilidad — HA, FT y DR | 1 | C2 — diapositiva 10 |
| E05 | Balanceo de carga | no está en top 8 | P10 — RFC 9846 §1.3 Major Differences from TLS 1.2 |
| E06 | Observabilidad — alertas | no está en top 8 | P11-3 — sección «Definitions» |
| E07 | FinOps | 4 | P3-3 — sección «Continuous Improvement & Usage» |
| E08 | Seguridad — control de acceso | no está en top 8 | P14 — sección «Why "2 of 3" is missleading» |
| E09 | Seguridad — OAuth | 2 | P8 — RFC 6749 §10 Security Considerations |
| E10 | Seguridad — MFA | no está en top 8 | P1 — página 59 |
| E11 | Documentación — capas | 6 | C4 — diapositiva 5 |
| E12 | Documentación — runbooks | 1 | C4 — diapositiva 8 |
| E13 | CAP | no está en top 8 | P15 — página 5 |
| E14 | IaC — Terraform | 4 | P12-1 — sección «Track your infrastructure» |
| E15 | SRE — presupuesto de errores | 1 | P11-1 — sección «Forming Your Error Budget» |
| E16 | Observabilidad — trazas | 8 | P4 — sección «3. Trace Context HTTP Headers Format» |
| E17 | Zero Trust — NIST | no está en top 8 | P1 — página 13 |
| E18 | CAP — PACELC | 7 | P1 — página 18 |
