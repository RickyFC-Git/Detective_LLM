"""Exporta para data/musr_sample.jsonl os MESMOS casos usados nas experiencias
(100 casos, semente 42), para a interface (app.py) funcionar sem ir ao Hugging Face.

Uso:
  python export_cases.py          # 100 casos
  python export_cases.py 30       # so 30

Antes de incluir este ficheiro no zip, confirma a licenca do MuSR.
"""
import os
import random
import sys

from data import load_musr_murder, save_jsonl

n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
cases = load_musr_murder()
sample = random.Random(42).sample(cases, n)
os.makedirs("data", exist_ok=True)
save_jsonl(sample, "data/musr_sample.jsonl")
print(f"{len(sample)} casos guardados em data/musr_sample.jsonl")
