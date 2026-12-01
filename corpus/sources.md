# Fuentes del corpus

Las fuentes públicas se descargan con `python scripts/download_corpus.py` a partir de `corpus/manifest.json`. Los archivos van a `corpus/publico/` (incluidos en el repositorio, para que el corpus usado quede exactamente igual) y el registro de fecha, tamaño y SHA-256 de cada uno queda en `corpus/publico/_registro.json`.

## Material del curso

Infraestructura de TI — CT07052 — 2026-2. Los archivos están en `corpus/curso/`.

| ID | Documento | Archivo local | Extensión | Tema | Estado |
|---|---|---|---|---|---|
| C1 | Módulo 1 — Fundamentos de los sistemas distribuidos | `C1_fundamentos_sistemas_distribuidos.pdf` | 31 diapositivas | Conceptos, falacias, modelos de fallo | Incluido |
| C2 | Disponibilidad, balanceo de carga, observabilidad, FinOps | `C2_disponibilidad_balanceo_observabilidad_finops.pdf` | 29 diapositivas | Escalabilidad, SLA, balanceo, zonas/regiones, observabilidad, FinOps | Incluido |
| C3 | Seguridad en la nube y gestión de identidades | `C3_seguridad_nube_identidades.pdf` | 21 diapositivas | IAM, MFA, OAuth, JWT, Zero Trust, cifrado | Incluido (solo imagen: transcrito en `transcripciones/C3_seguridad_nube_identidades.md`) |
| C4 | Unidad 04 — Documentación de arquitectura de infraestructura | `C4_documentacion_arquitectura.pdf` | 25 de 28 diapositivas | Capas, diagramas, ADR, docs as code | Incluido (el PDF termina en 25/28) |
| C5 | Infraestructura como código con Terraform (autor externo: G. Alvarado, Sentinella) | — | 15 diapositivas | IaC, Terraform | **Excluido** (ver notas) |
| C6 | Serie de infografías: Arquitecturas de sistemas distribuidos (1/3), Teorema CAP (2/3), Decisiones CAP durante una partición (3/3) | 1/3 transcrita de una imagen compartida por el autor (el archivo de imagen no está en el repositorio), `C6_2de3_teorema_cap.webp`, `C6_3de3_decisiones_cap.webp` | 3 imágenes | Arquitecturas centralizada, descentralizada, P2P e híbrida; CAP; CP vs AP; PACELC | Incluido (imagen: transcrito en `transcripciones/C6_infografias_arquitecturas_cap.md`) |

### Notas sobre el material del curso

- **C5, excluido:** la presentación afirma que Terraform tiene licencia MPL 2.0, pero HashiCorp la cambió a BSL 1.1 en 2023. También llama al archivo de estado `terraform.state`, cuando el nombre por defecto es `terraform.tfstate`. El tema IaC se cubre con la documentación oficial (P12).

## Fuentes públicas

Verificadas el 2026-11-29: acceso libre, versión vigente y contenido esperado. Los sitios web se limitan a las secciones ligadas a temas de clase.

| ID | Fuente | URL | Tema | Citada en clase | Estado |
|---|---|---|---|---|---|
| P1 | NIST SP 800-207 — Zero Trust Architecture | https://doi.org/10.6028/NIST.SP.800-207 | Zero Trust | Sí (C3) | Descargada |
| P2 | CISA Zero Trust Maturity Model v2.0 (abril 2023) | https://www.cisa.gov/sites/default/files/2023-04/zero_trust_maturity_model_v2_508.pdf | Zero Trust | Sí (C3) | Descargada a mano (el sitio rechaza la descarga automática) |
| P3-1..3 | FinOps Foundation — What is FinOps; Principles; Phases | https://www.finops.org/framework/ | FinOps | Sí (C2) | Descargada |
| P4 | W3C Trace Context | https://www.w3.org/TR/trace-context/ | Observabilidad | Sí (C2) | Descargada |
| P5-1..5 | OpenTelemetry — Observability primer; Signals; Traces; Metrics; Logs | https://opentelemetry.io/docs/concepts/ | Observabilidad | Sí (C2) | Descargada |
| P6 | M. Nygard — Documenting Architecture Decisions (15-nov-2011) | https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions | ADR | Sí (C4) | Descargada |
| P7-1..2 | The C4 model — Introduction; Deployment diagram | https://c4model.com/ | Diagramas | Sí (C4) | Descargada |
| P8 | RFC 6749 — OAuth 2.0 (vigente; actualizado por RFC 9700, entre otros) | https://www.rfc-editor.org/rfc/rfc6749 | Identidad | Tema sí, RFC no | Descargada |
| P8b | RFC 9700 — Best Current Practice for OAuth 2.0 Security (ene-2025) | https://www.rfc-editor.org/rfc/rfc9700 | Identidad | Tema sí, RFC no | Descargada |
| P9 | RFC 7519 — JSON Web Token (vigente; actualizado por RFC 8725) | https://www.rfc-editor.org/rfc/rfc7519 | Identidad | Tema sí, RFC no | Descargada |
| P9b | RFC 8725 — JSON Web Token Best Current Practices (feb-2020) | https://www.rfc-editor.org/rfc/rfc8725 | Identidad | Tema sí, RFC no | Descargada |
| P10 | RFC 9846 — TLS 1.3 (jul-2026; reemplaza al RFC 8446) | https://www.rfc-editor.org/rfc/rfc9846 | Cifrado | Tema sí, RFC no | Descargada |
| P11-1..3 | Google SRE book — Embracing Risk; Service Level Objectives; Monitoring Distributed Systems | https://sre.google/sre-book/table-of-contents/ | Disponibilidad, SLO, alertas | No | Descargada |
| P12-1, P12-3 | Terraform — What is Terraform (incluye el flujo Write/Plan/Apply); State | https://developer.hashicorp.com/terraform | IaC | Tema sí (Unidad 03) | Descargada |
| P13 | S. Gilbert, N. Lynch (2002) — Brewer's Conjecture and the Feasibility of CAP Web Services (copia en la web del autor) | https://www.comp.nus.edu.sg/~gilbert/pubs/BrewersConjecture-SigAct.pdf | CAP | Tema sí (C6) | Descargada |
| P14 | E. Brewer (2012) — CAP Twelve Years Later (reimpresión de IEEE Computer en InfoQ) | https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/ | CAP | Tema sí (C6) | Descargada |
| P15 | D. Abadi (2012) — Consistency Tradeoffs in Modern Distributed Database System Design (PACELC, copia en la web del autor) | https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf | CAP / PACELC | Tema sí (C6) | Descargada |

### Notas sobre las fuentes públicas

- **P10:** se usa el RFC 9846 porque el RFC 8446 quedó obsoleto en julio de 2026. Lo confirman los metadatos oficiales del RFC Editor.
- **P2:** el servidor de CISA responde 403 a la descarga automática. Para reproducir el corpus, descárgala desde el navegador, guárdala como `corpus/publico/P2_cisa_ztmm_v2.pdf` y vuelve a ejecutar el script, que la registra como `manual`. La copia usada mide 1.466.397 bytes, es la versión 2.0 de abril de 2023 y está marcada TLP:CLEAR.
