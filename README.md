# Projeto do Curso – COE241/COS868 – Probabilidade e Estatística (2026)

Análise do dataset M-Lab NDT (throughput, RTT e perda de pacotes de 13 clientes e 7 servidores):
estatísticas descritivas, ajuste de modelos por Máxima Verossimilhança, inferência Bayesiana com
priors conjugadas (Normal–Normal, Gamma–Gamma, Beta–Binomial) e testes de razão de verossimilhança.

## Como rodar

```
pip install -r requirements.txt
python analise.py ndt_tests_corrigido.csv saida      # estatísticas, MLE, Bayes, LRT, figuras e tabelas
python relatorio.py saida LeonardoDrummond.pdf       # gera o relatório em PDF a partir de saida/resultados.json
```

O arquivo de dados (`ndt_tests_corrigido.csv`) foi fornecido pela professora na Sala de Aula e não está neste repositório.

## Arquivos

- `analise.py`: todo o processamento. As escolhas do trabalho (clientes e servidores analisados,
  divisão treino/teste 70/30 cronológica, n_t = 1000 pacotes, α = 0,05) ficam no topo do arquivo.
- `relatorio.py`: monta o PDF; todos os números do texto são lidos de `saida/resultados.json`.
- Saídas: `saida/figuras/` (gráficos), `saida/tabelas/` (tabelas descritivas completas por cliente,
  por servidor e por par cliente–servidor) e `saida/resultados.json`.
