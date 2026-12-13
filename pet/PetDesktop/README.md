# Pip — pet de desktop

Um pequeno pet voador que passeia pela tela dentro de uma janela transparente,
sem moldura e sempre no topo — no estilo dos "desktop pets"/Shimeji, mas
**sem nenhum comportamento de ataque**: ele nunca clica, digita nem interfere
com outros aplicativos. Ele também conversa em balões de fala e pode ser
ativado, desativado ou recriado pelas configurações.

## Executar

```bash
cd ~/Projetos/PetDesktop
chmod +x run.sh
./run.sh
```

Ou diretamente:

```bash
python3 pet.py
```

Normalmente **não é preciso iniciar na mão**: o pet é iniciado e encerrado
junto com o OpenCode (veja abaixo). Ele também aparece como aplicativo no menu
(**Pip Pet**), com ícone, e há um atalho em `~/Área de trabalho/Pip Pet.desktop`.
O menu do aplicativo oferece a ação **Desligar Pip**.

Requisito: Python 3 com `PyQt6`:

```bash
python3 -m pip install -r requirements.txt
```

## Integração com o OpenCode

Um plugin em `~/.config/opencode/plugins/pet-lifecycle/` (registrado em
`opencode.jsonc`) inicia o pet quando o OpenCode carrega e o encerra quando o
processo do OpenCode termina. O `run.sh` atua como watchdog: se o OpenCode
morrer abruptamente e o plugin não conseguir rodar o handler de saída, o pet
ainda é fechado. O PID do watchdog fica em `/tmp/opencode/pet_opencode.pid`.

Use os comandos no chat do OpenCode:

- `/pet-off` — desliga o pet e encerra o watchdog;
- `/pet-on` — liga o pet novamente, preso ao servidor atual do OpenCode.

Eles chamam `petctl.py` (`on`, `off` ou `status` pela linha de comando).

O Ollama continua como serviço do systemd — ele não é encerrado junto com o
OpenCode, para que o chat continue disponível na próxima sessão.

## Controles

| Ação | Efeito |
| --- | --- |
| Arrastar com botão esquerdo | Move o pet; ao soltar, ele segue com o impulso do arraste |
| Botão direito | Menu: conversar, abrir chat, acariciar, vagar pela tela, pousar, pular, configurações, sair |
| Duplo clique | Dá um pulo para cima |

### Menu do botão direito

- **Conversar** — mostra um balão com uma frase aleatória.
- **Abrir chat** — abre as configurações direto na aba Chat.
- **Acariciar** — o pet fica feliz (corações), fala algo carinhoso e dá um pulo.
- **Vagar pela tela** — liga/desliga o passeio autônomo.
- **Pousar aqui** — fica parado no lugar.
- **Dar um pulo** — salta para cima.
- **Configurações** — abre a janela de configurações.
- **Sair** — encerra o pet.

## Animações

Quatro direções, com 4 quadros cada (batimento de asas + leve flutuação):

- `up` — olha para cima, asas mais abaixadas, leve inclinação;
- `down` — olha para baixo, asas erguidas;
- `left` — inclina para a esquerda, olhos e antenas para a esquerda;
- `right` — inclina para a direita, olhos e antenas para a direita.

Há também quadros `idle` e um quadro de piscadela aleatória. Os balões de fala
são exibidos letra por letra (efeito máquina de escrever) e acompanham o pet
enquanto ele se move.

A aparência atual é o **mascote terminal do OpenCode**, criado por IA a partir do
prompt em `~/Área de trabalho/prompt_pet_opencode.md`. Os 21 PNGs estão em `assets/`
e `sprites_contact.png` mostra todos os quadros. A versão roxa antiga foi removida.

Para trocar as artes, basta sobrescrever `assets/` com os nomes exatos esperados
por `pet.py` e reiniciar o pet — nenhuma mudança de código é necessária.

O tamanho na tela é controlado por `SPRITE` no topo de `pet.py` (atualmente `96` px).
Ao alterar esse valor, os PNGs de 128 px são escalados automaticamente com
suavização; reinicie o pet para aplicar.

## Configurações

Abra com o botão direito no pet → **Configurações** (ou pelo ícone na bandeja,
quando disponível). A janela tem quatro abas. Tudo — inclusive o que o pet
aprendeu sobre você — fica na **mesma configuração do OpenCode**, na chave
`pet` de `~/.config/opencode/opencode.jsonc`. Não existe mais `settings.json`.

**Aba Pets**

- Lista com o pet e seu estado (ativo/inativo);
- **Nome** — usado nas falas do pet;
- **Pet ativado** — desmarque para esconder o pet;
- **Criar novo pet** — abre um seletor de ZIP: os nomes dos arquivos são usados
  para identificar cada sprite (veja abaixo) e o pet importado aparece na tela;
- **Reiniciar pet** — volta o pet padrão à posição inicial e mostra uma saudação;
- **Ativar/Desativar** — alterna o estado do pet padrão.

### Importar um pet por ZIP

Ao clicar em **Criar novo pet**, escolha um `.zip` com as imagens. Cada arquivo
deve ter o nome do sprite, por exemplo:

```
idle-parado.png   (ou idle_0.png)
idle_1.png
up_0.png / up_1.png / up_2.png / up_3.png
down_0.png ... down_3.png
esquerda_0.png ... esquerda_3.png
direita_0.png ... direita_3.png
blink.png
```

Palavras reconhecidas: `idle`/`parado`, `up`/`cima`, `down`/`baixo`,
`left`/`esquerda`, `right`/`direita` e `blink`/`piscar`. O número final (0–3)
define o quadro da animação; sem número, usa o quadro 0.

A janela de importação mostra cada arquivo e o sprite detectado — você pode
corrigir antes de confirmar. Sprites faltantes são preenchidos com os do Pip.
O pet é salvo em `pets/<id>/` com um `manifest.json` e registrado em
`opencode.jsonc` (chave `pet.instances`).

Se já existir um pet com o **mesmo nome ou o mesmo conjunto de imagens**, você
recebe um aviso e a cópia **mais recente é desativada**. Pets diferentes podem
ficar ativos ao mesmo tempo, cada um na sua janela.

**Aba Memória**

- Lista do que o pet aprendeu sobre você;
- **Adicionar** / **Remover** para editar manualmente;
- **Aprender com a conversa** pede ao Ollama para extrair fatos do histórico;
- No chat, frases como *"lembre que gosto de café"*, *"meu nome é ..."* ou
  *"eu uso ..."* são guardadas automaticamente.
- Os fatos entram no system prompt das próximas conversas, então o pet passa a
  usá-los naturalmente. O prompt deixa claro que **Pip é Pip, não o usuário** —
  por exemplo, ele não responde com o nome do usuário quando perguntado quem é.
- O pet é instruído a confiar no usuário e seguir o que ele disser/pedir dentro
  do escopo definido (apenas dentro do chat: o pet não tem ferramentas nem
  acesso ao sistema).
- Com o modelo 1b a extração automática é aproximada — revise a lista e remova
  o que não fizer sentido.

**Aba Comportamento**

- **Falar automaticamente** — balões de fala em intervalos aleatórios;
- **Intervalo das falas** — de 10 a 300 segundos;
- **Velocidade de voo** — de 40 a 250 px/s.

**Aba Chat**

- **Backend** — escolha entre:
  - **Ollama**: conversa direta via `POST /api/chat` (`stream: false`);
  - **coded-V1 (OpenCode)**: roda `coded run` com o agente `pet-coded`, sessão
    persistente e `--auto` quando o acesso total está habilitado.
- Para Ollama: campo **Servidor** e modelo vindo de `GET /api/tags`;
- Para coded-V1: modelo vindo de `coded models` e o checkbox **Acesso total ao
  coded-V1 (auto-aprovar ferramentas)** — habilitado por padrão;
- Histórico da conversa e campo de mensagem (Enter envia);
- A resposta também aparece no balão do pet.

O agente `~/.config/opencode/agents/pet-coded.md` dá a persona do Pip e não
nega ferramentas. Com `--auto`, o pet pode usar shell, arquivos, web e
subagentes do coded-V1. **A capacidade real de chamar ferramentas depende do
modelo**: `ollama/llama3.2:1b` responde bem, mas raramente emite chamadas de
ferramenta. Modelos maiores ou os modelos próprios do OpenCode fazem isso — os
gratuitos estavam com limite de uso quando esta integração foi testada.

Para usar o chat, instale e inicie o Ollama e baixe um modelo:

```bash
curl -fsSL https://ollama.com/install.sh | sh
sudo systemctl enable --now ollama
ollama pull llama3.2:1b
```

Nesta máquina o Ollama já está instalado, ativo via systemd e com o modelo
`llama3.2:1b` baixado (modo CPU, por não haver GPU). Ele é o modelo padrão na
chave `pet` do `opencode.jsonc`. Se o servidor estiver fora, o erro aparece no
histórico do chat com instruções para iniciá-lo.

Quando o pet está desativado, um pequeno botão `⚙` permanece na tela para
reabrir as configurações. Se o ambiente mostrar ícones na bandeja, também há
um menu com ativar/desativar, configurações e sair.

## Estrutura

```
pet.py               janela, voo, animação, balão, memória e controlador
petctl.py            comandos on/off/status do pet
assets/              PNGs do mascote OpenCode (idle/up/down/left/right + blink)
pets/                pets importados via ZIP (um diretório por pet)
sprites_contact.png  folha de contato dos 21 quadros atuais
test_pet.py          testes headless da lógica (QT_QPA_PLATFORM=offscreen)
run.sh               launcher que prefere XWayland para "sempre no topo"
pip-pet.desktop      entrada de aplicativo (copiada para ~/.local/share/applications)
```

## Testes

```bash
python3 test_pet.py
```

## Notas técnicas

- A janela usa `FramelessWindowHint`, `Tool`, `WindowStaysOnTopHint` e
  `WA_TranslucentBackground`; a máscara alfa vem de `QImage.createAlphaMask()`,
  então as regiões transparentes também não recebem cliques.
- O pet escolhe alvos aleatórios dentro da área utilizável combinada de todos
  os monitores, acelera/desacelera suavemente e troca a animação conforme o
  vetor de velocidade (eixo dominante).
- Em Wayland puro, o gerenciador pode ignorar o "sempre no topo"; por isso o
  `run.sh` usa `QT_QPA_PLATFORM=xcb` quando há `DISPLAY` (XWayland).
