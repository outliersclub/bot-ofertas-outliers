# Pesquisa de mercado: regime e finalistas

Data da pesquisa: 28/11/2026. As fontes mais recentes que achei são de 19/11/2026.
Nada abaixo foi checado contra dados on-chain brutos; são números publicados por
terceiros. Onde digo "estimativa" ou "especulação", é isso mesmo.

## 1. Regime atual

| Indicador | Leitura | Fonte e data |
|---|---|---|
| Preço do BTC | cerca de US$ 64–65 mil | [FXNX, 19/11/2026](https://fxnx.com/en/analysis/btcusd): US$ 63.976; [Fortune, 17/11/2026](https://fortune.com/article/price-of-bitcoin-11-17-2026/): US$ 65.017 |
| Tendência do BTC | queda de ~20% no mês e ~30% no ano | [Fortune, 17/11/2026](https://fortune.com/article/price-of-bitcoin-11-17-2026/); [Fortune, 11/11/2026](https://fortune.com/article/price-of-bitcoin-11-11-2026/): US$ 73.938; [Trading Economics](https://tradingeconomics.com/btcusd:cur/news/499171): abaixo de US$ 100 mil no início de novembro |
| Macro | dólar mais forte e expectativa de alta de juros do Fed | [Motley Fool, 13/11/2026](https://www.fool.com/investing/2026/11/13/why-bitcoin-is-falling-today/) |
| Liquidez de stablecoins | US$ 286,9 bi (12/11) a US$ 288,9 bi (16/11), queda desde o pico de maio (US$ 309,7 bi ou US$ 315,5 bi, conforme a fonte) | [DefiLlama](https://defillama.com/stablecoins); [Stablecoin Insider, 16/11/2026](https://stablecoininsider.org/stablecoin-supply-snapshot-2026-11-16/); [Crypto Briefing](https://cryptobriefing.com/stablecoin-market-cap-drops-21b-since-may/) |
| Fluxo de stablecoins | −US$ 6,66 bi nos 7 dias até 7/11, a maior queda semanal de 2026 | [Crypto Briefing](https://cryptobriefing.com/stablecoin-market-cap-drops-21b-since-may/) |
| Funding e open interest | **não verificado para novembro.** O dado mais recente que achei é de 28/09/2026: shorts pagando funding, OI perto da mínima do ano | [FXStreet, 28/09/2026](https://www.fxstreet.com/cryptocurrencies/news/bitcoin-bears-pay-to-bet-on-further-declines-as-futures-positions-near-yearly-lows-202609281229) |
| Dominância do BTC | **não verificada.** Achei um texto citando queda de 60% para 57%, sem data | [Yahoo Finance](https://finance.yahoo.com/news/crypto-markets-today-bitcoin-dominance-113023890.html) |
| ETH | **não verificado** nesta rodada | |

**Leitura (estimativa minha):** regime de baixa com liquidez em contração. O preço
cai, a oferta de stablecoins (o "dinheiro na mesa" do mercado cripto) encolhe há
seis meses, e o macro pesa contra. No schema do Jev, a maior parte das horas
deve cair entre `trending` (para baixo) e `high_vol`, com risco real de `crisis`.

O que mudaria essa leitura: oferta de stablecoins voltando a crescer por várias
semanas seguidas, funding neutro com OI subindo junto com o preço, ou uma mudança
de expectativa do Fed.

## 2. Finalistas

### O que eu NÃO entrego, e por quê

A spec pede de 5 a 10 setups assimétricos em altcoins, com supply, unlocks,
receita, fees, TVL, usuários ativos e concentração de holders. **Não verifiquei
esses números para nenhum token nesta sessão**, e a regra é não inventar métrica.
Uma lista de nomes com teses bonitas e sem dados seria pior que nenhuma lista.

Também há um motivo de risco. Num regime de liquidez em contração, altcoins
costumam cair mais que o BTC e o spread delas abre exatamente quando é preciso
sair. A camada de risco recusa abrir com spread acima de 25 bps, então boa parte
das altcoins nem passaria pelo gate nas horas ruins.

### Universo de execução desta versão

| Símbolo | Por quê | Tese | Bear case | Invalida |
|---|---|---|---|---|
| BTCUSDT | o mais líquido; o spread cabe nos custos | nenhuma tese de valuation. O agente opera movimento de curto prazo, nos dois sentidos, só quando o Jev tem confiança > 0.80 | o sinal de curto prazo pode não cobrir taxa e slippage; o Brier vai dizer | Brier ≥ 0.25 depois de 200 decisões, ou pnl líquido negativo depois de custos em 30 dias de paper |
| ETHUSDT | segundo mais líquido | igual ao BTC | igual ao BTC, com beta maior em quedas | igual ao BTC |

Os dois usam o schema `v1`. A edge, se existir, é de microestrutura e momentum de
curto prazo, não de valuation. É a parte da spec que dá para testar com o loop.

### Como fazer a triagem de altcoins numa próxima rodada

Para cada candidato, preencher com fonte e data:

| Item | Fonte primária sugerida |
|---|---|
| Supply circulante, total e cronograma de unlocks | documentação do projeto, Token Unlocks, explorador on-chain |
| Receita, fees e quanto vai para o token (buyback, burn, staking) | Token Terminal, DefiLlama (fees e revenue) |
| TVL e tendência | DefiLlama |
| Usuários ativos | Artemis, Dune (painel com query pública) |
| Concentração de holders | explorador on-chain (top 10 / top 100, excluindo contratos e corretoras) |
| Catalisador | anúncio oficial com data. **Confirmado** só com data e fonte oficial; o resto é **especulação** |
| Liquidez | spread e profundidade a ±1% no book da exchange onde vai operar |

Corte duro: o token entra no universo de execução só se o spread médio couber no
limite de 25 bps e a profundidade a ±1% aguentar 10x o tamanho máximo de ordem.
