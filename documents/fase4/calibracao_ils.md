# Calibração e avaliação da ILS na Fase 4

O [protocolo experimental](protocolo.md) define os 12 casos de calibração e os 22 casos de avaliação, a grade e a ordem dos critérios de seleção. Os tempos são os observados em execução sequencial, em uma máquina, e excluem a leitura das entradas e a validação das soluções.

## Reprodução

Na raiz do projeto, com as dependências de `requirements.txt` instaladas, extraia o pacote da PLI e execute a calibração com uma nova pasta de saída.

```powershell
python -m zipfile -e resultados/fase2/PM_Fase2_Reexecucao_2026-11-20.zip minhas_execucoes
python executar_ils_fase4.py minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20 --saida minhas_execucoes/ils_fase4
```

- [Calibração](../../resultados/fase4/ils/calibracao.csv) e [ranking](../../resultados/fase4/ils/ranking.csv) das nove configurações.
- [Avaliação por semente](../../resultados/fase4/ils/avaliacao.csv) e [resumo por instância](../../resultados/fase4/ils/resumo_avaliacao.csv).
- [Colorações e trajetórias de melhora](../../resultados/fase4/ils/coloracoes.jsonl) e [registro da decisão e do ambiente](../../resultados/fase4/ils/decisao.json).

## Resultado da calibração

A configuração selecionada foi **500 iterações e 20% de perturbação**. Ela somou 234 cores nas 36 execuções do piloto, contra 235 da configuração histórica de 500 iterações e 10%. Sete configurações somaram 234 cores. A escolhida teve o menor tempo mediano entre elas, 78,06 ms. A configuração histórica teve mediana de 68,13 ms.

A diferença de uma cor na soma veio de uma das três sementes de `BFS_050_3`, caso já conhecido da Fase 3. Todas as melhorias observadas sobre a busca local no piloto ocorreram nesse subgrafo. A comparação com 1.000 e 2.000 iterações terminou com a mesma pontuação de 234 cores, em tempos medianos maiores.

## Resultado nos 22 subgrafos reservados

Em todas as instâncias, a melhor e a mediana das cinco sementes da ILS usaram o mesmo número de cores que o DSATUR seguido de busca local e que a melhor das duas construtivas. Isso valeu para a configuração selecionada e para a histórica. Os quatro métodos igualaram o ótimo nos 18 casos com referência certificada.

| Método | Tempo mediano por instância (ms) | Mediana da soma de cinco execuções (ms) |
| --- | ---: | ---: |
| DSATUR + busca local | 0,452 | — |
| Duas construtivas e escolha da melhor | 0,571 | — |
| ILS histórica, 500 iterações e 10% | 46,787 | 233,475 |
| ILS selecionada, 500 iterações e 20% | 54,431 | 272,842 |

Na ILS, o tempo mediano por instância é a mediana, entre os 22 casos, dos tempos medianos das cinco sementes de cada caso. A última coluna usa a soma dos cinco tempos de cada caso. Nesta avaliação, o custo da ILS não se traduziu em economia de cores. O ganho do piloto caracteriza o caso conhecido, cuja solução de seis cores já era obtida pela gulosa por grau na Fase 3.