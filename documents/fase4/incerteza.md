# Cenários de incerteza e reparo

Foram avaliados 144 cenários a partir dos oito subgrafos definidos no [protocolo](protocolo.md). Cada cenário altera somente as arestas e usa como ponto de partida a coloração do DSATUR no grafo original. As proporções de 5%, 10% e 20% usam prefixos do mesmo sorteio para cada instância, operação e semente.

## Métodos e métricas

O reparo identifica as arestas conflitantes e retira temporariamente a cor do extremo de maior ID de cada uma. Em seguida, recolore os vértices selecionados em ordem crescente de ID. Usa primeiro a menor cor admissível da paleta original, em seguida uma cor já aberta durante o reparo, se admissível, e abre uma cor quando essas opções se esgotam. O DSATUR do zero constrói uma coloração diretamente no grafo alterado.

O tempo do reparo inclui a detecção dos conflitos. Os tempos dos dois métodos excluem geração do cenário, leitura, validação e alinhamento de rótulos. Para contar vértices recoloridos, as classes original e final são pareadas um a um para maximizar o número de vértices que preservam sua cor após renomeação. Uma classe sem par contribui com zero vértices preservados.

## Resultados

Em cada linha há 24 cenários. Os tempos, os conflitos e as contagens de recoloração são medianas. A coluna de qualidade indica quantos casos terminaram com menos cores para o reparo, quantos empataram e quantos terminaram com menos cores para o DSATUR.

| Alteração | Conflitos iniciais | Menos cores: reparo / empate / DSATUR | Recoloridos: reparo / DSATUR | Tempo (ms): reparo / DSATUR |
| --- | ---: | ---: | ---: | ---: |
| Adição de 5% | 4,5 | 0 / 17 / 7 | 4,5 / 7,5 | 0,071 / 0,349 |
| Adição de 10% | 7,5 | 0 / 12 / 12 | 6,5 / 10,5 | 0,077 / 0,357 |
| Adição de 20% | 17 | 0 / 6 / 18 | 13,5 / 22 | 0,092 / 0,389 |
| Remoção de 5% | 0 | 1 / 18 / 5 | 0 / 8 | 0,015 / 0,319 |
| Remoção de 10% | 0 | 0 / 13 / 11 | 0 / 17 | 0,015 / 0,306 |
| Remoção de 20% | 0 | 0 / 9 / 15 | 0 / 22 | 0,013 / 0,294 |

- Nas adições, o reparo foi mais rápido nas 72 execuções e recoloriu menos vértices em 55. O DSATUR usou menos cores em 37 casos, incluindo 18 dos 24 casos de adição de 20%.
- Nas remoções, a coloração original continuou válida nos 72 cenários. O DSATUR do zero economizou uma cor em 26 casos e duas em cinco. Em um caso, usou uma cor a mais que a coloração original.
- As 288 soluções foram conferidas em todas as arestas alteradas ou mantidas. Os 24 cenários destinados à PLI estão marcados no CSV para a validação do Bloco 6. As referências de qualidade desta etapa são as duas soluções heurísticas.

## Reprodução

Na raiz do projeto e com as dependências instaladas, extraia o pacote da reexecução para usar os mesmos bytes das entradas históricas.

```powershell
python -m zipfile -e resultados/fase2/PM_Fase2_Reexecucao_2026-11-20.zip minhas_execucoes
python executar_incerteza.py --instancias minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20/entrada/instancias --saida minhas_execucoes/incerteza
```

- [Comparação por cenário](../../resultados/fase4/incerteza/comparacao.csv)
- [Arestas alteradas e colorações finais](../../resultados/fase4/incerteza/cenarios.jsonl)
- [Colorações iniciais](../../resultados/fase4/incerteza/originais.json)
- [Ambiente e identificação do protocolo](../../resultados/fase4/incerteza/metadados.json)
