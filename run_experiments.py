"""Corre as estratégias sobre um conjunto de casos e calcula a accuracy.

Exemplos:
  # teste pequeno (5 casos aleatórios do MuSR) só com o Gemini
  python run_experiments.py --musr --limit 5 --config models.json --only gemini-3.5-flash-lite

  # todos os modelos do models.json, 30 casos
  python run_experiments.py --musr --limit 30 --config models.json

  # sem LLM (testa o pipeline)
  python run_experiments.py --data sample_cases.jsonl --model mock
"""
import argparse
import json
import os
import random
import re
import time

from data import load_jsonl, load_musr_murder
from llm import LLM
from prompts import STRATEGIES, SYSTEM, build_prompt

ANSWER_RE = re.compile(r"final\s+answer\W{0,6}(?:is\W{0,6})?([A-H])\b", re.IGNORECASE)


def parse_answer(text):
    """Devolve o índice (0=A, 1=B, ...) da última 'Final answer', ou None."""
    matches = ANSWER_RE.findall(text)
    if not matches:
        return None
    return "ABCDEFGH".index(matches[-1].upper())


def load_models(args):
    if args.config:
        with open(args.config, encoding="utf-8") as f:
            models = json.load(f)
        if args.only:
            models = [m for m in models if m["name"] in args.only]
        return models
    return [{"name": args.model, "base_url": args.base_url, "api_key": args.api_key}]


def run_model(m, cases, strategies, out_dir):
    key = m.get("api_key") or os.environ.get(m.get("api_key_env", ""), None)
    if m.get("api_key_env") and not key:
        print(f"[{m['name']}] SALTADO: variável {m['api_key_env']} não definida (.env?)")
        return None

    llm = LLM(m["name"], base_url=m.get("base_url"), api_key=key)
    pause = m.get("sleep", 0)  # segundos entre pedidos (limites de taxa das APIs)
    tag = m["name"].replace("/", "_").replace(":", "_")
    summary = {}

    for strat in strategies:
        path = os.path.join(out_dir, f"{tag}__{strat}.jsonl")
        correct = unparsed = 0
        t_start = time.time()
        with open(path, "w", encoding="utf-8") as f:
            for i, case in enumerate(cases, 1):
                t0 = time.time()
                raw = llm.ask(build_prompt(case, strat), system=SYSTEM)
                dt = time.time() - t0
                pred = parse_answer(raw)
                ok = pred == case["answer_index"]
                correct += ok
                unparsed += pred is None
                f.write(json.dumps({
                    "id": case["id"], "strategy": strat, "pred": pred,
                    "gold": case["answer_index"], "correct": ok,
                    "seconds": round(dt, 1), "raw": raw,
                }, ensure_ascii=False) + "\n")
                f.flush()  # se o programa for interrompido, o que já correu fica guardado
                print(f"  [{m['name']} | {strat}] {i}/{len(cases)}  "
                      f"{'certo' if ok else 'errado'}  ({dt:.1f}s)", flush=True)
                if pause:
                    time.sleep(pause)
        n = len(cases)
        summary[strat] = {"accuracy": correct / n, "correct": correct,
                          "unparsed": unparsed, "n": n,
                          "total_seconds": round(time.time() - t_start)}
        print(f"{m['name']:24s} {strat:10s} acc={correct / n:.3f} ({correct}/{n})  "
              f"sem resposta válida: {unparsed}\n")
    return tag, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="ficheiro JSONL com os casos")
    ap.add_argument("--musr", action="store_true", help="usar MuSR (murder mysteries)")
    ap.add_argument("--limit", type=int, default=None, help="nº de casos (amostra aleatória)")
    ap.add_argument("--seed", type=int, default=42, help="semente da amostragem")
    ap.add_argument("--config", help="models.json com os modelos a testar")
    ap.add_argument("--only", nargs="+", help="só estes modelos do models.json")
    ap.add_argument("--model", help="um modelo (alternativa ao --config)")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--strategies", nargs="+", default=STRATEGIES)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    if not args.config and not args.model:
        ap.error("indica --config models.json ou --model")
    if not args.musr and not args.data:
        ap.error("indica --musr ou --data ficheiro.jsonl")

    cases = load_musr_murder() if args.musr else load_jsonl(args.data)
    if args.limit and args.limit < len(cases):
        # mesma amostra (mesma semente) para todos os modelos: comparação justa
        cases = random.Random(args.seed).sample(cases, args.limit)

    os.makedirs(args.out, exist_ok=True)
    chance = sum(1 / len(c["choices"]) for c in cases) / len(cases)
    print(f"{len(cases)} casos | acaso = {chance:.3f} | semente {args.seed}\n")

    for m in load_models(args):
        res = run_model(m, cases, args.strategies, args.out)
        if res:
            tag, summary = res
            with open(os.path.join(args.out, f"{tag}__summary.json"), "w", encoding="utf-8") as f:
                json.dump({"model": m["name"], "chance": chance, "seed": args.seed,
                           "results": summary}, f, indent=2)


if __name__ == "__main__":
    main()
