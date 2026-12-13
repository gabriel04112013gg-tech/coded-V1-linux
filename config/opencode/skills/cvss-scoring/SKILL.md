---
name: cvss-scoring
description: Calcule e justifique pontuações CVSS 3.1 e 4.0 de achados de segurança. Use ao classificar vulnerabilidades, escrever relatórios de pentest ou comparar severidades.
---

# CVSS Scoring

Padroniza como pontuar vulnerabilidades de forma reproduzível e defensável.

## Quando usar

- Classificar achados de um pentest/code review.
- Preencher campo de severidade em relatórios.
- Discutir priorização de remediação com o dono do ativo.
- Converter "parece grave" em número + vetor justificado.

## Regras de ouro

1. **Nunca invente métrica.** Se não há evidência para um valor, use o mais conservador e explique.
2. **Sempre entregue o vetor**, não só o número: `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H`.
3. **Severidade ≠ risco de negócio.** CVSS mede características técnicas; o impacto de negócio é camada adicional (explorabilidade observada, valor do ativo, exposição).
4. **Use a versão pedida no relatório.** 3.1 e 4.0 não são comparáveis diretamente.

## CVSS v3.1 — valores das métricas

| Métrica | Valores |
|---|---|
| AV (Attack Vector) | N=0.85, A=0.62, L=0.55, P=0.20 |
| AC (Attack Complexity) | L=0.77, H=0.44 |
| PR (Privileges Required) | Escopo U: N=0.85, L=0.62, H=0.27 / Escopo C: N=0.85, L=0.68, H=0.50 |
| UI (User Interaction) | N=0.85, R=0.62 |
| C / I / A | H=0.56, L=0.22, N=0.00 |
| S (Scope) | U (inalterado) ou C (alterado) |

### Fórmula

```
Exploitability = 8.22 × AV × AC × PR × UI
ISCBase        = 1 - [(1 - C) × (1 - I) × (1 - A)]

Se S=U: Impact = 6.42 × ISCBase
Se S=C: Impact = 7.52 × (ISCBase - 0.029) - 3.25 × (ISCBase - 0.02)^15

Se Impact <= 0        -> Base = 0
Se S=U                -> Base = Roundup(min(Impact + Exploitability, 10))
Se S=C                -> Base = Roundup(min(1.08 × (Impact + Exploitability), 10))
```

`Roundup(x)` = menor número com 1 casa decimal maior ou igual a x (ex.: 9.76 → 9.8).

### Faixas de severidade (3.1)

| Score | Severidade |
|---|---|
| 0.0 | None |
| 0.1 – 3.9 | Low |
| 4.0 – 6.9 | Medium |
| 7.0 – 8.9 | High |
| 9.0 – 10.0 | Critical |

### Exemplo resolvido

SQLi que bypassa login em app público, sem autenticação nem interação, com comprometimento total de confidencialidade/integridade/disponibilidade:

```
Exploitability = 8.22 × 0.85 × 0.77 × 0.85 × 0.85 = 3.887
ISCBase        = 1 - (0.44 × 0.44 × 0.44)         = 0.9148
Impact         = 6.42 × 0.9148                    = 5.873
Base           = Roundup(3.887 + 5.873)           = 9.8  -> Critical
Vetor: CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H
```

## CVSS v4.0 — orientação

A v4.0 troca a Base por um sistema com mais métricas e separa **Base / Threat / Environmental / Supplemental**. Não reuse a fórmula 3.1.

- Métricas base v4.0: `AV, AC, AT, PR, UI, VC, VI, VA, SC, SI, SA` (além de `E` no grupo Threat e `CR/IR/AR, MAV...` no Environmental).
- `AT` = Attack Requirements; `VC/VI/VA` = impacto no sistema vulnerável; `SC/SI/SA` = impacto no sistema subsequente.
- **Não calcule v4.0 de cabeça em relatório formal.** Use a calculadora oficial em <https://www.first.org/cvss/calculator/4.0> e registre o vetor gerado.
- Se o relatório exige v4.0, cite a especificação em <https://www.first.org/cvss/v4.0/specification-document>.

## Erros comuns a evitar

- Dar `AV:N` para algo que exige acesso à rede interna/VPN (`AV:A` ou `AV:L`).
- Esquecer que `PR` muda de valor quando `S=C`.
- Marcar `UI:R` só porque o fluxo "tem um usuário" — conta apenas se a vítima precisa agir *para o ataque funcionar*.
- Arredondar para baixo (ex.: 8.95 → 8.9). Sempre arredonde **para cima**.
- Confundir "autenticado" com `PR:L`: um usuário comum é `PR:L`, um admin é `PR:H`.
- Usar score alto como sinônimo de "explorável aqui" — explore e documente o PoC.

## Template de saída

```markdown
**CVSS 3.1:** 9.8 (Critical)
**Vetor:** CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H
**Justificativa:** Endpoint público (AV:N), sem condições especiais (AC:L),
sem credenciais (PR:N), sem interação da vítima (UI:N), escopo inalterado (S:U),
comprometimento total de C/I/A conforme PoC abaixo.
**Nota de negócio:** afeta o login da aplicação principal; 12 usuários administrativos.
```
