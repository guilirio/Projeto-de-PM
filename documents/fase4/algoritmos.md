# Pseudocódigos e análise da busca local

Uma coloração própria atribui uma cor a cada vértice e mantém cores diferentes nas extremidades de cada aresta. A paleta de uma coloração é o conjunto de cores que ela usa. A classe de uma cor é o conjunto de vértices que a recebem.

## Gulosa por grau

A ordem é fixada pelo grau no grafo de entrada. Em cada passo, as cores proibidas são as que aparecem nos vizinhos já coloridos.

```text
GULOSA_POR_GRAU(G)
    C ← coloração vazia
    ordenar os vértices por grau decrescente e, em empate, por ID crescente
    para cada vértice v nessa ordem
        F ← cores dos vizinhos já coloridos de v em C
        C[v] ← menor inteiro positivo fora de F
    devolver C e o número de cores usadas
```

As cores introduzidas são consecutivas a partir de 1. Por isso, a implementação usa o maior rótulo como contagem de cores e como cota superior para a PLI. [Código da gulosa por grau](../../coloracao.py)

## DSATUR

A saturação de um vértice é o número de cores distintas que já aparecem na sua vizinhança. O grau residual conta quantos vizinhos ainda estão sem cor. A implementação mantém esses valores em uma fila de prioridade e descarta registros desatualizados.

```text
DSATUR(G)
    C ← coloração vazia
    U ← conjunto de todos os vértices
    enquanto U contiver vértices
        v ← vértice de U com maior saturação
             em empate, escolher o de maior grau residual
             se o empate persistir, escolher o de menor ID
        F ← cores dos vizinhos já coloridos de v em C
        C[v] ← menor inteiro positivo fora de F
        retirar v de U
    devolver C e o número de cores usadas
```

[Código do DSATUR](../../construtivas.py)

## Busca local por eliminação de classes

O procedimento recebe uma coloração válida. Os membros de uma classe formam um conjunto independente, então a disponibilidade de uma cor para cada membro pode ser verificada antes de movimentar a classe inteira.

```text
BUSCA_LOCAL(G, C_inicial)
    C ← cópia de C_inicial
    eliminações ← lista vazia
    repetir
        P ← paleta de C
        ordenar as classes por tamanho crescente e, em empate, por cor crescente
        para cada classe de cor k nessa ordem
            para cada vértice v da classe, na ordem de entrada
                F ← cores dos vizinhos de v em C
                D[v] ← menor cor em P fora de F e distinta de k, se existir
            se todos os membros tiverem destino em D
                aplicar todos os destinos em C
                registrar k e o número de vértices realocados
                reiniciar o exame das classes
        se nenhuma classe tiver sido eliminada
            devolver C e eliminações
```

A implementação interrompe a tentativa de uma classe assim que encontra um membro sem destino. Cada movimento aceito retira uma cor da paleta. [Código da busca local](../../busca_local.py)

## Busca Local Iterada (ILS)

A ILS permite recolorações individuais que preservam a validade da solução e podem modificar a disponibilidade de cores nos vizinhos. O orçamento é dado em iterações, e a semente controla a amostragem e as escolhas de cor.

```text
ILS(G, iterações, fração, semente)
    inicializar o gerador aleatório com a semente
    C ← BUSCA_LOCAL(G, coloração obtida com DSATUR(G))
    q ← menor valor entre |V| e o arredondamento de fração × |V| para cima
    melhorias ← lista vazia
    para i de 1 até iterações
        C' ← cópia de C
        P ← paleta de C
        sortear q vértices sem reposição
        para cada vértice v, na ordem do sorteio
            F ← cores dos vizinhos de v na candidata C'
            opções ← cores de P fora de F e diferentes de C'[v], em ordem crescente
            se houver opções
                C'[v] ← cor sorteada uniformemente entre as opções
        se C' for diferente de C
            C' ← coloração devolvida por BUSCA_LOCAL(G, C')
            se C' usar menos cores que C
                registrar i e a nova contagem de cores
            C ← C'
    devolver C, o número de cores usadas e melhorias
```

O método aceita toda candidata que passou pela busca local, inclusive quando o número de cores empata. As recolorações usam a paleta da solução anterior, e a busca local pode reduzi-la. Por isso, a contagem de cores nunca cresce ao longo da trajetória. [Código da ILS](../../ils.py)

## Por que a busca local parou nos 34 subgrafos

Uma classe só pode ser eliminada quando **cada** membro tem pelo menos uma cor admissível na paleta restante. Se um único vértice tem vizinhos de todas as outras cores, a classe inteira fica bloqueada enquanto as demais se mantêm fixas. Como vértices da mesma classe são independentes, a existência de um destino para cada membro também é suficiente para realizar esse movimento.

O diagnóstico foi conferido nas 34 colorações iniciais do DSATUR, reexecutadas e comparadas com as colorações arquivadas. **As 192 classes examinadas tinham pelo menos um vértice bloqueador.** Assim, a busca local encerrou o exame das classes sem aceitar um movimento em cada caso. Esse resultado caracteriza a vizinhança específica de eliminação de classes. [Colorações arquivadas da busca local](../../resultados/fase3/busca_local_resultados.json)

### Exemplo de perturbação em BFS_050_3

A coloração inicial do DSATUR usava sete cores. Cada um dos vértices abaixo tinha vizinhos das outras seis cores e bloqueava a eliminação direta da sua classe.

| Cor no DSATUR | ID do vértice bloqueador |
| ---: | ---: |
| 1 | 14242 |
| 2 | 31890 |
| 3 | 17675 |
| 4 | 8613 |
| 5 | 29912 |
| 6 | 31917 |
| 7 | 32415 |

Com 500 iterações e 10% de perturbação, a ILS chegou a seis cores nas sementes 1 e 4 da Fase 3. Na semente 1, a candidata da iteração 41 ainda usava sete cores após a perturbação. A busca local conseguiu realocar os nove membros da classe 1 e eliminá-la. Na semente 4, a iteração 111 também chegou à busca local com sete cores, e o procedimento realocou os sete membros da classe 6. Nas sementes 2, 3 e 5, a ILS terminou com sete cores.

As trajetórias mostram como as perturbações abriram espaço para eliminar classes. Nesse subgrafo, a gulosa por grau também atingiu as seis cores certificadas pela PLI. Na avaliação do Bloco 2, a ILS empatou em qualidade com as referências mais simples nos 22 casos reservados. [Execuções da Fase 3](../../resultados/fase3/experimentos_ils/ils_coloracoes.jsonl) · [Avaliação do Bloco 2](calibracao_ils.md)
