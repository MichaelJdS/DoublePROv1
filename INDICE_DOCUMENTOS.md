# 📚 ÍNDICE — QUAL DOCUMENTO LER?

Guia para a outra IA encontrar o que precisa.

---

## 🎯 CENÁRIOS

### "Explique rapidinho como o sistema funciona"
**→ Leia:** [CHEAT_SHEET_2MIN.md](CHEAT_SHEET_2MIN.md) (2 minutos)

Respostas em bullet points. Tudo que precisa saber em pouco tempo.

---

### "Como vocês conectam no Blaze? Qual a arquitetura?"
**→ Leia:** [CONEXAO_BLAZE_TECNICO.md](CONEXAO_BLAZE_TECNICO.md)

- JWT + WebSocket WSS
- REST fallback
- SQLite storage
- Código Python com exemplos

---

### "Quero a visão completa: coleta → análise → saída"
**→ Leia:** [RADIMI_SISTEMA.md](RADIMI_SISTEMA.md)

- Visão geral com diagramas
- 12 experts (resumo de cada)
- Proteções de banca
- API HTTP
- Setup completo
- **Melhor para explicar pra alguém que não conhece nada**

---

### "Como cada um dos 12 experts funciona?"
**→ Leia:** [DETALHES_12_EXPERTS.md](DETALHES_12_EXPERTS.md)

Detalhe profundo de cada:
- Miner, Catalog, Markov, Streak, White, Momentum, Alternation
- Volatility, AntiDrift, Sybil, Chaos, Hermes
- Oracle (pesos adaptativos)
- Correlation Guard
- Votação final

---

### "Mostre passo-a-passo como uma rodada é processada"
**→ Leia:** [FLUXO_VISUAL.md](FLUXO_VISUAL.md)

Diagramas ASCII de:
1. Inicialização
2. Coleta em tempo real
3. Armazenamento
4. Análise
5. Votação
6. Proteções
7. API
8. Dashboard
9. Ciclo completo

---

### "Preciso entender a segurança e proteção de banca"
**→ Leia:** [RADIMI_SISTEMA.md](RADIMI_SISTEMA.md) seção **"🛡️ PROTEÇÃO DE BANCA"**

Ou todo [CHEAT_SHEET_2MIN.md](CHEAT_SHEET_2MIN.md)

---

### "Como rodar o sistema?"
**→ Leia:** [RADIMI_SISTEMA.md](RADIMI_SISTEMA.md) seção **"⚙️ CONFIGURAÇÃO INICIAL"**

3 passos:
1. `pip install -r requirements.txt`
2. `python set_token.py`
3. `python start.py`

---

### "Qual é a API HTTP disponível?"
**→ Leia:** [RADIMI_SISTEMA.md](RADIMI_SISTEMA.md) seção **"📡 API HTTP EXPOSTA"**

Endpoints:
- `/signal` — último sinal
- `/analysis` — estado motor
- `/stats` — totais
- `/history` — histórico sinais

---

### "Qual arquivo do código fazer o quê?"
**→ Leia:** [RADIMI_SISTEMA.md](RADIMI_SISTEMA.md) seção **"📁 ESTRUTURA"**

| Arquivo | Função |
|---------|--------|
| `start.py` | Launcher que inicia tudo |
| `coletor.py` | Coleta Blaze + HTTP API |
| `analisador.py` | Motor 9 experts |
| `pantheon_engine.py` | Orquestrador 12 experts |
| `otimizador_estrategias.py` | Mining de padrões |
| `agents/` | 5 experts novos |

---

## 📊 ESTRUTURA DOS DOCUMENTOS

```
CHEAT_SHEET_2MIN.md
├─ O quê?: Síntese executiva
├─ Conexão: JWT + WebSocket
├─ 12 Experts: Nomes só
├─ Proteções: Tabela
└─ Setup: 3 comandos

CONEXAO_BLAZE_TECNICO.md
├─ Autenticação: JWT detalhe
├─ WebSocket: código Python
├─ REST fallback: URLs e tratamento
├─ Database: schema SQLite
├─ Sincronização: preenchimento gaps
└─ Testes: curl commands

RADIMI_SISTEMA.md
├─ Visão geral: diagrama completo
├─ Conexão Blaze: 4 passos
├─ 12 Experts: tabela com função
├─ Proteções: mecanismo 3-níveis
├─ API HTTP: endpoints
├─ Dashboard: screenshot ASCII
├─ Setup: passo a passo
└─ Performance: learning loop

DETALHES_12_EXPERTS.md
├─ Estrutura: /agents/ + analisador.py
├─ Expert 1-12: código Python
├─ Oracle: Q-Learning
├─ ATLAS: árvore padrões
├─ TITAN: pattern discovery
├─ Votação: quorum + fusion
└─ Correlation Guard: redundância

FLUXO_VISUAL.md
├─ 1. Inicialização: 3 processos
├─ 2. Coleta: WebSocket → DB
├─ 3. Storage: tabela games
├─ 4. Análise: 12 experts paralelo
├─ 5. Sinal: votação cenário
├─ 6. Proteção: banca levels
├─ 7. Freeze: regime shift
├─ 8. Anti-drift: neural
├─ 9. API: endpoints
├─ 10. Dashboard: layout
├─ 11. Otimizador: mining background
└─ 12. Ciclo: T=0s até T=8s
```

---

## 🔍 BUSCA RÁPIDA

| Pergunta | Arquivo | Seção |
|----------|---------|-------|
| Que é um expert? | DETALHES_12_EXPERTS | Cada um descrito |
| Como conecta Blaze? | CONEXAO_BLAZE_TECNICO | Autenticação |
| Qual API usar? | RADIMI_SISTEMA | 📡 API HTTP |
| Setup inicial? | RADIMI_SISTEMA | ⚙️ Configuração |
| Proteção banca? | RADIMI_SISTEMA | 🛡️ Proteção |
| Fluxo passo-a-passo? | FLUXO_VISUAL | 1️⃣2️⃣ Ciclo |
| Código exemplo? | CONEXAO_BLAZE_TECNICO | REST fallback |
| Experts nomes? | CHEAT_SHEET_2MIN | 🤖 Os 12 Experts |
| Threshold? | CHEAT_SHEET_2MIN | ⚠️ Pontos Críticos |
| Banca levels? | FLUXO_VISUAL | 6️⃣ Proteção |

---

## 📱 PARA COMPARTILHAR

### Com gerente/não-técnico:
→ [RADIMI_SISTEMA.md](RADIMI_SISTEMA.md)

Tem visão geral, diagrama, não muito técnico.

### Com outro dev:
→ [CONEXAO_BLAZE_TECNICO.md](CONEXAO_BLAZE_TECNICO.md) + [DETALHES_12_EXPERTS.md](DETALHES_12_EXPERTS.md)

Código Python, arquitetura técnica.

### Com data scientist:
→ [DETALHES_12_EXPERTS.md](DETALHES_12_EXPERTS.md)

Algoritmos, estatística, machine learning.

### Com product manager:
→ [CHEAT_SHEET_2MIN.md](CHEAT_SHEET_2MIN.md) + [RADIMI_SISTEMA.md](RADIMI_SISTEMA.md)

Resumo + visão geral sem muita técnica.

---

## 🚀 ORDEM DE LEITURA (Recomendada)

Se a outra IA nunca viu o projeto:

1. **[CHEAT_SHEET_2MIN.md](CHEAT_SHEET_2MIN.md)** (2 min)
   - O que é, como conecta, 12 experts, proteção

2. **[FLUXO_VISUAL.md](FLUXO_VISUAL.md)** (5 min)
   - Ver passo-a-passo uma rodada processada

3. **[RADIMI_SISTEMA.md](RADIMI_SISTEMA.md)** (10 min)
   - Visão completa com mais detalhe

4. **[CONEXAO_BLAZE_TECNICO.md](CONEXAO_BLAZE_TECNICO.md)** (5 min)
   - Profundidade técnica da conexão

5. **[DETALHES_12_EXPERTS.md](DETALHES_12_EXPERTS.md)** (15 min)
   - Se quiser entender cada expert

**Total:** ~40 minutos pra dominar.

---

## 📝 VERSÃO DO SISTEMA

| Item | Valor |
|------|-------|
| Versão | 3.2 |
| Motor | PANTHEON ENGINE |
| Experts | 12 |
| Experts no agent/ | 5 (Sybil, Chaos, Hermes, Oracle, Atlas, Titan) |
| Experts em analisador.py | 9 |
| Proteção Banca | 3 níveis |
| Micro-regimes | 18 |
| Database | SQLite |
| API | HTTP + WebSocket |
| Dashboard | HTML local |

---

## 🎓 CONCEITOS-CHAVE

| Termo | Significado | Onde Ler |
|-------|-------------|---------|
| **JWT** | JSON Web Token (autenticação Blaze) | CONEXAO_BLAZE_TECNICO |
| **Expert** | Uma IA que vota em RED/BLACK | DETALHES_12_EXPERTS |
| **Quorum** | Mínimo 3 experts concordando | RADIMI_SISTEMA |
| **Confidence** | Confiança de um sinal (0-1) | CHEAT_SHEET_2MIN |
| **Threshold** | Mínimo confidence pra emitir sinal | RADIMI_SISTEMA |
| **Banca Level** | NORMAL/ALERT/LOCKDOWN | FLUXO_VISUAL |
| **Regime** | Padrão estatístico atual (18 tipos) | DETALHES_12_EXPERTS |
| **Fusion** | Dempster-Shafer (combina evidências) | RADIMI_SISTEMA |
| **Correlation Guard** | Penaliza redundância entre experts | DETALHES_12_EXPERTS |
| **Anti-Drift** | Detecta degradação performance | DETALHES_12_EXPERTS |
| **Signal** | ENTER ou EXIT (saída do sistema) | CHEAT_SHEET_2MIN |

---

## 🆘 SE TIVER DÚVIDA

**"Como funciona X?"**

1. Procure no índice acima (tabela Busca Rápida)
2. Se não achar, leia RADIMI_SISTEMA (mais completo)
3. Se for técnico/código, leia DETALHES_12_EXPERTS
4. Se for conexão, leia CONEXAO_BLAZE_TECNICO
5. Se for visual/fluxo, leia FLUXO_VISUAL

---

**Criado em:** 25/05/2026  
**Versão:** 1.0  
**Arquivos gerados:** 5 + este índice
