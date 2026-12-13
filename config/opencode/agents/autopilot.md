---
description: "MODO AUTOPILOT (opt-in): executa qualquer ferramenta sem pedir autorizacao. NAO usar em engajamentos de pentest."
mode: primary
# Regras de agente sao anexadas DEPOIS das regras globais; a ultima correspondencia vence.
# Isto sobrescreve os "ask" globais de shell/edit. Cuidado: inclui leitura de .env,
# acesso a diretorios externos, escrita de arquivos e comandos de shell sem confirmacao.
permissions:
  - action: "*"
    resource: "*"
    effect: allow
---
