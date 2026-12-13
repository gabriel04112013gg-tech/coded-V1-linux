---
name: git-workflow
description: Boas práticas de Git — commits atômicos, conventional commits, branches, rebase seguro, verificação antes de commit e tratamento de operações destrutivas. Use ao trabalhar com repositórios.
---

# Git Workflow

Histórico limpo e reversível facilita colaboração, bisect e rollback.

## Quando usar

- Fazer commits, abrir PR, resolver conflitos.
- Escrever mensagens de commit.
- Antes de operações que reescrevem histórico ou apagam dados.

## Regras de ouro

1. **Commits atômicos**: uma mudança lógica por commit. "Fix bug and add feature and update docs" é três commits.
2. **Commits pequenos e frequentes** > um commit gigante no fim do dia.
3. **Nada de segredos no histórico.** Se vazar, rotacione a credencial — removê-lo do HEAD não basta.
4. **Nunca reescreva histórico compartilhado** sem coordenação explícita.
5. **Operações destrutivas exigem confirmação explícita** (regra global): `reset --hard`, `clean -fd`, `push --force`, `branch -D`, `checkout -- .`, `restore --source`.

## Verificação antes de commit

```bash
git status                    # o que vai entrar?
git diff                      # revisar mudanças não staged
git diff --cached             # revisar o que está staged
git diff --check              # whitespace errors
git secret scan / gitleaks detect   # segredos (se disponível)
```

Checklist:
- [ ] Nenhum arquivo acidental (`.env`, `node_modules`, build, screenshot temporário).
- [ ] Nenhum segredo, token, senha ou dado real de produção.
- [ ] Testes relevantes passaram.
- [ ] Diff corresponde à mensagem do commit.

## Mensagens de commit (Conventional Commits)

```
<tipo>(<escopo opcional>): <descrição imperativa no presente>

[corpo opcional: por quê, não o quê]

[rodapé opcional: BREAKING CHANGE: ..., Refs: #123]
```

Tipos comuns: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, `ci`, `build`, `style`.

Exemplos:
```
feat(auth): adiciona login com OTP
fix(api): corrige IDOR no endpoint de pedidos
refactor(db): extrai query de usuários para repositório
```

- Imperativo: "adiciona", não "adicionado"/"adiciona agora".
- Linha do assunto ≤ 72 caracteres, sem ponto final.
- Corpo explica **motivo**, não repetição do diff.

## Branches

- Nome curto e descritivo: `feat/otp-login`, `fix/idor-pedidos`, `docs/api-auth`.
- Branch de vida curta; sincronize com a base antes do PR.
- Proteja `main`/`master`: PR + review + CI antes de merge.

## Rebase vs. merge

| Situação | Use |
|---|---|
| Branch local ainda não publicada | `rebase` para manter histórico linear |
| Branch já compartilhada / em PR | `merge` ou `rebase` **com coordenação** |
| Integrar mudanças da base | `git fetch && git rebase origin/main` (local) |

Se der conflito no rebase: resolva, `git add`, `git rebase --continue`. Em dúvida, `git rebase --abort` volta ao estado anterior.

## Operações destrutivas — procedimento seguro

Antes de qualquer uma, **pergunte ao usuário** e mostre o comando exato:

```bash
git reset --hard <ref>       # descarta mudanças no working tree e index
git clean -fd                # apaga arquivos untracked
git push --force             # reescreve remote
git branch -D <branch>       # força deleção de branch
git checkout -- <file>       # descarta mudanças locais no arquivo
```

Alternativas mais seguras: `git stash` antes de limpar, `git push --force-with-lease`, `git restore --staged` em vez de reset.

## Recuperação

- `git reflog` — seu melhor amigo; mostra movimentos de HEAD mesmo após reset.
- `git fsck --lost-found` — busca commits órfãos.
- `git bisect` — encontra commit que introduziu bug (bom/ ruins).

## Erros comuns

- `git add .` sem revisar — inclui lixo e às vezes segredo.
- Commitar direto na branch protegida "porque era rápido".
- `git pull` com mudanças locais gerando merge commit desnecessário (prefira `fetch + rebase`).
- Deixar PR enorme — difícil de revisar; split em commits/PRs menores.
- Achar que `git rm --cached` apaga segredo do histórico — não apaga; rotacione a credencial.
