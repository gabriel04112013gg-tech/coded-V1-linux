---
name: testing-patterns
description: Padrões práticos de testes automatizados — pirâmide, nomenclatura, AAA/Given-When-Then, casos de borda, mocks e controle de flakiness. Use ao escrever ou revisar testes.
---

# Testing Patterns

Testes são especificação executável: devem falhar quando o comportamento muda e passar quando está correto.

## Quando usar

- Escrever testes para nova funcionalidade ou bug fix.
- Revisar testes existentes (use junto com `code-review`).
- Diagnosticar teste instável (flaky).

## Pirâmide de testes

```
        /\
       /E2E\        poucos, fluxos críticos, lentos
      /------\
     / Integ. \     API + DB, número moderado
    /----------\
   /   Unitário \   muitos, rápidos, determinísticos
  /______________\
```

- **Unitário**: uma unidade, sem I/O real. Rápido, barato, many.
- **Integração**: módulos juntos, com DB/HTTP real ou fake fiel (testcontainers, sqlite em memória).
- **E2E**: fluxo do usuário de ponta a ponta. Use com parcimônia — lento e frágil.
- Regra: **o que pode ser testado na camada mais baixa, deve ser**.

## Estrutura de um teste

Use **AAA** (Arrange-Act-Assert) ou **Given-When-Then**:

```typescript
it('rejeita senha com menos de 8 caracteres', () => {
  // Arrange
  const input = { email: 'user@exemplo.com', password: 'abc' };

  // Act
  const result = validateSignup(input);

  // Assert
  expect(result.ok).toBe(false);
  expect(result.errors).toContainEqual(
    expect.objectContaining({ field: 'password' })
  );
});
```

- Nome descreve **comportamento**, não implementação: "rejeita senha curta" > "testa validateSignup".
- **Uma asserção de comportamento por teste** (agrupar asserções relacionadas é ok).
- Setup compartilhado em `beforeEach`; mas cuidado com estado oculto entre testes.

## O que cobrir

| Categoria | Exemplos |
|---|---|
| Happy path | entrada válida, resultado esperado |
| Borda | 0, 1, limite máximo, string vazia, unicode, timezone |
| Erro | input inválido, recurso não encontrado, permissão negada |
| Nulo/ausente | `null`, `undefined`, campo omitido, array vazio |
| Estado | primeira chamada vs. segunda, retry, idempotência |
| Concorrência | duas operações simultâneas, race condition |
| Segurança | authz negado, input malicioso, token expirado |

## Mocks: faça certo

- **Mock no limite do sistema** (HTTP, DB, filesystem, relógio, random), não em helper interno.
- Prefira **fake fiel** a mock com comportamento inventado (ex.: repositório em memória que realmente filtra).
- Se o mock é tão complexo que você testa o mock, o design está acoplado — extraia a lógica.
- Sempre restaure mocks após o teste (`afterEach(() => jest.restoreAllMocks())`).

## Determinismo e flakiness

- Controle tempo: `jest.useFakeTimers()`, injete `clock`, evite `Date.now()` direto.
- Controle random: seed fixa ou inject de `rng`.
- Não dependa de ordem de execução nem de estado compartilhado.
- Teste de integração com DB: transação + rollback ou container descartável por suíte.
- **Flaky não é "rerun e passa".** Isole a causa, corrija ou qua rentene com limite e sinalize.

## Cobertura

- Coverage é **sinal**, não meta: 100% não garante ausência de bug.
- Prefira cobrir branches de negócio e erros do que linhas triviais (getters, interfaces).
- Use mutation testing (ex.: Stryker) quando quiser medir qualidade real dos testes.

## Checklist antes de commitar testes

- [ ] O teste falha se eu reverter a correção/funcionalidade? (prova de valor)
- [ ] Não usa dado real/sensível — apenas sintético.
- [ ] Não depende de rede externa, horário ou random não controlado.
- [ ] Nome claro e específico.
- [ ] Setup e teardown limpos.
- [ ] Roda rápido e em paralelo sem conflito.

## Anti-padrões

- `expect(result).toBeTruthy()` quando você saberia checar o valor exato.
- Testar detalhe interno (nome de variável privada) —Refactoring quebra sem mudar comportamento.
- Um `describe` com 20 casos重复 o mesmo setup com números diferentes — use `it.each`/parametrize.
- `sleep(1000)` esperando algo assíncrono — use espera condicional/polling com timeout.
