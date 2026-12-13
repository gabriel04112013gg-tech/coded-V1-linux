---
name: debugging-workflow
description: Metodologia disciplined de debugging — reproduzir, isolar, formar hipótese, experimentar e corrigir a causa raiz com teste de regressão. Use ao investigar bugs, falhas de teste ou comportamento inesperado.
---

# Debugging Workflow

Processo para achar a causa raiz sem "chutar" mudanças.

## Quando usar

- Bug reportado com comportamento inesperado.
- Teste que falha intermitentemente.
- Erro em produção que você precisa reproduzir localmente.

## Fluxo

```
Reproduzir -> Reduzir -> Coletar evidência -> Hipótese -> Experimentar
   -> Corrigir causa raiz -> Teste de regressão -> Verificar
```

### 1. Reproduza deterministikamente

- Anote **exatamente** os passos, versão, ambiente, dados de entrada e horário.
- Se não reproduzir, colete mais evidência (logs, request ID, stack trace) — não mude código "pra ver".
- Se só acontece em produção, reproduza com dump/dados sintéticos equivalentes, nunca com dado real sensível.

### 2. Reduza o problema

- Menor input que ainda falha (minimização).
- Desligue camadas: desative cache, feature flags, middleware — um por vez.
- Compare "funciona" vs. "não funciona" e liste **todas** as diferenças (não só a óbvia).

### 3. Colete evidência antes de mexer

- Stack trace completo, log com timestamp, request/response, variáveis de ambiente (redacionadas).
- Instrumente: logs temporários, breakpoint, profiler, `EXPLAIN` para SQL.
- Anote o **valor observado** e o **valor esperado** lado a lado.

### 4. Forme uma hipótese falsificável

Escreva em uma frase: "Se X for a causa, então ao fazer Y eu devo ver Z."
Uma hipótese que não pode ser provada errada não é hipótese útil.

### 5. Experimente **uma variável por vez**

- Mude apenas uma coisa, rode o mesmo experimento, observe.
- Se o resultado não mudou, desfaça e tente a próxima hipótese.
- Documente cada tentativa e resultado — evita repetir caminho já eliminado.

### 6. Corrija a causa raiz, não o sintoma

- ❌ Engolir exceção, adicionar `if` específico para o valor quebrado,增加 timeout escondido.
- ✅ Corrigir validação, contrato, tipo, condição de corrida ou configuração errada.
- Pergunte: "se esse dados fosse diferente, o bug continuaria?" Se sim, você tratou o sintoma.

### 7. Regressão e verificação

- Adicione um teste que **falha com o código antigo** e passa com a correção.
- Rode a suíte relevante, não só o teste novo.
- Verifique o comportamento no mesmo cenário original (reprodução passo 1).
- Limpe instrumentação temporária (logs de debug, console.log, breakpoints).

## Anti-padrões

| Anti-padrão | Por que falha |
|---|---|
| Shotgun debugging (muda várias coisas e roda) | Não sabemos o que resolveu; volta depois |
| "Funciona na minha máquina" sem checar diff de ambiente | Esconde dependência de config/versão |
| Ignorar o primeiro erro e olhar só o último | Causa raiz costuma estar no primeiro |
| Colocar `try/catch` genérico para "parar de dar erro" | Mascara o problema |
| Confiar em cache sem invalidar | Testa código antigo |
| Usar dado real de produção no debug local | Risco de vazamento; use sintético |

## Template de notas de debug

```markdown
**Sintoma:** <comportamento observado>
**Esperado:** <comportamento correto>
**Ambiente:** <versão, OS, branch, commit>
**Reprodução:** <passos mínimos>

| Tentativa | Hipótese | Mudança | Resultado | Conclusão |
|---|---|---|---|---|
| 1 | cache desatualizado | limpar cache | falha igual | descartado |
| 2 | timezone | fixar TZ=UTC | passou | confirmado |

**Causa raiz:** <explicação>
**Correção:** <arquivo:linha + o que mudou>
**Teste de regressão:** <arquivo do teste>
```

## Dica final

Se travar por mais de ~30 minutos no mesmo ponto, **explique o problema em voz alta para outra pessoa (ou escreva)**. Reformular costuma revelar a suposição errada.
