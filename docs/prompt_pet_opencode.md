# Prompt para gerar os sprites do pet OpenCode

> Para a IA de imagem: **copie e cole o bloco abaixo**. As especificações técnicas
> de entrega (nomes de arquivo e tamanhos) estão depois do bloco.

---

## Prompt pronto

Crie um **mascote de desktop fofo e inofensivo inspirado na estética do OpenCode**:
um pequeno robô terminal voador, com corpo em formato de janela/console arredondada
em cinza escuro (`#161616` a `#242424`), contorno em cinza médio (`#4B4B4B`),
detalhes internos em cinza claro (`#AEAEAE` a `#FAFAFA`) e **um único acento de cor**:
azul-link `#6B8FFF`. Os olhos são dois pontos/cursores brilhantes nesse azul, com
um pequeno sinal `>_` ou `{ }` no "rosto", como se fosse um cursor de terminal.
Dê ao personagem duas asinhas curtas em forma de painéis/linhas de código, também
em cinza com detalhe azul. Expressão alegre e curiosa, nunca agressiva.

Estilo: ilustração cartoon/vetorial limpa, antialiasing, contornos netos,
iluminação suave. Sem gradientes coloridos, sem neon, sem glow exagerado,
sem sombra projetada no fundo, sem texto legível dentro da imagem e **sem armas,
garras, dentes afiados, olhos vermelhos ou qualquer pose de ataque**.
Não reproduza o logotipo oficial do OpenCode — apenas a vibe de terminal monospace.

Gere o mascote em **21 quadros de animação**, todos com o **mesmo personagem,
mesmas cores, mesmo enquadramento e fundo 100% transparente**. Cada quadro é
uma imagem quadrada de **128×128 px**, com o personagem centralizado ocupando
cerca de 85–95% do quadro e pelo menos 4 px de margem livre nas bordas.

Para cada direção, use 4 quadros de um ciclo de voo:
- **frame 0**: asas neutras, corpo na posição central;
- **frame 1**: asas erguidas, corpo ~2–3 px acima;
- **frame 2**: iguais ao frame 0;
- **frame 3**: asas abaixadas, corpo ~2–3 px abaixo.

Variações por direção (além do ciclo de asas):
- **up**: olhos/cursores deslocados para cima, corpo levemente inclinado para trás (~2°);
- **down**: olhos deslocados para baixo, asas mais erguidas, leve inclinação (~-2°);
- **left**: olhos e a antena/cursores para a esquerda, corpo inclinado ~-12°;
- **right**: olhos e a antena/cursores para a direita, corpo inclinado ~+12°;
- **idle**: olhos centralizados, sem inclinação, batida suave das asas;
- **blink**: mesma pose do idle, mas com os olhos fechados como duas linhas curtas.

Mantenha a escala idêntica entre todos os quadros; a única diferença entre os
frames é a posição das asas e o pequeno "bob" vertical de 2–3 px.

---

## Entrega esperada

Salve os PNGs (RGBA, fundo transparente) em:

```
__HOME__/Projetos/PetDesktop/assets/
```

Substituindo os arquivos atuais (o pet roxo anterior) por estes nomes exatos:

```
idle_0.png  idle_1.png  idle_2.png  idle_3.png
up_0.png    up_1.png    up_2.png    up_3.png
down_0.png  down_1.png  down_2.png  down_3.png
left_0.png  left_1.png  left_2.png  left_3.png
right_0.png right_1.png right_2.png right_3.png
blink.png
```

**Se a ferramenta só permitir gerar uma imagem única**, gere uma folha com
**7 colunas × 3 linhas**, cada célula de 128×128 px, fundo transparente, nesta
ordem exata (linha por linha):

```
idle_0 idle_1 idle_2 idle_3 up_0   up_1   up_2
up_3   down_0 down_1 down_2 down_3 left_0 left_1
left_2 left_3 right_0 right_1 right_2 right_3 blink
```

Eu faço o recorte automático depois. Nesse caso, avise apenas o caminho da folha.

## Checklist antes de entregar

- [ ] 21 imagens, todas 128×128 px, modo RGBA
- [ ] Fundo transparente de verdade (alpha = 0 fora do personagem)
- [ ] Personagem não cortado nas bordas
- [ ] Mesmo personagem e mesmas cores em todos os quadros
- [ ] Nenhum acesso de ataque, arma ou expressão agressiva
- [ ] Sem logotipo oficial do OpenCode copiado

## Referência útil

A paleta oficial do OpenCode (para consistência): fundo escuro `#0C0C0C`,
painéis `#161616`/`#242424`, bordas `#2E2E2E`/`#4B4B4B`, textos `#AEAEAE`/`#FAFAFA`
e único acento azul `#6B8FFF`. Fonte visual: terminal monospace, cantos quadrados
na interface (o mascote pode ter cantos arredondados).
Fonte: https://opencode.ai/brand
