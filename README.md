# LLM Detective

Trabalho Final de Processamento de Linguagem Natural (UBI, 2026/2027).
Avalia até que ponto LLMs resolvem casos de mistério e que estratégia de
prompting funciona melhor.

## Estrutura

| Ficheiro | Função |
|---|---|
| `llm.py` | Cliente LLM (API compatível com OpenAI; Ollama local; modo `mock`) |
| `prompts.py` | Estratégias: `direct`, `cot`, `detective` |
| `data.py` | Carregar casos (JSONL próprio ou MuSR via Hugging Face) |
| `run_experiments.py` | Corre as estratégias e calcula accuracy |
| `sample_cases.jsonl` | 2 casos de demonstração (para testar o pipeline) |
| `relatorio.tex` | Esqueleto do relatório |

## Como correr

```bash
pip install -r requirements.txt

# teste rápido sem LLM
python run_experiments.py --data sample_cases.jsonl --model mock

# com um modelo local via Ollama (ollama pull llama3.1:8b)
python run_experiments.py --data sample_cases.jsonl --model llama3.1:8b \
    --base-url http://localhost:11434/v1 --api-key ollama
```

## Datasets candidatos (verificados)

- **MuSR** (Sprague et al., ICLR 2024): murder mysteries sintéticos ~1000 palavras, com resposta correta. Disponível no Hugging Face. Bom para começar.
- **True Detective** (Del & Fishel, *SEM 2023): 191 mistérios de ~1200 palavras, escolha múltipla. https://github.com/TartuNLP/true-detective
- **DetectBench** (Gu et al., 2024): 3928 perguntas com pistas anotadas, permite avaliar deteção de evidências. https://github.com/MikeGu721/DetectBench
- **WhoDunit** (2025): histórias de domínio público (Project Gutenberg), identificar o culpado.

Confirma a licença de cada um antes de os incluir no zip (limite de 10 MB).

## Plano (entrega: 11 dez 2026, 23:59)

- [ ] Escolher 2 a 3 modelos (1 local pequeno, 1 maior)
- [ ] Converter os datasets para o formato JSONL em `data.py`
- [ ] Correr as 3 estratégias, guardar resultados em `results/`
- [ ] Análise de erros (olhar para os `raw` errados)
- [ ] Extra: deteção de contradições / modo interativo
- [ ] Relatório (máx. 10 páginas) e zip final (<= 10 MB)
