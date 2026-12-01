# Backtest

## Rodada 2: dados de 2024–2026 (28/11/2026)

O modelo continua sendo o **StubReflex** (heurística de teste); o Jev não entrou.
Candles de 1 hora baixados com `agent/dados.py`:

| Arquivo | Fonte | Candles | Período |
|---|---|---|---|
| `BTCUSDT_1h_binance.csv` | Binance Data | 25.488 | 01/01/2024 a 28/11/2026 |
| `ETHUSDT_1h_binance.csv` | Binance Data | 25.488 | 01/01/2024 a 28/11/2026 |
| `SPY_1h_yahoo.csv` (S&P 500) | Yahoo Finance | 3.471 | 29/11/2024 a 27/11/2026 |
| `EURUSDX_1h_yahoo.csv` | Yahoo Finance | 12.276 | 29/11/2024 a 27/11/2026 |
| `PETR4_SA_1h_yahoo.csv` | Yahoo Finance | 3.456 | 29/11/2024 a 27/11/2026 |

Conferência: o BTC fecha 17/11/2026 a US$ 64.732, perto dos US$ 65.017 que a
Fortune publicou no mesmo dia. Nenhum buraco nos dados de cripto; nas ações e no
câmbio, os buracos são fins de semana e feriados. O Yahoo só tem candle de 1 hora
dos últimos ~730 dias.

Para baixar de novo:

```bash
python3 -m agent.dados binance BTCUSDT 1h 2024-01 2026-11-27
python3 -m agent.dados binance ETHUSDT 1h 2024-01 2026-11-27
python3 -m agent.dados yahoo SPY 1h
python3 -m agent.dados yahoo EURUSD=X 1h
python3 -m agent.dados yahoo PETR4.SA 1h
```

Resultados com US$ 10.000 iniciais. Custos estimados em `agent/backtest.py`
(cripto 14 bps ida e volta, SPY 5, EUR/USD 2, PETR4 10,5).

| | Agente | Agente, custo 2x | Comprar e segurar | Queda máx. agente | Queda máx. comprar e segurar | Entradas | Custos | Brier |
|---|---|---|---|---|---|---|---|---|
| BTC | **−1,9%** | −3,2% | +41,1% | 5,3% | 55,7% | 191 | US$ 202 | 0,410 |
| ETH | **−2,5%** | −3,9% | −27,6% | 5,6% | 69,2% | 178 | US$ 189 | 0,394 |
| SPY | **−5,0%** | −5,0% | +20,9% | 5,0% | 19,4% | 192 | US$ 71 | 0,369 |
| EUR/USD | **−2,3%** | −3,9% | +3,5% | 2,8% | 9,6% | 1.233 | US$ 178 | 0,385 |
| PETR4 | **+9,5%** | +7,7% | +8,3%* | 5,1% | 31,9% | 360 | US$ 259 | 0,378 |

\* Sem dividendos: o preço do Yahoo não soma proventos, e a PETR4 paga muitos.
Comprar e segurar foi melhor do que a tabela mostra.

Leitura:
- **Perdeu em 4 de 5 mercados.** Em todos, o Brier ficou entre 0,37 e 0,41, bem
  pior que os 0,25 de chutar 50%. A heurística erra a direção com muita confiança.
- **A PETR4 parece sorte.** O ganho veio quase todo da primeira metade (+8,5%); na
  segunda, +0,9%. O Brier é tão ruim quanto nos outros mercados.
- **No ETH, perder 2,5% contra −27,6% de comprar e segurar não é mérito:** o agente
  ficou de fora quase o tempo todo. Ficar parado teria feito melhor.
- **O risco segurou:** queda máxima entre 2,8% e 5,6% em todos os mercados, contra
  até 69% de quem comprou e segurou. O kill switch não disparou nenhuma vez.
- **Conclusão:** esta heurística não deve operar dinheiro. O critério de desligar da
  SPEC (Brier ≥ 0,25 depois de 200 decisões) foi atingido em todos os mercados.

Limites: book sintético (spread fixo), candles de 1 hora sem os gaps de abertura
das ações, carregamento (aluguel, swap, funding) como custo fixo, e o custo de
ficar posicionado de um dia para o outro não é cobrado à parte.

## Rodada 1: dados antigos (EUR/USD 2017–2018, Google 2004–2013)

### O que foi testado

O agente inteiro: estado, modelo, gates, quarter Kelly, camada de risco e custos.
O modelo é o **StubReflex**, a heurística de teste. O Jev não entrou, porque ainda
não há API documentada. Este resultado julga o encanamento e a heurística, não o Jev.

Dados históricos reais, embutidos no pacote `backtesting` do PyPI (licença AGPL,
por isso os CSVs não vão para o git):

| Arquivo | Mercado | Candles | Período |
|---|---|---|---|
| `data/EURUSD_1h.csv` | EUR/USD, 1 hora | 5.000 | 19/04/2017 a 07/02/2018 |
| `data/GOOG_1d.csv` | ação do Google, diário | 2.148 | 19/08/2004 a 01/03/2013 |

O mesmo pacote traz BTC/USD, mas em candles mensais (156 no total), poucos demais.
A rede deste ambiente bloqueia as fontes de dados de mercado (Binance, Yahoo, Stooq,
FRED, CoinGecko); só o PyPI responde.

Para baixar os dados:

```bash
pip download --no-deps backtesting -d /tmp/bt && cd /tmp/bt && python3 -m zipfile -e backtesting-*.whl x
cp x/backtesting/test/EURUSD.csv  trading_agent/data/EURUSD_1h.csv
cp x/backtesting/test/GOOG.csv    trading_agent/data/GOOG_1d.csv
```

Custos usados (estimativas de varejo, em `agent/backtest.py`):

| Mercado | Ida e volta | Carregamento |
|---|---|---|
| EUR/USD | 2 bps (spread + slippage, sem comissão) | 0,3 bp a cada 8 h |
| Ação EUA | 5 bps (spread + slippage + comissão) | 0,5 bp a cada 8 h |

### Resultados

Capital inicial de US$ 10.000. Brier de 0,25 é o que se tira chutando 50% sempre;
acima disso, a confiança do modelo atrapalha.

| | EUR/USD | EUR/USD, custo 2x | Google | Google, custo 2x |
|---|---|---|---|---|
| Retorno do agente | **−1,0%** | −1,7% | **+3,5%** | +3,1% |
| Comprar e segurar | +14,6% | +14,6% | +703% | +703% |
| Ficar parado | 0% | 0% | 0% | 0% |
| Drawdown máx. do agente | 1,6% | 2,2% | 5,8% | 6,1% |
| Drawdown máx. comprar e segurar | 4,3% | 4,3% | 65,3% | 65,3% |
| Ordens de entrada | 557 | 544 | 15 | 15 |
| Custos pagos | US$ 80 | US$ 154 | US$ 38 | US$ 76 |
| Brier da direção | **0,394** | 0,424 | **0,338** | 0,343 |
| Kill switch disparou | não | não | não | não |

### Leitura

- **A heurística não tem edge.** O Brier ficou bem acima de 0,25 nos dois mercados:
  ela diz 80–90% de confiança e acerta bem menos que isso. No EUR/USD os custos
  (US$ 80) explicam quase toda a perda (US$ 100), sinal de giro sem vantagem.
- **No Google, o agente quase não operou** (15 entradas em 8,5 anos) e perdeu de
  muito para quem só comprou e segurou. Ficou de fora de quase toda a alta, mas
  também de quase toda a queda de 2008.
- **A camada de risco fez o que devia:** drawdown baixo, posição dentro do teto e
  nenhuma explosão. Isso vem dos limites, não de acerto do modelo.
- **A revisão noturna faria o que foi desenhada para fazer:** com Brier ≥ 0,25 e
  mais de 200 decisões, ela proporia um schema novo e o critério de desligar
  (SPEC §3, fase 6) seria atingido.

### Limites deste backtest

- Book sintético: spread e profundidade fixos, sem alargar em estresse.
- Ações: sem gap de abertura dentro do candle diário e sem custo de aluguel real
  para vender a descoberto.
- Forex: o swap é um custo fixo, não a taxa real de rolagem.
- Os períodos são antigos (até 2018) e curtos para o EUR/USD (10 meses).
- Nenhum parâmetro foi ajustado nesses dados, então não há overfitting de
  parâmetro. Mas também não há nada que mereça ser ajustado: falta o modelo de verdade.
