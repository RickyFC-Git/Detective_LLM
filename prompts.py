"""Estratégias de prompting a comparar.

direct    : responde logo (baseline).
cot       : chain-of-thought zero-shot ("pensa passo a passo").
detective : duas fases inspiradas no "Detective Reasoning" do DetectBench:
            1) listar todas as pistas e depoimentos relevantes,
            2) procurar contradições/motivo/meios/oportunidade e só depois concluir.
"""

SYSTEM = "You are a careful detective who solves mysteries using only the evidence in the text."

ANSWER_FORMAT = (
    "End your reply with a single line in exactly this format:\n"
    "Final answer: <letter>"
)


def format_case(case):
    letters = "ABCDEFGH"
    options = "\n".join(f"{letters[i]}. {c}" for i, c in enumerate(case["choices"]))
    return f"MYSTERY:\n{case['story']}\n\nQUESTION: {case['question']}\n\nOPTIONS:\n{options}"


def build_prompt(case, strategy):
    base = format_case(case)
    if strategy == "direct":
        return f"{base}\n\nAnswer with the letter of the correct option only.\n{ANSWER_FORMAT}"
    if strategy == "cot":
        return f"{base}\n\nLet's think step by step before answering.\n{ANSWER_FORMAT}"
    if strategy == "detective":
        return (
            f"{base}\n\n"
            "Solve this like a detective, in two phases.\n"
            "PHASE 1 - EVIDENCE: list every clue, statement, time, place and "
            "relationship in the text, even those that seem irrelevant.\n"
            "PHASE 2 - REASONING: check the statements against each other, look for "
            "contradictions, and evaluate motive, means and opportunity for each option. "
            "Eliminate options that the evidence rules out.\n"
            f"{ANSWER_FORMAT}"
        )
    raise ValueError(f"estratégia desconhecida: {strategy}")


STRATEGIES = ["direct", "cot", "detective"]
