# Comparación de configuraciones de recuperación

18 preguntas de `data/eval_questions.json`.

| Perfil | Modo | Recall@1 | Recall@4 | Recall@8 |
|---|---|---|---|---|
| mpnet | vector | 7/18 | **10/18** | 13/18 |
| mpnet | bm25 | 12/18 | **16/18** | 16/18 |
| mpnet | hibrido | 11/18 | **15/18** | 16/18 |
| gemma | vector | 16/18 | **18/18** | 18/18 |
| gemma | bm25 | 12/18 | **16/18** | 16/18 |
| gemma | hibrido | 16/18 | **17/18** | 17/18 |
