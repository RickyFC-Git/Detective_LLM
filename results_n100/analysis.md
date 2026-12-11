## Accuracy por modelo e estrategia

Acaso = 0.50. IC = intervalo de confianca a 95% (Wilson); p = teste binomial exato contra o acaso.

| Modelo | Estrategia | n | Acertos | Accuracy | IC 95% | p (vs acaso) | Sem resposta | Tempo mediano (s) |
|---|---|---|---|---|---|---|---|---|
| gemma4_e2b | direct | 100 | 65 | 0.65 | [0.55, 0.74] | 0.004 | 0 | 6.5 |
| gemma4_e2b | cot | 100 | 67 | 0.67 | [0.57, 0.75] | 0.001 | 0 | 9.5 |
| gemma4_e2b | detective | 100 | 66 | 0.66 | [0.56, 0.75] | 0.002 | 0 | 14.8 |
| llama3.1_8b | direct | 100 | 51 | 0.51 | [0.41, 0.61] | 0.920 | 0 | 1.9 |
| llama3.1_8b | cot | 100 | 58 | 0.58 | [0.48, 0.67] | 0.133 | 0 | 14.9 |
| llama3.1_8b | detective | 100 | 64 | 0.64 | [0.54, 0.73] | 0.007 | 1 | 30.3 |

## Distribuicao das respostas (vies de posicao)

Se um modelo responde quase sempre A (ou quase sempre B), pode estar a adivinhar pela posicao. As duas ultimas colunas dao a taxa de acerto quando a resposta certa era A e quando era B.

| Modelo | Estrategia | Resp. A | Resp. B | Sem resposta | Certa=A | Certa=B | Acerto se certa=A | Acerto se certa=B |
|---|---|---|---|---|---|---|---|---|
| gemma4_e2b | direct | 47 | 53 | 0 | 50 | 50 | 0.62 | 0.68 |
| gemma4_e2b | cot | 51 | 49 | 0 | 50 | 50 | 0.68 | 0.66 |
| gemma4_e2b | detective | 50 | 50 | 0 | 50 | 50 | 0.66 | 0.66 |
| llama3.1_8b | direct | 7 | 93 | 0 | 50 | 50 | 0.08 | 0.94 |
| llama3.1_8b | cot | 46 | 54 | 0 | 50 | 50 | 0.54 | 0.62 |
| llama3.1_8b | detective | 50 | 49 | 1 | 50 | 50 | 0.64 | 0.64 |

## Comparacao de estrategias (mesmo modelo, mesmos casos; McNemar exato)

| Modelo | A -> B | So B acerta | So A acerta | p |
|---|---|---|---|---|
| gemma4_e2b | direct -> cot | 6 | 4 | 0.754 |
| gemma4_e2b | direct -> detective | 6 | 5 | 1.000 |
| gemma4_e2b | cot -> detective | 8 | 9 | 1.000 |
| llama3.1_8b | direct -> cot | 25 | 18 | 0.360 |
| llama3.1_8b | direct -> detective | 28 | 15 | 0.066 |
| llama3.1_8b | cot -> detective | 18 | 12 | 0.362 |

## Comparacao de modelos (mesma estrategia; McNemar exato)

| Estrategia | Modelo A -> Modelo B | So B acerta | So A acerta | p |
|---|---|---|---|---|
| direct | gemma4_e2b -> llama3.1_8b | 13 | 27 | 0.038 |
| cot | gemma4_e2b -> llama3.1_8b | 10 | 19 | 0.136 |
| detective | gemma4_e2b -> llama3.1_8b | 9 | 11 | 0.824 |

> Nota: ha muitas comparacoes. Valores de p perto de 0.05 sao indicios, nao provas (comparacoes multiplas). Com 50 a 100 casos, diferencas abaixo de ~10 pontos percentuais costumam ser ruido.

## Casos dificeis

- Casos que **todas** as combinacoes modelo+estrategia erraram: 8 (musr-147, musr-158, musr-165, musr-192, musr-230, musr-6, musr-88, musr-96)
- Casos que todas acertaram: 25
- Lista completa em `hard_cases.csv`. O numero no id e o indice do caso no dataset MuSR.

