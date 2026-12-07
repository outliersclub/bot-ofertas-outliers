# trading_agent

Agente de trading cripto em **paper trading**. Fica numa pasta isolada; não toca no
bot de ofertas do resto do repositório.

- `docs/SPEC.md`: arquitetura, limites de risco e plano de build em seis fases
- `docs/BACKTEST.md`: backtest em EUR/USD e ações com dados históricos reais
- `docs/RESEARCH.md`: regime de mercado com fontes e datas; universo de execução
- `agent/`: motor de estado, schema do Jev, policy, risco, corretora simulada, loop, revisão
- `schemas/`: schema do Jev versionado; `active.json` aponta para o ativo
- `tests/`: 39 testes (`python3 -m pytest -q`)

Só usa a biblioteca padrão do Python, mais o pytest para os testes.

Nenhuma ordem real é enviada. Ligar dinheiro de verdade exige uma corretora real,
que não existe neste código, além de aprovação explícita do operador.
