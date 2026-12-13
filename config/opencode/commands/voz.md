---
description: "Ativa a voz do CODE — escuta, corrige a transcrição e responde falando"
agent: voz
subagent: false
---

Modo VOZ — pedido do usuário: $ARGUMENTS

Execute o wrapper `code-voice` via shell (permissão em modo `ask`) conforme o pedido:

- **Sem argumentos / "escuta" / "ouve"**: `code-voice --once` — grava uma frase de 4s, mostra o microfone 🎤, corrige a transcrição pela IA, responde e fala.
- **"wake" / "espera" / "monitor"**: `code-voice` — fica em espera; diga **"CODE"** (ou aperte Enter) para abrir o microfone. Use Ctrl+C para sair.
- **"texto <frase>"**: `code-voice --text "<frase>" --tts none` — testa o cérebro sem microfone.
- **"app" / "celular" / "microfone do celular"**: rode `cd ~/Projetos/code-voice && ./serve-mobile.sh` em background e informe a URL HTTPS (`https://*.trycloudflare.com`) para abrir no celular. O app usa o microfone do celular; por padrão a voz do CODE sai no PC, e o celular mostra a animação circular futurista. Há um botão para ouvir no próprio celular.
- **"chat" / "conversar"**: `code-voice --chat` — chat por texto; cada resposta também é falada em voz alta.
- **"treinar"**: `code-voice --treinar` — aprende com os áudios em `~/Área de trabalho/etc./CODE-Treino-Voz/audios/`, gravações de ruído em `ruido/` e gera `vocabulario.txt`, `exemplos.jsonl` e `ruido.json`.
- **"debug"**: acrescente `--debug` ao comando escolhido para ver tudo que o monitor capta.

Depois reporte a saída real do comando: o que foi ouvido (`[ouvi]`), a frase corrigida (`[corrigido]`) e a resposta (`[code]`). Não invente resultados. Se não captar nada, sugira a ativação manual por Enter ou falar mais perto do microfone.
