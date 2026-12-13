# LLM Detective

Trabalho Final de Processamento de Linguagem Natural (UBI, 2026/2027).
Avalia dois modelos de linguagem **locais** (via Ollama) a resolver mistérios
de homicídio do conjunto MuSR, comparando três estratégias de *prompting*.

## Estrutura

| Ficheiro | Função |
|---|---|
| `llm.py` | Cliente LLM (API compatível com OpenAI; usado apenas contra o servidor local do Ollama) |
| `prompts.py` | Estratégias: `direct`, `cot`, `detective` |
| `data.py` | Carrega casos (MuSR via Hugging Face, ou um ficheiro JSONL próprio) |
| `run_experiments.py` | Corre as 3 estratégias em 1 ou mais modelos e calcula a *accuracy* |
| `analyze.py` | Gera tabelas (IC 95%, testes estatísticos, viés de posição), gráfico e amostra de erros |
| `reparse.py` | Relê as respostas já guardadas com um leitor de formato corrigido, sem repetir chamadas ao modelo |
| `export_cases.py` | Exporta a mesma amostra de 100 casos para `data/musr_sample.jsonl`, usada pela interface |
| `app.py` | Interface web local (Flask) para explorar casos e testar o próprio mistério |
| `models.json` | Modelos a usar (local a cada um; **não incluído no zip**, por poder conter `.env`-like detalhes) |
| `sample_cases.jsonl` | 2 casos de demonstração, para testar o pipeline sem o MuSR |
| `relatorio_rascunho.tex` | Rascunho do relatório (conteúdo a migrar para o template do docente) |
| `results_n100/` | Resultados finais: respostas de cada modelo+estratégia, `analysis.md`, `accuracy.png`, `hard_cases.csv` |

## Como correr

```bash
pip install -r requirements.txt

# teste rápido sem LLM
python run_experiments.py --data sample_cases.jsonl --model mock

# experiência completa com os modelos locais (edita models.json antes)
python run_experiments.py --musr --limit 100 --config models.json --only gemma4:e2b llama3.1:8b --out results_n100

# se alguma resposta ficar com formato invalido, corrige sem repetir chamadas:
python reparse.py results_n100

# analise (tabelas, grafico, erros)
python analyze.py --dir results_n100

# interface interativa (precisa do Ollama aberto)
python export_cases.py
python app.py
```

## Modelos usados

Só modelos **estritamente locais**, via Ollama, correndo em `localhost` — nenhum
serviço externo foi usado, conforme indicação do docente.

- `gemma4:e2b`
- `llama3.1:8b`

(Uma tentativa com `gemini-3.5-flash-lite`, via API, e com `qwen3.5:4b` foi
descartada: a primeira por não cumprir a regra de modelos locais, a segunda
por um resultado anómalo não diagnosticado.)

## Dataset

**MuSR** (Sprague et al., ICLR 2024), *split* `murder_mysteries`, via Hugging
Face (`TAUR-Lab/MuSR`). Amostra de 100 casos (semente 42), acaso = 50% (dois
suspeitos por caso).

## Resultados principais

Ver `results_n100/analysis.md` e `results_n100/accuracy.png`. Resumo:

| Modelo | `direct` | `cot` | `detective` |
|---|---|---|---|
| `gemma4:e2b` | 65% | 67% | 66% |
| `llama3.1:8b` | 51%\* | 58% | 64% |

\* O `llama3.1:8b` com `direct` mostra viés de posição (responde "B" em 93%
dos casos); ver `analysis.md`, secção "Distribuição das respostas".

## Antes de entregar

- [ ] Remover `.env` e `models.json` com dados sensíveis do zip
- [ ] Remover `.bak`, backups e pastas de tentativas descartadas (`results_qwen_*`)
- [ ] Confirmar que o zip fica ≤ 10 MB
- [ ] Gerar o PDF final do relatório a partir do template do docente
