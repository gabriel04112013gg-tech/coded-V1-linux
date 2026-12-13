---
name: research-synthesis
description: Pesquisa na web com websearch/webfetch, verificação cruzada de fontes primárias e síntese com citações e incerteza explícita. Use para informações atuais, docs de ferramentas e comparativos.
---

# Research & Synthesis

Como pesquisar sem inventar e como transformar fontes em resposta confiável.

## Quando usar

- Informação que muda com o tempo (versões, CVEs, preços, status de projeto).
- Entender biblioteca/API lendo documentação oficial.
- Comparar opções técnicas.
- Verificar afirmação antes de colocar em relatório.

## Fluxo

```
Definir pergunta -> Buscar -> Abrir fontes primárias -> Checar cruzadamente
   -> Separar fato de inferência -> Sintetizar com citações -> Declarar incerteza
```

### 1. Defina a pergunta

Escreva o que precisa responder antes de buscar. "Entender auth" é vago; "Como o JWT é armazenado no Next.js 15 com App Router?" é pesquisável.

### 2. Busque

- `websearch` para descoberta; use ano/versão na query quando relevante (ex.: "OWASP API Top 10 2023").
- Prefira domínios oficiais: `docs.*`, `owasp.org`, `first.org`, `mitre.org`, `github.com/<org>`.
- Múltiplas queries curtas > uma query longa.

### 3. Abra fontes primárias

- `webfetch` na URL (markdown costuma ser melhor que html).
- Leia a seção relevante, não só o snippet do buscador.
- Verifique **data da公共ação/atualização** e versão do produto.

### 4. Verificação cruzada

- **Mínimo 2 fontes independentes** para afirmação factual importante.
- Se fontes divergem, reporte a divergência — não escolha a conveniente.
- Para código: leia o repositório oficial / release notes, não tutorial de terceiro.
- Para CVE: confirme em NVD e no advisory do fornecedor.

### 5. Separe fato de inferência

| Tipo | Como marcar |
|---|---|
| Fato com fonte | "A documentação oficial afirma que X [1]" |
| Inferência sua | "Isso sugere Y, mas não foi confirmado" |
| Desconhecido | "Não encontrei evidência de Z" |

### 6. Sintetize

```markdown
## Resposta direta
<2–4 frases respondendo a pergunta>

## Detalhes
- <ponto> — fonte [1]
- <ponto> — fontes [1][2]

## Contradições / ressalvas
- <onde as fontes discordam>

## Incertezas
- <o que não foi confirmado>

## Fontes
[1] <título> — <URL> (acessado em YYYY-MM-DD)
[2] ...
```

## Regras de ouro

- **Nunca invente URL, citação, número ou data.** Se não abriu a fonte, não cite como se tivesse aberto.
- **Nunca invente trecho de documento** ("o paper diz...") sem ter o texto.
- Distinga "documentação diz" de "eu testei e funcionou".
- Se a busca não achou nada confiável, diga isso — não preencha com palpite.
- Cite com URL completa e data de acesso quando a informação for volátil.
- Em contexto de pentest, não envie segredo/dado do engajamento para a web (regra global).

## Anti-padrões

- Responder de memória sobre versão atual sem checar — modelos ficam desatualizados.
- Usar blog aleatório como única fonte de especificação.
- Copiar snippet sem verificar compatibilidade de versão.
- "Segundo fontes..." sem lista de fontes.
- Esconder incerteza para soar seguro — incerteza declarada é competência, não fraqueza.
