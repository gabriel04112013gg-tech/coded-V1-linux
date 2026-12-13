---
name: owasp-wstg
description: Checklist de testes de segurança web e APIs baseado em OWASP WSTG v4.2, OWASP Top 10 2021 e OWASP API Top 10 2023. Use ao planejar ou executar testes de aplicação web/API.
---

# OWASP WSTG & Top 10 Checklist

Guia de cobertura para testes de aplicações web e APIs. **Só aplique dentro de escopo autorizado** (veja `recon-workflow`).

## WSTG v4.2 — categorias

| ID | Área | O que testar |
|---|---|---|
| WSTG-INFO | Information Gathering | metadados, arquivos, robots, erros, headers, motores de busca |
| WSTG-CONF | Configuration & Deployment | defaults, ports, ADMIN consoles, methods HTTP, headers de segurança, CORS |
| WSTG-IDNT | Identity Management | unicidade de IDs, enumeração de usuários, ciclo de vida de contas |
| WSTG-ATHN | Authentication | bypass, brute force (com limite!), sessão after logout, OTP, reset de senha |
| WSTG-ATHZ | Authorization | IDOR/BOLA, escalation horizontal/vertical, bypass de controle de acesso |
| WSTG-SESS | Session Management | cookies (HttpOnly/Secure/SameSite), fixation, timeout, CSRF, token previsível |
| WSTG-INPV | Input Validation | SQLi, XSS (reflected/stored/DOM), command injection, SSRF, path traversal, upload, template injection |
| WSTG-ERRH | Error Handling | stack traces, mensagens verbose, behavior inconsistente |
| WSTG-CRYP | Cryptography | TLS, algoritmos fracos, aleatoriedade, armazenamento de segredos |
| WSTG-BUSL | Business Logic | fluxo de compra, preço negativo, replay, race condition, limites não validados |
| WSTG-CLNT | Client-Side | DOM XSS, JavaScript, localStorage, CORS, postMessage, clickjacking |
| WSTG-APID | API Testing | schema, authz por objeto, rate limit, mass assignment, GraphQL |

Consulte o índice oficial: <https://owasp.org/www-project-web-security-testing-guide/latest/>.

## OWASP Top 10 (2021) — mapeamento rápido

| ID | Categoria | Teste típico |
|---|---|---|
| A01 | Broken Access Control | IDOR, escalada, forçar navegação, CORS mal configurado |
| A02 | Cryptographic Failures | dados sensíveis sem criptografia, hash fraco, TLS antigo |
| A03 | Injection | SQLi, NoSQLi, command injection, XSS |
| A04 | Insecure Design | fluxo sem validação de negócio, falta de threat modeling |
| A05 | Security Misconfiguration | debug ligado, default creds, headers ausentes, directory listing |
| A06 | Vulnerable/Outdated Components | versões antigas, CVEs conhecidos, dependências sem patch |
| A07 | Identification & Auth Failures | credential stuffing, sessão fraca, reset inseguro |
| A08 | Software & Data Integrity | desserialização insegura, update sem assinatura, CI comprometido |
| A09 | Logging & Monitoring Failures | sem log de auth, sem alerta, log com dado sensível |
| A10 | SSRF | URL controlada pelo usuário acessando rede interna/metadata |

## OWASP API Top 10 (2023)

| ID | Categoria |
|---|---|
| API1 | Broken Object Level Authorization (BOLA/IDOR) |
| API2 | Broken Authentication |
| API3 | Broken Object Property Level Authorization (mass assignment / excessive exposure) |
| API4 | Unrestricted Resource Consumption (rate limit, tamanho, custo) |
| API5 | Broken Function Level Authorization |
| API6 | Unrestricted Access to Sensitive Business Flows |
| API7 | Server Side Request Forgery (SSRF) |
| API8 | Security Misconfiguration |
| API9 | Improper Inventory Management (versões antigas, shadow APIs) |
| API10 | Unsafe Consumption of APIs (third-party) |

Confirme IDs e redação no site oficial antes de citar em relatório:
<https://owasp.org/API-Security/editions/2023/en/0xa0-t10-data/>.

## Fluxo de execução

1. **Planeje** com base no escopo: nem todas as categorias se aplicam.
2. **Teste uma hipótese por vez**, com payload controlado e dados sintéticos.
3. **Documente** comando, request/response, timestamp e impacto verificado.
4. **Classifique** com `cvss-scoring` (use CWE quando aplicável).
5. **Reporte** com `pentest-reporting`; inclua o que não foi testado e por quê.

## Regras de ouro

- Whitelist > blacklist. Valide no servidor, nunca só no cliente.
- Teste autorização **em todo endpoint**, não apenas no login.
- Um 403 inconsistente é pista, não conclusão: confirme com segunda conta/ID.
- Para brute force e fuzzing, **respeite rate limit e janela acordada**. Nunca transforme teste em DoS.
- Não armazene tokens/senhas descobertos fora do workspace do engajamento.
