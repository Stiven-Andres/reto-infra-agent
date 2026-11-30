"""Genera training/finetune_qwen3_colab.ipynb (el notebook de entrenamiento para Google Colab).

Se mantiene como script para que el notebook sea reproducible y revisable en el repositorio.
La plantilla de chat se toma de training/plantilla.py, así no puede divergir de la de Ollama.

Uso:
    python -m training.construir_notebook
"""

import json
from pathlib import Path

from training.plantilla import PREFIJO_RESPUESTA

SALIDA = Path(__file__).resolve().parent / "finetune_qwen3_colab.ipynb"
celdas: list[dict] = []


def md(texto: str) -> None:
    celdas.append({"cell_type": "markdown", "metadata": {}, "source": texto.strip("\n")})


def code(texto: str) -> None:
    celdas.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": texto.strip("\n")})


md("""
# Fine-tuning de Qwen3-1.7B con QLoRA (Unsloth) — Reto Infraestructura de TI, Ruta 1

Entrena un adaptador LoRA sobre `Qwen3-1.7B` con `data/dataset/train.jsonl` (160 ejemplos) y lo exporta
a GGUF `q4_k_m` para servirlo en Ollama.

**Qué aprende el modelo:** la *forma* de responder (citas `[n]`, línea "Fuentes:", presentación de la
herramienta, "No encontré…" cuando los fragmentos no responden). El contenido lo aporta el RAG.

**Plantilla de chat:** el texto de entrenamiento usa la plantilla explícita de `training/plantilla.py`
(formato nativo de Qwen3 sin razonamiento, con `<think></think>` vacío). Es la misma que se usa en Ollama
para el modelo ajustado y para el modelo base de la comparación.

**Pasos:** 1) Entorno → 2) Datos → 3) Modelo → 4) Verificación del enmascaramiento → 5) Entrenamiento →
6) Evidencia → 7) Prueba rápida → 8) Exportación.

> Requisito: en Colab, **Entorno de ejecución → Cambiar tipo de entorno de ejecución → GPU T4**.
""")

md("## 1. Entorno")
code("!nvidia-smi --query-gpu=name,memory.total --format=csv")
code("%pip install -q unsloth")
code("""
import importlib.metadata as md
VERSIONES = {p: md.version(p) for p in ["unsloth", "torch", "transformers", "trl", "peft", "datasets"]}
print(VERSIONES)
""")

md("""
## 2. Datos

Sube el archivo `train.jsonl` de la carpeta `data/dataset/` del repositorio.
""")
code("""
from google.colab import files
subido = files.upload()          # elige data/dataset/train.jsonl
assert "train.jsonl" in subido, "Sube el archivo con el nombre train.jsonl"
""")
code("""
import hashlib, json, random
from collections import Counter, defaultdict

contenido = open("train.jsonl", "rb").read()
SHA256_DATASET = hashlib.sha256(contenido).hexdigest()
ejemplos = [json.loads(l) for l in contenido.decode("utf-8").splitlines()]
print(len(ejemplos), "ejemplos | sha256:", SHA256_DATASET)
print(Counter(e["tipo"] for e in ejemplos))

# Partición 90/10 estratificada por tipo (semilla fija), para tener pérdida de validación
SEMILLA = 3407
por_tipo = defaultdict(list)
for e in ejemplos:
    por_tipo[e["tipo"]].append(e)
azar = random.Random(SEMILLA)
entrenamiento, validacion = [], []
for tipo, lista in sorted(por_tipo.items()):
    azar.shuffle(lista)
    n_val = max(1, round(len(lista) * 0.10))
    validacion += lista[:n_val]
    entrenamiento += lista[n_val:]
print("entrenamiento:", len(entrenamiento), "| validación:", len(validacion))
""")
code(f"""
# Plantilla explícita: copia literal de training/plantilla.py
PREFIJO_RESPUESTA = {PREFIJO_RESPUESTA!r}

def texto_entrenamiento(sistema, usuario, respuesta):
    return (f"<|im_start|>system\\n{{sistema}}<|im_end|>\\n"
            f"<|im_start|>user\\n{{usuario}}<|im_end|>\\n"
            f"{{PREFIJO_RESPUESTA}}{{respuesta}}<|im_end|>\\n")

def a_texto(e):
    s, u, a = (m["content"] for m in e["messages"])
    return {{"text": texto_entrenamiento(s, u, a)}}

from datasets import Dataset
ds_entrenamiento = Dataset.from_list([a_texto(e) for e in entrenamiento])
ds_validacion = Dataset.from_list([a_texto(e) for e in validacion])
print(ds_entrenamiento[0]["text"][-600:])
""")

md("## 3. Modelo base y adaptador LoRA (QLoRA: el modelo base se carga en 4 bits)")
code("""
from unsloth import FastLanguageModel
import torch

MAX_SEQ = 3072
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name = "unsloth/Qwen3-1.7B",
    max_seq_length = MAX_SEQ,
    load_in_4bit = True,      # QLoRA
    dtype = None,             # Unsloth elige fp16 en una T4
)

largos = [len(tokenizer(t["text"])["input_ids"]) for t in ds_entrenamiento] + \\
         [len(tokenizer(t["text"])["input_ids"]) for t in ds_validacion]
print("tokens por ejemplo: máx", max(largos), "| mediana", sorted(largos)[len(largos) // 2])
assert max(largos) <= MAX_SEQ, "Algún ejemplo supera MAX_SEQ: súbelo"
""")
code("""
HIPERPARAMETROS = dict(r = 16, lora_alpha = 16, lora_dropout = 0.0,
                       target_modules = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
model = FastLanguageModel.get_peft_model(
    model,
    **HIPERPARAMETROS,
    bias = "none",
    use_gradient_checkpointing = "unsloth",
    random_state = SEMILLA,
)
model.print_trainable_parameters()
""")

md("## 4. Entrenador y verificación del enmascaramiento (la pérdida solo se calcula sobre la respuesta)")
code("""
from trl import SFTTrainer, SFTConfig
from unsloth import is_bfloat16_supported

ENTRENAMIENTO = dict(per_device_train_batch_size = 2, gradient_accumulation_steps = 4,
                     num_train_epochs = 3, learning_rate = 2e-4, warmup_steps = 5,
                     lr_scheduler_type = "linear", weight_decay = 0.01)
trainer = SFTTrainer(
    model = model,
    tokenizer = tokenizer,
    train_dataset = ds_entrenamiento,
    eval_dataset = ds_validacion,
    args = SFTConfig(
        dataset_text_field = "text",
        max_seq_length = MAX_SEQ,
        packing = False,          # un ejemplo por fila: igual que en producción (una pregunta, una respuesta)
        **ENTRENAMIENTO,
        logging_steps = 1,
        eval_strategy = "steps",
        eval_steps = 6,
        optim = "adamw_8bit",
        fp16 = not is_bfloat16_supported(),
        bf16 = is_bfloat16_supported(),
        seed = SEMILLA,
        output_dir = "outputs",
        report_to = "none",
    ),
)

from unsloth.chat_templates import train_on_responses_only
trainer = train_on_responses_only(
    trainer,
    instruction_part = "<|im_start|>user\\n",
    response_part = PREFIJO_RESPUESTA,
)
""")
code("""
# Verificación: los tokens con etiqueta (los que cuentan en la pérdida) deben ser SOLO la respuesta.
fila = trainer.train_dataset[0]
etiquetas = [t for t in fila["labels"] if t != -100]
aprendido = tokenizer.decode(etiquetas)
print("Lo que el modelo aprende en el ejemplo 0:\\n", aprendido[:500])
texto_0 = tokenizer.decode(fila["input_ids"])
assert "<|im_start|>system" not in aprendido and "FRAGMENTOS" not in aprendido, "Se está entrenando sobre el prompt"
assert aprendido.strip()[:30] in texto_0.split(PREFIJO_RESPUESTA)[-1], "El enmascaramiento no coincide con la respuesta"
print("\\nEnmascaramiento correcto: solo se entrena sobre la respuesta del asistente.")
""")

md("## 5. Entrenamiento")
code("""
import time
inicio = time.time()
estadisticas = trainer.train()
DURACION_MIN = round((time.time() - inicio) / 60, 1)
print(estadisticas)
print("Duración:", DURACION_MIN, "min")
""")

md("## 6. Evidencia del entrenamiento (curvas de pérdida y configuración)")
code("""
import os, csv
import matplotlib.pyplot as plt
os.makedirs("evidencia", exist_ok=True)

historial = trainer.state.log_history
with open("evidencia/historial_entrenamiento.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["paso", "epoca", "loss_entrenamiento", "loss_validacion", "learning_rate"])
    for h in historial:
        w.writerow([h.get("step"), h.get("epoch"), h.get("loss"), h.get("eval_loss"), h.get("learning_rate")])

tr = [(h["step"], h["loss"]) for h in historial if "loss" in h]
ev = [(h["step"], h["eval_loss"]) for h in historial if "eval_loss" in h]
plt.figure(figsize=(8, 4.5))
plt.plot(*zip(*tr), label="entrenamiento", alpha=0.8)
if ev:
    plt.plot(*zip(*ev), "o-", label="validación")
plt.xlabel("paso"); plt.ylabel("pérdida"); plt.title("Qwen3-1.7B QLoRA — pérdida por paso")
plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
plt.savefig("evidencia/curva_perdida.png", dpi=150); plt.show()

config = dict(modelo_base="unsloth/Qwen3-1.7B", metodo="QLoRA (modelo base en 4 bits)", max_seq_length=MAX_SEQ,
              lora=HIPERPARAMETROS, entrenamiento=ENTRENAMIENTO, optimizador="adamw_8bit", semilla=SEMILLA,
              ejemplos_entrenamiento=len(entrenamiento), ejemplos_validacion=len(validacion),
              sha256_dataset=SHA256_DATASET, gpu=torch.cuda.get_device_name(0), duracion_min=DURACION_MIN,
              versiones=VERSIONES, loss_final_entrenamiento=tr[-1][1], loss_final_validacion=ev[-1][1] if ev else None,
              plantilla="training/plantilla.py (Qwen3 sin razonamiento, <think></think> vacío)")
json.dump(config, open("evidencia/configuracion_entrenamiento.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(config, indent=2, ensure_ascii=False))
""")

md("## 7. Prueba rápida con ejemplos de validación (no son del conjunto de comparación)")
code("""
FastLanguageModel.for_inference(model)

def generar(sistema, usuario, max_new_tokens=400):
    prompt = f"<|im_start|>system\\n{sistema}<|im_end|>\\n<|im_start|>user\\n{usuario}<|im_end|>\\n{PREFIJO_RESPUESTA}"
    ids = tokenizer(prompt, return_tensors="pt").to("cuda")
    salida = model.generate(**ids, max_new_tokens=max_new_tokens, temperature=0.2, do_sample=True)
    return tokenizer.decode(salida[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)

pruebas = []
for tipo in ["rag", "tool", "sin_respuesta"]:
    e = next(x for x in validacion if x["tipo"] == tipo)
    s, u, a = (m["content"] for m in e["messages"])
    r = generar(s, u)
    pruebas.append({"id": e["id"], "tipo": tipo, "respuesta_modelo": r, "respuesta_ideal": a})
    print(f"===== {e['id']} ({tipo})\\n--- modelo:\\n{r}\\n--- ideal:\\n{a}\\n")
json.dump(pruebas, open("evidencia/prueba_rapida_validacion.json", "w"), indent=2, ensure_ascii=False)
""")

md("""
## 8. Exportación

Se guardan el adaptador LoRA y el modelo fusionado en GGUF `q4_k_m`, la cuantización que se sirve en Ollama.
""")
code("""
model.save_pretrained("adaptador_lora")
tokenizer.save_pretrained("adaptador_lora")
model.save_pretrained_gguf("gguf", tokenizer, quantization_method = "q4_k_m")
!ls -la gguf_gguf adaptador_lora
""")
code("""
# Descarga de la evidencia y del adaptador (archivos pequeños)
!zip -qr evidencia_entrenamiento.zip evidencia adaptador_lora
files.download("evidencia_entrenamiento.zip")
""")
md("""
### Subir el GGUF a Hugging Face (recomendado: el VPS lo descarga directo desde ahí)

1. En Hugging Face crea un **token con permiso de escritura** (Settings → Access Tokens).
2. En Colab abre el ícono de la **llave (Secretos)** de la barra izquierda, crea un secreto llamado `HF_TOKEN`
   con ese token y habilita el acceso del notebook. Así el token no queda escrito en el notebook.
3. Crea el repositorio **privado** en Hugging Face (licencia `apache-2.0`, la misma del modelo base).
4. Cambia `REPO` por `tu_usuario/qwen3-1.7b-reto-infra-gguf` y ejecuta la celda.

Se sube el GGUF ya generado (Unsloth lo guarda en `gguf_gguf/`), en lugar de `push_to_hub_gguf`,
que repetiría la conversión. También se suben el adaptador y la evidencia.
""")
code("""
from google.colab import userdata
from huggingface_hub import HfApi

REPO = "TU_USUARIO/qwen3-1.7b-reto-infra-gguf"
api = HfApi(token=userdata.get("HF_TOKEN"))

!ls -la gguf_gguf
api.upload_file(path_or_fileobj="gguf_gguf/Qwen3-1.7B.Q4_K_M.gguf",
                path_in_repo="qwen3-1.7b-reto-infra.Q4_K_M.gguf", repo_id=REPO)
api.upload_folder(folder_path="adaptador_lora", path_in_repo="adaptador_lora", repo_id=REPO)
api.upload_folder(folder_path="evidencia", path_in_repo="evidencia", repo_id=REPO)
print("Listo:", f"https://huggingface.co/{REPO}")
""")


def main() -> None:
    nb = {"cells": celdas,
          "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
                       "kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 0}
    SALIDA.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(celdas)} celdas escritas en {SALIDA}")


if __name__ == "__main__":
    main()
