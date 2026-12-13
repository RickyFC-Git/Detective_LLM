"""Carregamento de casos.

Formato interno (um caso por linha em JSONL):
  {"id": "...", "story": "...", "question": "...",
   "choices": ["...", "..."], "answer_index": 0}
"""
import ast
import json


def load_jsonl(path, limit=None):
    cases = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                cases.append(json.loads(line))
    return cases[:limit] if limit else cases


def load_musr_murder(limit=None):
    from datasets import load_dataset
    ds = load_dataset("TAUR-Lab/MuSR", split="murder_mysteries")
    cases = []
    for i, row in enumerate(ds):
        choices = row["choices"]
        if isinstance(choices, str):
            choices = ast.literal_eval(choices)
        cases.append({
            "id": f"musr-{i}",
            "story": row["narrative"],
            "question": row["question"],
            "choices": list(choices),
            "answer_index": int(row["answer_index"]),
        })
        if limit and len(cases) >= limit:
            break
    return cases


def save_jsonl(cases, path):
    with open(path, "w", encoding="utf-8") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
