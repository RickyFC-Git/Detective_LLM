"""Volta a ler a resposta final (campo "raw") de cada caso e corrige pred/correct.

Serve para recuperar respostas que o leitor antigo nao reconhecia, por exemplo
"**Final answer:** B" (com asteriscos do markdown). Nao chama nenhum modelo.

Uso:
  python reparse.py results_n100

Antes de alterar um ficheiro, guarda uma copia ao lado (ficheiro.jsonl.bak).
O analyze.py ignora os .bak.
"""
import glob
import json
import os
import re
import shutil
import sys

ANSWER_RE = re.compile(r"final\s+answer\W{0,6}(?:is\W{0,6})?([A-H])\b", re.IGNORECASE)


def parse_answer(text):
    matches = ANSWER_RE.findall(text or "")
    return "ABCDEFGH".index(matches[-1].upper()) if matches else None


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python reparse.py <pasta_de_resultados>")
    folder = sys.argv[1]
    total = 0
    for path in sorted(glob.glob(os.path.join(folder, "*__*.jsonl"))):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
        changed = []
        for r in rows:
            new = parse_answer(r.get("raw", ""))
            if new != r["pred"]:
                changed.append((r["id"], r["pred"], new, r["gold"]))
                r["pred"] = new
                r["correct"] = new == r["gold"]
        if changed:
            shutil.copy(path, path + ".bak")
            with open(path, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{os.path.basename(path)}: {len(changed)} resposta(s) corrigida(s)")
            for i, old, new, gold in changed:
                print(f"    {i}: pred {old} -> {new} (certa: {gold})")
        total += len(changed)
    print(f"Total corrigido: {total}")


if __name__ == "__main__":
    main()
