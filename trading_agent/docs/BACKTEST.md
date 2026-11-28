# Backtest: resultados de 28/11/2026

## O que foi testado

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

## Resultados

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

## Leitura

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

## Limites deste backtest

- Book sintético: spread e profundidade fixos, sem alargar em estresse.
- Ações: sem gap de abertura dentro do candle diário e sem custo de aluguel real
  para vender a descoberto.
- Forex: o swap é um custo fixo, não a taxa real de rolagem.
- Os períodos são antigos (até 2018) e curtos para o EUR/USD (10 meses).
- Nenhum parâmetro foi ajustado nesses dados, então não há overfitting de
  parâmetro. Mas também não há nada que mereça ser ajustado: falta o modelo de verdade.
