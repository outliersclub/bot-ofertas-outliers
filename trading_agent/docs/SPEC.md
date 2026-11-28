# Agente de trading cripto: spec e plano de build

Status: **paper trading apenas**. Nenhum código envia ordens para uma exchange.

## 1. Arquitetura

Duas camadas que não se misturam:

| Camada | Quem | O que faz | Onde |
|---|---|---|---|
| Cérebro | Claude (sessão do Claude Code) | pesquisa, código, revisão noturna, releitura das escalações | `docs/`, `agent/review.py`, `runs/*/escalations.jsonl` |
| Reflexo | Jev (TypeSafe AI) ou `StubReflex` | julga cada candle, devolve saída tipada | `agent/reflex.py` |
| Código | Python determinístico | estado, gates, tamanho, risco, execução | `agent/state_engine.py`, `policy.py`, `risk.py`, `paper_broker.py` |

Regra central: **o modelo só julga**. Threshold, tamanho, limite e efeito colateral
moram em código. A camada de risco nem importa os módulos do modelo (há teste que
garante isso: `tests/test_core.py::test_risk_layer_never_reads_model_output`).

Fluxo por candle (`agent/loop.py`, método `Agent.step`):

```
dados ─▶ StateEngine (checagem causal) ─▶ RiskManager.check_portfolio (kill switch)
      ─▶ stop / take-profit em código
      ─▶ judge(Jev) ── erro, timeout ou fora do schema ─▶ HOLD
      ─▶ policy.decide: gates + quarter Kelly ── crisis ou conf < 0.60 ─▶ ESCALA
      ─▶ RiskManager.check_order ─▶ PaperBroker ─▶ runs/<sessão>/decisions.jsonl
```

## 2. Componentes

### Motor de estado: `agent/state_engine.py`
- Calcula mid, spread (bps), imbalance do top 10 do book, retorno do último
  candle e da janela, volatilidade realizada (por candle e anualizada), inventory
  como fração do equity, drawdown e pnl do dia.
- Causal: book, candles e campos extras (funding, OI) com timestamp depois do
  instante da decisão levantam `LookaheadError`. Candles entram pelo instante
  em que **fecharam**, nunca pelo de abertura.
- `Snapshot.to_prompt()` é a única entrada do Jev. Fica abaixo de 400 tokens,
  com estimativa conservadora de 3 caracteres por token, e levanta erro se passar.

### Schema Jev: `schemas/jev_schema_v1.json`, `agent/schema.py`
Cinco perguntas, avaliadas em paralelo numa chamada:

| Campo | Tipo | Valores |
|---|---|---|
| `regime` | choice | trending, mean_reverting, high_vol, crisis |
| `direction` | choice | long, short, neutral |
| `toxic_flow` | bool | |
| `setup_quality` | int | 0 a 3 |
| `risk_state` | choice | safe, near_limit, reduce |

Cada resposta traz `value` e `confidence` (probabilidade calibrada). Resposta
fora do tipo vira `SchemaError`, e o loop trata como HOLD. O mesmo schema vale
para BTCUSDT e ETHUSDT; um override por símbolo é só outro arquivo
`jev_schema_vN.json`.

### Policy: `agent/policy.py`
- Dispara só com: `setup_quality >= 2`, confiança de direção `> 0.80`,
  `risk_state == safe`, direção diferente de neutral e `toxic_flow == false`.
  O último é uma adição minha à spec original.
- Escala para o cérebro quando `regime == crisis` ou a confiança é `< 0.60`.
  Ao escalar, zera a posição e não abre nada novo até a próxima decisão válida.
- `risk_state == reduce` zera a posição.
- Tamanho: Kelly binário `f* = p - (1-p)/b`, com `b = 1.5` (take/stop), multiplicado
  por no máximo 0.25. O resultado é a fração do equity **arriscada até o stop**;
  o notional sai de `risco / distância do stop`, com stop = 2 x vol por candle x √4 e
  piso de 3x o spread.

### Risco: `agent/risk.py`
| Limite | Valor | Efeito |
|---|---|---|
| Drawdown máximo | 15% (o construtor recusa mais que isso) | dispara o kill switch |
| Perda diária máxima | 3% | dispara o kill switch |
| Posição máxima | 25% do equity | corta a ordem |
| Ordem máxima | 10% do equity | corta a ordem |
| Spread máximo para abrir | 25 bps | recusa a ordem |

Kill switch: arquivo `runs/<sessão>/KILL_SWITCH`. Checado antes de toda ordem.
Disparado, só deixa passar ordens que **reduzem** a posição, e o loop zera tudo e
para (`intent: halt`). Sobrevive a reinício do processo; só o operador rearma,
apagando o arquivo.

### Execução: `agent/paper_broker.py`
Ordem a mercado varrendo o book, mais 2 bps de slippage extra, taxa taker de 5 bps
e funding de 1 bp a cada 8 h, sempre cobrado como custo. Esses valores são
**estimativas**: troque pelos da sua conta e da exchange.

### Revisão noturna: `agent/review.py`
- Lê `decisions.jsonl`. Um acerto de direção conta quando o mid andou na direção
  prevista mais que o custo de ida e volta (14 bps por padrão) em 4 candles.
- Calcula o Brier score (o chute fixo em 0.5 dá 0.25; acima disso o modelo piora
  a decisão), a tabela de calibração por faixa, custos, motivos de HOLD,
  latência e erros do modelo.
- Com 200 ou mais decisões pontuadas e evidência de excesso de confiança ou
  Brier ≥ 0.25, escreve `schemas/jev_schema_v{N+1}.json`. **Só o texto das
  perguntas muda**; tipos, opções e risco ficam intactos (há teste para isso).
- O candidato não entra sozinho: `python -m agent.review promote vN` é o gate do
  operador.

## 3. Plano de build em seis fases

A spec pedia o AgenKit (agenkit.xyz) como harness. Não achei esse produto em
nenhuma busca, então as fases seguem o mesmo formato aqui, com um gate do
operador ao fim de cada uma. Fase concluída = testes verdes e gate aprovado.

| Fase | Entrega | Arquivos | Gate do operador | Status |
|---|---|---|---|---|
| 1. Spec | requisitos, limites, o que fica fora | `docs/SPEC.md` | aprovar limites de risco | feito |
| 2. Arquitetura | separação cérebro / reflexo / código | `docs/SPEC.md` §1–2 | aprovar fluxo | feito |
| 3. Plano | esta tabela | `docs/SPEC.md` §3 | aprovar ordem das fases | feito |
| 4. Build test-first | estado, schema, policy, risco, corretora, loop, revisão | `agent/*.py`, `tests/*.py` | `pytest` verde (38 testes) | feito |
| 5. Revisão | auditoria de lookahead, custos e risco; backtest com dados reais | `tests/`, `runs/` | relatório de revisão | **pendente** |
| 6. Ship | paper trading 24/7 com dados reais, depois cliente Jev real | `agent/loop.py`, `agent/reflex.py` | 30 dias de paper com Brier < 0.25 depois de custos | **pendente** |

Bloqueios da fase 5/6:
1. **Dados reais.** A rede deste ambiente recusou `api.binance.com`. O código de
   `binance_source` está pronto, mas não foi testado contra a API.
2. **Jev.** Não há documentação oficial pública da API; `JevClient._call` levanta
   `NotImplementedError`. Com a chave (`JEV_API_KEY`, nunca no repo) e a
   documentação, implementa-se `_call` e grava-se respostas reais para testes de
   contrato.
3. **Escalação.** Hoje grava em `runs/<sessão>/escalations.jsonl` e zera a posição.
   A releitura pelo cérebro é manual (abrir a sessão do Claude e ler o arquivo).

## 4. Como rodar

```bash
cd trading_agent
python3 -m pytest -q                                    # 38 testes
python3 -m agent.loop --replay data/sample_BTC.csv --run teste
python3 -m agent.review runs/teste                      # escreve runs/teste/review.md
python3 -m agent.loop --binance BTCUSDT --bars 60       # dados públicos, sem ordens
```

`data/sample_BTC.csv` é **sintético** (passeio aleatório com um crash). Serve
para testar o encanamento, não para medir edge.

Rotina noturna sugerida (cron, 03:17 UTC):

```cron
17 3 * * * cd /caminho/trading_agent && python3 -m agent.review runs/$(date -u -d yesterday +\%Y\%m\%d)
```
