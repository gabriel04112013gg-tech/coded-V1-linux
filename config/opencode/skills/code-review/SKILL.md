---
name: code-review
description: Revise código com checklist de correção, segurança, tratamento de erros, testes e legibilidade. Use ao revisar PRs, diff ou implementações antes de aprovar.
---

# Code Review

Revisão focada em encontrar defeitos reais, não em criticar estilo. Segurança é parte obrigatória — use também a skill `security-review` quando houver auth, input do usuário, segredos ou endpoints.

## Quando usar

- Revisar PR/diff antes de aprovar ou commitar.
- Avaliar código de terceiros que você vai integrar.
- Auditar uma mudança pequena com impacto potencial alto.

## Checklist por prioridade

### 1. Correção / comportamento

- [ ] O código faz o que a issue/ticket pede? Releia o requisito.
- [ ] Caminhos alternativos e casos de borda (vazio, null, zero, limite, unicode, timezone).
- [ ] Off-by-one, condições invertidas, `==` vs `===`, mutação acidental de parâmetro.
- [ ] Operações assíncronas: `await` faltando, promise não tratada, race condition.
- [ ] Convenções de erro: a função lança, retorna `null` ou retorna objeto de erro? Está consistente?

### 2. Segurança (bloqueante se falhar)

- [ ] Input do usuário validado com schema/allowlist no **servidor**.
- [ ] Nenhuma concatenação de SQL; queries parametrizadas.
- [ ] Nenhum segredo hardcoded; tudo em variável de ambiente.
- [ ] Autorização verificada antes de operação sensível (não só autenticação).
- [ ] Tokens em cookie HttpOnly/Secure/SameSite, não em localStorage.
- [ ] Output HTML sanitizado; CSP presente.
- [ ] Logs e mensagens de erro sem senha/token/PII.
- [ ] Uploads limitados por tamanho, tipo e extensão.
- [ ] Sem desserialização de dados não confiáveis / eval de input.
- [ ] Dependências novas: foram auditadas (`npm audit`, `pip-audit`, etc.)?

### 3. Tratamento de erro e observabilidade

- [ ] `try/catch` não engole erro silenciosamente.
- [ ] Erro interno detalhado só no log; resposta ao usuário é genérica.
- [ ] Logs úteis para diagnóstico sem vazar dado sensível.
- [ ] Falha em cascata tratada (retry com backoff, timeout, circuit breaker quando aplicável).

### 4. Performance e recursos

- [ ] N+1 queries, loops com I/O dentro, ausência de paginação.
- [ ] Operação custosa com rate limit / limit de tamanho.
- [ ] Conexões, streams e arquivos fechados (finally / context manager).
- [ ] Mudança não aumenta complexidade assintótica sem necessidade.

### 5. Compatibilidade e manutenção

- [ ] Mudança quebra API/consumidor existente? Precisa de migration/versionamento?
- [ ] Migration é reversível e foi testada com dados existentes?
- [ ] Nomes claros; funções pequenas; sem duplicação óbvia (DRY com bom senso).
- [ ] Comentários explicam **por quê**, não o óbvio.

### 6. Testes

- [ ] Existe teste para o novo comportamento e para o caso de erro.
- [ ] Teste falha com o código antigo (prova que ele é meaningful).
- [ ] Mock no limite do sistema, não em detalhe interno.
- [ ] Testes determinísticos (sem `Date.now()`/random não controlado).

## Como entregar o review

Agrupe por severidade, sempre com arquivo:linha e sugestão acionável:

```markdown
## Bloqueante
- `src/login.ts:42` — query concatenada com `email` do body. SQLi.
  Use query parametrizada: `db.query('... WHERE email = $1', [email])`.

## Importante
- `src/uploads.ts:18` — validação de tipo só no cliente. Replique no servidor.

## Sugestão
- `src/utils.ts:7` — rename `d` para `daysSinceExpiry` para clareza.

## Pergunta
- `src/api.ts:90` — esse endpoint deve aceitar admin ou apenas o próprio usuário?
  A autorização atual permite qualquer usuário autenticado.

## ✓ Bom
- Boa cobertura de testes de erro em `src/login.test.ts`.
```

## Regras de ouro

- **Não aprove no automático.** Se não entendeu uma linha, pergunte.
- Prefira **uma pergunta precisa** a dez comentários genéricos.
- Separe **fato** ("este código permite X") de **opinião** ("eu preferiria Y").
- Se a mudança é grande, peça split ou uma descrição do fluxo antes de mergulhar.
- Respeite o estilo existente; não use review para refatorar por gosto pessoal.
- Ações destrutivas em código (delete em massa, migration irreversível) exigem confirmação explícita.
