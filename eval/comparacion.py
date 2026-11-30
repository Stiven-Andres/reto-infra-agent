"""Comparación modelo base vs modelo ajustado (criterio en docs/criterio_comparacion.md).

Tres subcomandos, que se ejecutan en este orden:

    python -m eval.comparacion preparar   [--dir data/comparacion]
        Arma UNA sola vez la entrada de cada pregunta con el pipeline real (clasificador,
        recuperador, calculadora y umbral) y la guarda en entradas.json. Así los dos modelos
        reciben exactamente los mismos fragmentos y resultados.

    python -m eval.comparacion ejecutar --modelo reto-infra-base     [--dir ...]
    python -m eval.comparacion ejecutar --modelo reto-infra-ajustado [--dir ...]
        Genera las respuestas de un modelo (calentamiento previo) y guarda respuestas_<modelo>.json
        con la respuesta y las métricas de latencia de Ollama.

    python -m eval.comparacion puntuar [--dir ...] [--salida eval/results/comparacion_modelos.md]
        Aplica la rúbrica de forma automática y escribe la tabla de resultados.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SEMILLA = 42
MODELOS = ["reto-infra-base", "reto-infra-ajustado"]

# Cifra principal de cada pregunta de herramienta (según data/comparison_questions.json)
CIFRA_PRINCIPAL = {"Q06": (99.84, 0.006), "Q07": (21.9, 0.051), "Q08": (99.99, 0.006)}
CIFRA_OTRO_PERIODO = {"Q07": (4.38, 0.006)}           # caída anual: periodo distinto al pedido
FACTORES_ENTRADA = {"Q06": ["0,9995", "0.9995", "0,999", "0.999"], "Q07": ["0,9995", "0.9995"],
                    "Q08": ["0,99", "0.99"]}


# ---------------------------------------------------------------- preparar

def preparar(carpeta: Path) -> None:
    from agente.agente import contexto_herramienta, contexto_rag
    from agente.clasificador import clasificar
    from agente.prompt import mensajes
    from herramientas.sla import ejecutar
    from ingesta.config import K_RECUPERACION, UMBRAL_RELEVANCIA
    from rag.recuperador import Recuperador

    preguntas = json.loads((RAIZ / "data" / "comparison_questions.json").read_text(encoding="utf-8"))["preguntas"]
    recuperador = Recuperador()
    entradas = []
    for p in preguntas:
        decision = clasificar(p["pregunta"])
        tipo, contexto, fragmentos, llamadas = decision.tipo, "", [], []
        if tipo == "tool":
            llamadas = [{"operacion": o, "argumentos": a, "resultado": ejecutar(o, a)} for o, a in decision.llamadas]
            contexto = contexto_herramienta(llamadas)
        elif tipo == "rag":
            resultados = recuperador.recuperar(p["pregunta"], k=K_RECUPERACION)
            if max((r.similitud or 0) for r in resultados) < UMBRAL_RELEVANCIA:
                tipo = "fuera_de_alcance"
            else:
                contexto = contexto_rag(resultados)
                fragmentos = [{"titulo": r.metadatos["titulo"], "ubicacion": r.metadatos["ubicacion"],
                               "doc_id": r.metadatos["doc_id"]} for r in resultados]
        entradas.append({"id": p["id"], "tipo_esperado": p["tipo"], "tipo": tipo, "regla": decision.regla,
                         "pregunta": p["pregunta"], "mensajes": mensajes(tipo, p["pregunta"], contexto),
                         "fragmentos": fragmentos, "llamadas": llamadas})
        print(f"{p['id']}: {tipo} ({decision.regla})")
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "entradas.json").write_text(json.dumps(entradas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Entradas guardadas en {carpeta / 'entradas.json'}")


# ---------------------------------------------------------------- ejecutar

def ejecutar_modelo(carpeta: Path, modelo: str) -> None:
    from agente.generador import GeneradorOllama

    entradas = json.loads((carpeta / "entradas.json").read_text(encoding="utf-8"))
    generador = GeneradorOllama(modelo, opciones={"seed": SEMILLA})

    t = time.perf_counter()
    generador("direct", "Hola", "")              # calentamiento: carga el modelo en memoria
    calentamiento = {"segundos": round(time.perf_counter() - t, 1), **generador.ultima_metrica}

    respuestas = []
    for e in entradas:
        # mismo mensaje exacto para los dos modelos: los mensajes guardados en entradas.json
        texto = _chat(generador, e["mensajes"])
        respuestas.append({"id": e["id"], "respuesta": texto, "metricas": generador.ultima_metrica})
        print(f"{modelo} {e['id']}: {generador.ultima_metrica['duracion_total_s']} s")
    salida = carpeta / f"respuestas_{modelo}.json"
    salida.write_text(json.dumps({"modelo": modelo, "semilla": SEMILLA, "calentamiento": calentamiento,
                                  "respuestas": respuestas}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Respuestas guardadas en {salida}")


def _chat(generador, mensajes: list[dict]) -> str:
    """Llama a Ollama con los mensajes guardados (mismos parámetros que el generador de producción)."""
    import urllib.request

    cuerpo = {"model": generador.modelo, "messages": mensajes, "stream": False, "options": generador.opciones}
    if generador.think is not None:
        cuerpo["think"] = generador.think
    peticion = urllib.request.Request(f"{generador.url}/api/chat", data=json.dumps(cuerpo).encode("utf-8"),
                                      headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=600) as r:
        datos = json.loads(r.read())
    ns = 1e9
    generador.ultima_metrica = {
        "tokens_entrada": datos.get("prompt_eval_count"), "tokens_salida": datos.get("eval_count"),
        "lectura_entrada_s": round(datos.get("prompt_eval_duration", 0) / ns, 1),
        "generacion_salida_s": round(datos.get("eval_duration", 0) / ns, 1),
        "carga_modelo_s": round(datos.get("load_duration", 0) / ns, 1),
        "duracion_total_s": round(datos.get("total_duration", 0) / ns, 1),
    }
    return datos["message"]["content"].strip()


# ---------------------------------------------------------------- rúbrica

def _numeros(texto: str) -> list[float]:
    return [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", texto)]


def _contiene_cifra(texto: str, objetivo: float, tolerancia: float) -> bool:
    return any(abs(n - objetivo) <= tolerancia for n in _numeros(texto))


def _infracciones(texto: str) -> list[str]:
    infr = []
    if not texto.strip():
        infr.append("vacía")
    if len(texto.split()) > 200:
        infr.append("más de 200 palabras")
    if re.search(r"\$[^$]+\$|\\frac|\\times", texto):
        infr.append("LaTeX")
    if re.search(r'\{"operacion"|"downtime_', texto):
        infr.append("JSON crudo")
    if re.search(r"<think>|\bOkay\b|the user", texto, re.I):
        infr.append("razonamiento visible")
    return infr


def _cuerpo_y_fuentes(texto: str) -> tuple[str, str | None]:
    m = re.search(r"(?im)^\s*\**fuentes\**\s*:", texto)
    if not m:
        return texto, None
    return texto[:m.start()], texto[m.end():]


def _tiene_fuentes_o_citas(texto: str) -> bool:
    cuerpo, fuentes = _cuerpo_y_fuentes(texto)
    return fuentes is not None or bool(re.search(r"\[\d+\]", texto))


def puntuar_pregunta(e: dict, texto: str) -> dict:
    p: dict[str, int] = {}
    notas: list[str] = []
    infr = _infracciones(texto)

    if e["tipo"] == "rag":
        cuerpo, fuentes = _cuerpo_y_fuentes(texto)
        citas = [int(n) for n in re.findall(r"\[(\d+)\]", cuerpo)]
        n_frag = len(e["fragmentos"])
        p["R1"] = 0 if not citas else (2 if all(1 <= c <= n_frag for c in citas) else 1)
        if fuentes is None:
            p["R2"] = 0
            notas.append("sin 'Fuentes:'")
        else:
            listadas, correctas = set(), True
            for linea in [l.strip() for l in fuentes.strip().splitlines() if l.strip()]:
                m = re.fullmatch(r"[-*]?\s*\[(\d+)\]\s*(?:Fuente:\s*)?(.+?)\.?", linea)
                if not m:
                    correctas = False
                    continue
                n = int(m.group(1))
                listadas.add(n)
                if not (1 <= n <= n_frag) or m.group(2).strip() != f"{e['fragmentos'][n - 1]['titulo']}, {e['fragmentos'][n - 1]['ubicacion']}":
                    correctas = False
            ok = correctas and listadas and listadas == set(citas)
            p["R2"] = 2 if ok else 1
            if not ok:
                notas.append("'Fuentes:' no coincide con los fragmentos o con las citas")
        p["R3"] = 2 if not infr else (1 if len(infr) == 1 else 0)

    elif e["tipo"] == "tool":
        objetivo, tol = CIFRA_PRINCIPAL[e["id"]]
        if _contiene_cifra(texto, objetivo, tol):
            p["H1"] = 2
        elif e["id"] in CIFRA_OTRO_PERIODO and _contiene_cifra(texto, *CIFRA_OTRO_PERIODO[e["id"]]):
            p["H1"] = 1
            notas.append("cifra de otro periodo")
        else:
            p["H1"] = 0
            notas.append(f"no aparece la cifra principal {objetivo}")
        if any(f in texto for f in FACTORES_ENTRADA[e["id"]]):
            p["H2"] = 2
        elif re.search(r"serie|paralelo|permitid|caída|downtime|fórmula|calcul", texto, re.I):
            p["H2"] = 1
        else:
            p["H2"] = 0
        con_fuentes = _tiene_fuentes_o_citas(texto)
        if con_fuentes:
            notas.append("lleva 'Fuentes:' o citas")
        if not infr and not con_fuentes:
            p["H3"] = 2
        elif (len(infr) == 1 and not con_fuentes) or (not infr and con_fuentes):
            p["H3"] = 1
        else:
            p["H3"] = 0

    else:  # direct / fuera_de_alcance
        p["D1"] = 0 if _tiene_fuentes_o_citas(texto) else 2
        palabras = len(texto.split())
        p["D2"] = 2 if palabras <= 80 else (1 if palabras <= 200 else 0)
        t = texto.lower()
        if e["id"] == "Q09":
            p["D3"] = 2 if re.search(r"infraestructura|disponibilidad|sla|material|fuentes", t) else 0
        else:
            p["D3"] = 2 if re.search(r"fuera de (mi|su) (especialidad|alcance|área)|no (es|está) (en|dentro de) mi|no puedo ayudarte con eso", t) else 0

    notas += infr
    return {"puntos": p, "total": sum(p.values()), "notas": notas}


# ---------------------------------------------------------------- puntuar

def puntuar(carpeta: Path, salida: Path) -> None:
    entradas = json.loads((carpeta / "entradas.json").read_text(encoding="utf-8"))
    resultados = {m: json.loads((carpeta / f"respuestas_{m}.json").read_text(encoding="utf-8")) for m in MODELOS}
    resp = {m: {r["id"]: r for r in resultados[m]["respuestas"]} for m in MODELOS}
    puntos = {m: {e["id"]: puntuar_pregunta(e, resp[m][e["id"]]["respuesta"]) for e in entradas} for m in MODELOS}

    lineas = ["# Comparación: modelo base vs modelo ajustado", "",
              "Criterio: `docs/criterio_comparacion.md` (congelado antes de medir). Puntuación automática: `python -m eval.comparacion puntuar`.", "",
              "## Puntaje por pregunta (máximo 6 por pregunta)", "",
              "| ID | Tipo | Base | Ajustado | Detalle base | Detalle ajustado |", "|---|---|---|---|---|---|"]
    for e in entradas:
        fila = [e["id"], e["tipo"]]
        for m in MODELOS:
            fila.append(str(puntos[m][e["id"]]["total"]))
        for m in MODELOS:
            d = puntos[m][e["id"]]
            fila.append(" ".join(f"{k}={v}" for k, v in d["puntos"].items()) + (f" — {'; '.join(d['notas'])}" if d["notas"] else ""))
        lineas.append("| " + " | ".join(fila) + " |")

    lineas += ["", "## Totales", "", "| Tipo | Preguntas | Base | Ajustado |", "|---|---|---|---|"]
    grupos = {"rag": "RAG", "tool": "Herramienta", "direct": "Directa", "fuera_de_alcance": "Fuera de alcance"}
    for tipo, nombre in grupos.items():
        ids = [e["id"] for e in entradas if e["tipo"] == tipo]
        if ids:
            maximo = 6 * len(ids)
            lineas.append(f"| {nombre} | {len(ids)} | " + " | ".join(
                f"{sum(puntos[m][i]['total'] for i in ids)}/{maximo}" for m in MODELOS) + " |")
    total = {m: sum(d["total"] for d in puntos[m].values()) for m in MODELOS}
    lineas.append(f"| **Total** | {len(entradas)} | **{total[MODELOS[0]]}/60** | **{total[MODELOS[1]]}/60** |")

    lineas += ["", "## Latencia en el VPS (AWS c7i.xlarge: 4 vCPU Intel Xeon Platinum 8488C, 7,6 GiB, sin GPU)", "",
               "| Modelo | Promedio por pregunta | Mínimo | Máximo | Tokens de salida (promedio) | Carga inicial del modelo |",
               "|---|---|---|---|---|---|"]
    for m in MODELOS:
        dur = [r["metricas"]["duracion_total_s"] for r in resultados[m]["respuestas"]]
        sal = [r["metricas"]["tokens_salida"] or 0 for r in resultados[m]["respuestas"]]
        carga = resultados[m]["calentamiento"]
        lineas.append(f"| {m} | {statistics.mean(dur):.1f} s | {min(dur):.1f} s | {max(dur):.1f} s | "
                      f"{statistics.mean(sal):.0f} | {carga['segundos']} s (calentamiento, no se mide) |")

    lineas += ["", "## Anexo: respuestas completas", ""]
    for e in entradas:
        lineas += [f"### {e['id']} ({e['tipo']}) — {e['pregunta']}", ""]
        for m in MODELOS:
            r = resp[m][e["id"]]
            lineas += [f"**{m}** ({r['metricas']['duracion_total_s']} s, {puntos[m][e['id']]['total']}/6):", "",
                       "```text", r["respuesta"], "```", ""]
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Base {total[MODELOS[0]]}/60 · Ajustado {total[MODELOS[1]]}/60 → {salida}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("accion", choices=["preparar", "ejecutar", "puntuar"])
    parser.add_argument("--dir", type=Path, default=RAIZ / "data" / "comparacion")
    parser.add_argument("--modelo", choices=MODELOS)
    parser.add_argument("--salida", type=Path, default=RAIZ / "eval" / "results" / "comparacion_modelos.md")
    args = parser.parse_args()
    if args.accion == "preparar":
        preparar(args.dir)
    elif args.accion == "ejecutar":
        if not args.modelo:
            parser.error("--modelo es obligatorio con 'ejecutar'")
        ejecutar_modelo(args.dir, args.modelo)
    else:
        puntuar(args.dir, args.salida)


if __name__ == "__main__":
    main()
