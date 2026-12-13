---
description: "Entra no modo UPDATE — você instala a versão nova; o coded reaplica o CODE e preserva tudo"
agent: update
subagent: false
---

Modo UPDATE — pedido do usuário:

$ARGUMENTS

CODED_UPDATE_COMMAND_V1

Siga o fluxo do modo UPDATE: mostre a versão atual, a versão do binário e o estado do rebrand. **Nunca rode `opencode upgrade` nem baixe/instale binários** — a atualização da versão é feita pelo usuário. Se ele ainda não instalou a versão nova, mostre `curl -fsSL https://opencode.ai/v2/install | bash` e pare. Depois que ele confirmar, peça confirmação explícita e rode `~/.local/bin/coded-update` (com o caminho do binário, se informado outro). Verifique e reporte a saída real dos comandos.

A preservação automática é feita por `coded-preserve`: a cada execução de `coded`, ele detecta troca de versão do OpenCode, reaplica o rebrand e restaura todos os arquivos do CODE a partir de `~/.local/share/coded/release/`. Use `coded-preserve --check` para verificar e `coded-preserve --force` para reaplicar manualmente. Este comando não precisa de token; alterações manuais no CODE fora do `/update` exigem `coded-unlock <token>`.
