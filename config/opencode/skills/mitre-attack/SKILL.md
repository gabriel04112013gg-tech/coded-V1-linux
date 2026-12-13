---
name: mitre-attack
description: Mapeie achados e cadeias de ataque para as táticas e técnicas do MITRE ATT&CK. Use em relatórios de pentest, threat modeling e documentação de cadeias de exploração.
---

# MITRE ATT&CK Mapping

Traduz "o que o atacante fez" para a linguagem do ATT&CK, permitindo comparar cobertura e comunicar a cadeia.

## Quando usar

- Descrever a cadeia de um achado (ex.: Initial Access → Execution → Impact).
- Completar seção de metodologia de relatório.
- Avaliar cobertura de detecção (哪些 táticas não foram testadas).
- Threat modeling de um sistema.

## Estrutura do ATT&CK

- **Tática** = o *porquê* da ação (objetivo do atacante).
- **Técnica** = o *como* (T4-digit ID).
- **Sub-técnica** = detalhamento (ID `Txxxx.001`).
- Matrizes: **Enterprise**, **Mobile**, **ICS**、**Cloud (via Enterprise)**.

### Táticas Enterprise (ordem típica da cadeia)

1. Reconnaissance
2. Resource Development
3. Initial Access
4. Execution
5. Persistence
6. Privilege Escalation
7. Defense Evasion
8. Credential Access
9. Discovery
10. Lateral Movement
11. Collection
12. Command and Control
13. Exfiltration
14. Impact

## Fluxo de mapeamento

1. **Escreva a ação em linguagem natural** a partir da evidência: "enviou payload via parâmetro `q` e o servidor executou `id`".
2. **Escolha a tática**: aqui é `Execution`.
3. **Escolha a técnica**: `T1059` Command and Scripting Interpreter; sub-técnica `T1059.004` Unix Shell se aplicável.
4. **Valide o ID no site oficial** antes de colar no relatório: <https://attack.mitre.org/>.
5. **Repita para cada passo** e monte a cadeia em ordem, marcando o que foi *verificado* vs. *hipotético*.
6. **Marque lacunas**: táticas que você não testou aparecem como "não avaliado", nunca como "não aplicável" sem justificativa.

## Algumas técnicas comuns (verify no site oficial)

| ID | Técnica | Tática |
|---|---|---|
| T1595 | Active Scanning | Reconnaissance |
| T1583 | Acquire Infrastructure | Resource Development |
| T1190 | Exploit Public-Facing Application | Initial Access |
| T1078 | Valid Accounts | Initial Access / Persistence / Defense Evasion |
| T1059 | Command and Scripting Interpreter | Execution |
| T1110 | Brute Force | Credential Access |
| T1552 | Unsecured Credentials | Credential Access |
| T1087 | Account Discovery | Discovery |
| T1021 | Remote Services | Lateral Movement |
| T1041 | Exfiltration Over C2 Channel | Exfiltration |
| T1486 | Data Encrypted for Impact | Impact |

> Estes IDs são orientativos. **Sempre confirme a redação e a sub-técnica em attack.mitre.org** — o conhecimento muda e um ID trocado invalida o mapeamento.

## Template de cadeia para relatório

```markdown
### Cadeia de ataque observada

| # | Ação verificada | Tática | Técnica | Evidência |
|---|---|---|---|---|
| 1 | Payload em `?q=` executou `id` no servidor | Execution | T1059.004 (Unix Shell) | saída "uid=33(www-data)..." |
| 2 | Leitura de `/var/www/.env` | Credential Access | T1552.001 (Credentials In Files) | token retornado na resposta |
| 3 | Tentativa de conexão ao host interno | Lateral Movement | T1021 (hipótese — não confirmado) | — |

**Não avaliado:** Persistence, Command and Control, Exfiltration
(fora da janela de teste / sem autorização para instalar agente).
```

## Regras de ouro

- **Mapear não é explorar.** Não use ATT&CK para justificar sair do escopo.
- Diferencie **observado**, **provável** e **hipotético** em cada linha.
- Uma técnica pode aparecer em várias táticas (ex.: T1078) — registre o contexto.
- Para ICS use o matrix de ICS; para mobile, o de Mobile. Não misture.
- Se o relatório também usa CVSS, mantenha os dois consistentes: o CVSS mede a vulnerabilidade; o ATT&CK descreve a cadeia.
