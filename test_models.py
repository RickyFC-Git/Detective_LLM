"""PASSO 1: testa se cada modelo responde e se o formato "Final answer: X" funciona.

Uso:
  python test_models.py                      # só testa o modo mock
  python test_models.py --config models.json # testa os modelos reais

Lê os modelos de um ficheiro JSON (copia models.example.json para models.json).
"""
import argparse
import json
import os
import time

from data import load_jsonl
from llm import LLM
from prompts import SYSTEM, build_prompt
from run_experiments import parse_answer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--data", default="sample_cases.jsonl")
    ap.add_argument("--strategy", default="cot")
    args = ap.parse_args()

    if args.config:
        with open(args.config, encoding="utf-8") as f:
            models = json.load(f)
    else:
        models = [{"name": "mock"}]

    case = load_jsonl(args.data)[0]
    prompt = build_prompt(case, args.strategy)
    print(f"Caso de teste: {case['id']} | estratégia: {args.strategy} | "
          f"resposta certa: {'ABCD'[case['answer_index']]}\n")

    for m in models:
        key = m.get("api_key") or os.environ.get(m.get("api_key_env", ""), None)
        if m.get("api_key_env") and not key:
            print(f"[{m['name']}] SALTADO: falta a variável de ambiente {m['api_key_env']}\n")
            continue
        llm = LLM(m["name"], base_url=m.get("base_url"), api_key=key)
        t0 = time.time()
        raw = llm.ask(prompt, system=SYSTEM)
        dt = time.time() - t0
        pred = parse_answer(raw)
        print(f"[{m['name']}]")
        print(f"  tempo: {dt:.1f}s | resposta com {len(raw)} caracteres")
        print(f"  formato válido: {'SIM -> ' + 'ABCD'[pred] if pred is not None else 'NÃO'}")
        print(f"  fim da resposta: ...{raw[-200:].strip()!r}\n")
        if not raw:
            print("  ATENÇÃO: resposta vazia (erro de ligação, chave ou nome do modelo?)\n")


if __name__ == "__main__":
    main()
