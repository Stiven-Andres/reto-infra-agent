"""Consolida las trazas del agente en el documento entregable trazas/conversaciones.md.

Fuentes:
- trazas/trazas.jsonl      -> pruebas en Telegram con el bot corriendo en el equipo de desarrollo
- trazas/trazas_vps.jsonl  -> copia de las trazas del VPS de producción

Agrupación en conversaciones (regla explícita, reproducible):
- cada pregunta inicia una conversación nueva, SALVO que sea un seguimiento de la anterior:
  regla tool.seguimiento, o un mensaje corto (≤ 10 palabras) que empieza con "y" ("Y uno de 99,7?",
  "¿Y cuál es la diferencia…?"), enviado a menos de 2 minutos de la respuesta anterior en el mismo chat.

Modelo que respondió: desde 2026-11-30 21:55 UTC lo registra la traza (campo "modelo"). Para las
trazas anteriores se deduce de la fecha del despliegue del modelo ajustado (2026-11-30 19:34 UTC):
antes, el generador era qwen3:1.7b (modelo base de la biblioteca de Ollama).

Uso:
    python scripts/consolidar_trazas.py
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FUENTES = [(RAIZ / "trazas" / "trazas.jsonl", "equipo de desarrollo"),
           (RAIZ / "trazas" / "trazas_vps.jsonl", "VPS (AWS)")]
DESPLIEGUE_AJUSTADO = "2026-11-30T19:34:00+00:00"
PAUSA_MAX_S = 120

# Trazas citadas en el README como decisión incorrecta y su corrección
PARES_CORRECCION = {"4808110b6dc9": "aad4405b4a72", "64e44fb05189": "8d60428687f0"}


def _fecha(t: dict) -> datetime:
    return datetime.fromisoformat(t["fecha_utc"])


def _modelo(t: dict) -> str:
    if t.get("modelo"):
        return t["modelo"]
    return "reto-infra-ajustado" if t["fecha_utc"] >= DESPLIEGUE_AJUSTADO else "qwen3:1.7b (base)"


def cargar() -> list[dict]:
    trazas = []
    for ruta, origen in FUENTES:
        if ruta.exists():
            for linea in ruta.read_text(encoding="utf-8").splitlines():
                t = json.loads(linea)
                t["origen"] = origen
                t["modelo_inferido"] = _modelo(t)
                trazas.append(t)
    return sorted(trazas, key=_fecha)


def _es_seguimiento(t: dict) -> bool:
    if t["clasificacion"]["regla"] == "tool.seguimiento":
        return True
    texto = t["pregunta"].strip().lstrip("¿").lower()
    return len(texto.split()) <= 10 and (texto.startswith("y ") or texto == "y")


def agrupar(trazas: list[dict]) -> list[list[dict]]:
    conversaciones: list[list[dict]] = []
    for t in trazas:
        if conversaciones:
            prev = conversaciones[-1][-1]
            fin_prev = _fecha(prev) + timedelta(milliseconds=prev["latencia_ms"].get("total", 0))
            pausa = (_fecha(t) - fin_prev).total_seconds()
            misma = (t["conversacion"] == prev["conversacion"] and t["origen"] == prev["origen"]
                     and pausa <= PAUSA_MAX_S and _es_seguimiento(t))
            if misma:
                conversaciones[-1].append(t)
                continue
        conversaciones.append([t])
    return conversaciones


def _detalle(t: dict) -> list[str]:
    c = t["clasificacion"]
    lineas = [f"**Usuario:** {t['pregunta']}", "",
              f"- Traza `{t['id']}` · {t['fecha_utc']} · {t['origen']} · modelo: `{t['modelo_inferido']}`",
              f"- Clasificación: `{c['tipo']}` (regla `{c['regla']}`) → decisión final: **`{t['tipo_final']}`**"]
    herramienta = t.get("herramienta") or []
    if isinstance(herramienta, dict):  # formato de las trazas anteriores a "varias llamadas"
        herramienta = [herramienta]
    for h in herramienta:
        res = h["resultado"]
        lineas.append(f"- Herramienta: `{h['operacion']}({json.dumps(h['argumentos'], ensure_ascii=False)})`"
                      + (f" → error: {res['error']}" if "error" in res else ""))
    if t.get("recuperacion"):
        lineas.append("- Fragmentos recuperados: " + "; ".join(
            f"{r['doc_id']} {r['ubicacion']} ({r['similitud']})" for r in t["recuperacion"]))
    if t.get("correccion"):
        lineas.append(f"- Corrección en el loop: {t['correccion']['motivo']} → `{t['correccion']['tipo_final']}`")
    lat = t["latencia_ms"]
    lineas.append("- Latencia: " + ", ".join(f"{k} {v} ms" for k, v in lat.items()))
    lineas += ["", "**Agente:**", "", "```text", t["respuesta"], "```", ""]
    return lineas


def main() -> None:
    trazas = cargar()
    conversaciones = agrupar(trazas)
    ids = {t["id"] for t in trazas}

    md = ["# Trazas del agente: conversaciones", "",
          f"{len(trazas)} mensajes agrupados en **{len(conversaciones)} conversaciones**. Generado con `python scripts/consolidar_trazas.py`.",
          "", "Regla de agrupación: cada pregunta inicia una conversación, salvo los seguimientos "
          "(regla `tool.seguimiento`, o mensajes cortos que empiezan con \"Y…\" enviados a menos de "
          f"{PAUSA_MAX_S} s de la respuesta anterior en el mismo chat).",
          "", "## Resumen", "", "| # | Origen | Modelo | Mensajes | Decisiones (regla → final) |", "|---|---|---|---|---|"]
    for i, conv in enumerate(conversaciones, 1):
        decisiones = "; ".join(f"{t['clasificacion']['regla']} → {t['tipo_final']}" for t in conv)
        md.append(f"| {i} | {conv[0]['origen']} | `{conv[0]['modelo_inferido']}` | {len(conv)} | {decisiones} |")

    md += ["", "## Decisión incorrecta y su corrección", ""]
    for antes, despues in PARES_CORRECCION.items():
        if antes in ids and despues in ids:
            md.append(f"- Traza `{antes}` (decisión incorrecta) → traza `{despues}` (decisión corregida). Ver el README, sección «Decisión incorrecta y su corrección».")

    md += ["", "## Conversaciones", ""]
    for i, conv in enumerate(conversaciones, 1):
        md += [f"### Conversación {i}", ""]
        for t in conv:
            md += _detalle(t)
    (RAIZ / "trazas" / "conversaciones.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(trazas)} trazas → {len(conversaciones)} conversaciones → trazas/conversaciones.md")


if __name__ == "__main__":
    main()
