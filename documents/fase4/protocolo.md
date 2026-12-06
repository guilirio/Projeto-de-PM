# Protocolo experimental da Fase 4

O arquivo [protocolo.json](protocolo.json) fixa os parâmetros, as sementes e as instâncias. O triângulo serve como controle didático. As comparações com a PLI nos grafos originais usam o pacote da reexecução de 20/11/2026. As verificações devem usar as entradas do pacote para conferir os hashes históricos.

## 1. Divisão das instâncias

A calibração usa 12 subgrafos. Foi escolhida uma instância por combinação de método de amostragem e tamanho disponível, tomando a primeira réplica de cada grupo. A exceção é o grupo BFS de 50 vértices, representado por BFS_050_3, o caso conhecido em que a ILS melhorou o DSATUR na Fase 3. Os 22 casos restantes ficam reservados para avaliar a escolha da configuração nesta fase. Todos os subgrafos vêm da mesma rede e já foram usados na fase anterior. A avaliação mede o efeito da calibração em outros casos da bateria histórica.

## 2. Grade da ILS

Cruzar 500, 1.000 e 2.000 iterações com frações de 5%, 10% e 20% dos vértices por perturbação. Usar as sementes 101, 102 e 103 em cada instância e configuração do piloto. Isso produz 324 execuções pareadas. Validar a cobertura dos vértices, o número de cores e a ausência de conflitos em cada solução.

## 3. Regra de escolha e avaliação

Escolher a configuração que minimizar, nesta ordem, a soma do número de cores nas 36 combinações de instância e semente, a mediana dos 36 tempos totais em segundos, o número de iterações e a fração. Usar os tempos registrados com sua precisão original. Medir o tempo com relógio monotônico, incluindo DSATUR, busca local inicial e ILS e excluindo leitura e validação. Aplicar a regra após obter todas as execuções válidas da grade.

Nos 22 casos de avaliação, usar as sementes 1 a 5 para a configuração escolhida e a histórica de 500 iterações e 10%. Se forem iguais, uma bateria representa ambas. Comparar também com DSATUR seguido de busca local e com a execução das duas construtivas seguida da escolha do menor número de cores. Informar a qualidade mediana e a melhor em cinco execuções da ILS, junto com o tempo mediano de uma execução e a soma dos tempos das cinco. Medir o tempo da escolha entre as duas construtivas incluindo ambas as execuções.

## 4. Cenários de incerteza

Usar os oito subgrafos indicados no JSON. Em cada grafo, testar adição e remoção separadamente com 5%, 10% e 20% da quantidade original de arestas e sementes 301 a 303. Isso gera 144 cenários. Para cada proporção, tomar o inteiro mais próximo, com empates arredondados para cima. Ao remover, usar a lista ordenada de arestas existentes. Ao adicionar, usar a lista ordenada de pares distintos de vértices que ainda não são adjacentes. Em ambos os casos, representar cada par com o menor identificador primeiro.

Para cada grafo, operação e semente, usar uma instância nova de `random.Random(semente)` para amostrar, sem reposição, o total do maior nível. Usar prefixos da amostra para os demais níveis. Assim as mesmas alterações de 5% também estarão no cenário de 10%. O grafo original é o ponto de partida de cada cenário. Registrar a versão do Python e as arestas alteradas para permitir a reprodução mesmo após mudanças no gerador.

Usar a coloração DSATUR do grafo original como ponto de partida. No reparo, retirar temporariamente a cor do vértice de maior ID de cada aresta inicialmente conflitante. Atribuir novamente cores a esses vértices em ordem crescente de ID, escolhendo a menor cor admissível da paleta original e abrindo uma nova quando necessário. Comparar com DSATUR executado do zero no mesmo grafo alterado. Registrar número de conflitos iniciais, cores finais, tempo e número de vértices com cor alterada após alinhamento ótimo dos rótulos com a coloração original. Na remoção, esperar zero conflitos e medir se a construção do zero reduz o número de cores.

Executar a PLI com limite de 30 segundos por cenário nas quatro instâncias de 25 e 50 vértices designadas no JSON, para as duas operações, as três proporções e a semente 301. São 24 execuções exatas planejadas. Registrar situação de término e limites. Usar o número cromático do grafo alterado como referência nos casos com ótimo certificado.
