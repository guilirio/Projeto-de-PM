# Validação exata e síntese experimental

## PLI nos grafos alterados

A mesma formulação da Fase 2 foi executada em 24 cenários de 25 ou 50 vértices. Cada grafo foi reconstruído a partir das alterações registradas no Bloco 5. Foram usados PuLP 4.2.0 e CBC da variante genérica de `cbcbox` 2.929. O log identifica o solver como *Devel (unstable)*, compilado em 23 de março de 2026. O limite foi de 30 segundos por cenário.

O CBC certificou o ótimo em todos os casos, com limite inferior e superior iguais. Os modelos, resultados e logs do CBC estão reunidos no [pacote de evidências](../../resultados/fase4/validacao_exata/evidencias.zip). As 24 colorações da PLI e as 48 soluções heurísticas correspondentes foram verificadas aresta por aresta.

| Operação | Cenários certificados | Ótimos do reparo | Ótimos do DSATUR do zero | Excesso médio do reparo (cores) |
| --- | ---: | ---: | ---: | ---: |
| Adição | 12 | 8 | 12 | 0,33 |
| Remoção | 12 | 8 | 12 | 0,33 |
| Total | 24 | 16 | 24 | 0,33 |

Nos oito casos em que o reparo ficou acima do ótimo, a diferença foi de uma cor. Em `BFS_025_2_remocao_20_301`, por exemplo, a PLI certificou cinco cores. O DSATUR do zero também obteve cinco, e o reparo preservou a coloração de seis cores. Nos 24 cenários, os tempos medianos foram 0,00545 ms para o reparo, 0,09735 ms para o DSATUR do zero e 113,169 ms para a PLI. Para a PLI, o tempo total soma a modelagem e a chamada ao solver.

[Comparação com os ótimos e os limites por cenário](../../resultados/fase4/validacao_exata/comparacao_exata.csv) · [Grafos, modelos, logs e soluções do CBC](../../resultados/fase4/validacao_exata/evidencias.zip)

## Tempos nas instâncias maiores

Os quatro subgrafos mantêm os resultados da Fase 3, com a ILS histórica de 500 iterações e 10% de perturbação. Na rede completa, a ILS usou 100 iterações e 20%. A coluna da ILS mostra a mediana de cinco sementes nos subgrafos e de três na rede completa. Os tempos da PLI dos subgrafos são da reexecução usada na Fase 3 e somam a modelagem e a chamada ao solver.

| Instância | Gulosa por grau (s) | DSATUR (s) | DSATUR + busca local (s) | ILS (s) | PLI (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| BFS_800_1 | 0,001767 | 0,005411 | 0,006765 | 0,524865 | 51,837 |
| BFS_800_2 | 0,001692 | 0,004971 | 0,005850 | 0,489336 | 44,345 |
| BFS_1600_1 | 0,004685 | 0,015873 | 0,020283 | 1,179018 | 140,108 |
| BFS_1600_2 | 0,003920 | 0,012586 | 0,015913 | 1,072804 | 50,879 |
| Rede completa | 0,260448 | 1,034801 | 1,239583 | 16,292328 | — |

Nos quatro subgrafos, a PLI encerrou por limite de tempo sem solução inteira. A rede completa recebeu apenas as heurísticas. Os 30 segundos são o limite pedido ao solver, e a tabela mostra a duração total medida.

[Tempos dos subgrafos](../../resultados/fase3/comparacao_metodos.csv) · [Tempos da rede completa](../../resultados/fase4/rede_completa/execucoes.csv)

## Gráfico de qualidade × tempo

A Figura 1, na página numerada 14 do [relatório](../Projeto-de-PM-Relat%C3%B3rio.pdf), foi conferida contra os resultados da Fase 3. Seu recorte são os 25 subgrafos originais com ótimo certificado. O eixo horizontal usa o tempo mediano em milissegundos, em escala logarítmica. O vertical mostra o excesso médio de cores em relação ao ótimo de cada subgrafo. A comparação usa a mediana das cinco sementes da ILS em cada caso. Esse gráfico documenta a comparação de heurística e exato nos grafos originais. A tabela desta validação quantifica a qualidade nos grafos alterados.

## Interpretação

O reparo foi mais rápido em todos os 144 cenários e preservou mais vértices em 55 das 72 adições após o alinhamento de rótulos. O DSATUR do zero usou menos cores em 37 adições. Entre os 24 cenários de adição de 20%, a nova construção usou menos cores em 18. Nas remoções, todas as colorações originais permaneceram válidas, e reconstruir a coloração economizou cores em 31 casos. Em um caso, o DSATUR do zero usou uma cor a mais, o que justifica guardar a coloração anterior quando ela ainda for válida.

Os resultados com PLI sustentam a comparação exata nos quatro subgrafos pequenos e na semente escolhida. Os demais cenários comparam soluções viáveis e tempos observados. A alteração aleatória de arestas modela perturbações controladas em subgrafos de uma única rede. A qualidade observada depende da estrutura desses grafos, do tipo de alteração e da coloração de partida.

## Reprodução

Na raiz do projeto, com as dependências instaladas, use os cenários arquivados e uma pasta de saída nova. A variante genérica reproduz a configuração do CBC usada nesta bateria.

```powershell
$env:CBCBOX_BUILD = 'generic'
python executar_pli_cenarios.py --saida minhas_execucoes/validacao_exata
```
