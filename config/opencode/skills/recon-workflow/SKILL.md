---
name: recon-workflow
description: Metodologia de reconhecimento para pentest — do gate de autorização à enumeração ativa, com disciplina de escopo e limites de taxa. Use antes de qualquer teste contra alvo externo.
---

# Recon Workflow

Coleta e organiza informação sobre o alvo **dentro do escopo autorizado**, sem causar impacto.

## Gate obrigatório (faça primeiro, sempre)

Antes de qualquer teste ativo contra alvo que você não possui, exija:

- [ ] Autorização **por escrito** (documento, ticket ou e-mail).
- [ ] Escopo explícito: domínios, IPs, sistemas e o que está fora.
- [ ] Janela de tempo acordada.
- [ ] Regras de engajamento (rate limit, horários, o que é proibido).

Se o alvo estiver ausente ou ambíguo: **pare e pergunte**. Nunca teste fora do escopo.
Em engajamentos, não use modos de auto-aprovação; comandos de ataque passam pelo modo `ask`.

## Fases

### 1. Passivo (sem tocar no alvo)

Objetivo: entender superfície sem gerar tráfego contra o alvo.

- OSINT: site público, redes sociais, repositórios, documentação, jobs posts.
- DNS: `dig`, `nslookup`, consultas a fontes públicas.
- Certificate Transparency: `crt.sh`, `certspotter` — descubra subdomínios históricos.
- Motores de busca: `site:exemplo.com`, arquivos expostos, paste sites.
- WHOIS/RDAP: titular, datas, nameservers.
- Repositórios: GitHub/GitLab do domínio, segredos vazados (reportar, não usar).

Saída: lista de ativos candidatos com origem de cada informação.

### 2. Validação de escopo

Para cada ativo descoberto, marque: **dentro**, **fora** ou **ambíguo → perguntar**.
Logue a decisão. Subdomínio descoberto via certificado não significa autorização automática.

### 3. Ativo leve (respeitando a janela)

- Resolução DNS e checagem de hosts vivos (`nmap -sn` com ritmo controlado).
- Portas/services: `nmap -sS -sV --top-ports` com `-T2`/`-T3`, nunca `-T5` sem acordo.
- Web: `curl -I`, `whatweb`, `ffuf` com `-rate` baixo e threads limitadas.
- Fingerprinting: headers, cookies, tecnologias, versões, erros padrão.
- endpoints: robots.txt, sitemap.xml, /.well-known, API docs (Swagger/OpenAPI).

### 4. Mapeamento e priorização

Monte uma matriz simples:

| Ativo | Tecnologia | Superfície | Interessante? | Próximo passo |
|---|---|---|---|---|
| app.exemplo.com | React + API | login, upload | sim | testar authz |

Priorize: (1) exposição pública, (2) autenticação/authorization, (3) entrada de dados do usuário,
(4) componentes desatualizados, (5) configuração.

## Disciplina operacional

- Respeite **limites de taxa** e janelas acordadas. Sem DoS, sem varredura em massa, sem infraestrutura crítica.
- Prefira **dados sintéticos/canários** para testes de exfiltração.
- Não armazene segredos descobertos fora do workspace do engajamento; nunca envie para a web.
- Ações destrutivas (DELETE, modificar dados, encerrar serviço) exigem confirmação explícita.
- Registre **tudo** em arquivo de notas com timestamp: comando, alvo, resultado. Isso vira o apêndice do relatório (use `pentest-reporting`).

## Entregável do recon

```markdown
## Superfície mapeada
- <ativo> — <tecnologia> — <origem da descoberta> — <dentro/fora do escopo>

## Hipóteses a testar
1. <ex.: upload aceita extensão arbitrária> — base: <evidência>
2. <ex.: API expõe IDs sequenciais> — base: <evidência>

## Não testado (e motivo)
- <ex.: subdomínio staging — aguardando confirmação de escopo>
```

## Erros comuns

- Tratar "achou no crt.sh" como autorização.
- Rodarscan agressivo antes de validar janela/rate limit.
- Perder a origem de cada achado e não conseguir reproduzir depois.
- Ficar preso em enumerar infinite subdomínios sem avançar para teste de verdade.
- Anotar segredo descoberto em arquivo temporário fora do workspace.
