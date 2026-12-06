# Heurísticas na rede GitHub completa

A entrada é a [rede GitHub do SNAP](https://snap.stanford.edu/data/github-social.html). O cadastro fornece os IDs de 0 a 37.699 e a lista de arestas contém 289.003 pares distintos. A leitura verifica os IDs repetidos, os laços e as extremidades sem cadastro. Uma conferência adicional reproduziu, a partir da rede completa, as arestas induzidas pelos conjuntos de vértices dos 34 subgrafos do projeto.

## Orçamento da ILS

Foi mantida a perturbação de 20% selecionada nos subgrafos. O piloto usou 20 iterações com a semente 101. Para cada orçamento candidato de 20, 50, 100, 200 ou 500 iterações, o tempo total do piloto foi extrapolado proporcionalmente e multiplicado por 1,25. A regra escolheu o maior orçamento cuja estimativa ficasse em até 30 segundos por semente, com 20 iterações como mínimo caso todas as estimativas superassem esse alvo. A avaliação usou as sementes 1, 2 e 3. Os 30 segundos foram uma meta de dimensionamento, com a execução encerrada pelo número de iterações.

## Reprodução

Na raiz do projeto, com as dependências de `requirements.txt` instaladas, baixe o arquivo original e indique uma pasta nova para os resultados.

```powershell
curl.exe -fL -o git_web_ml.zip https://snap.stanford.edu/data/git_web_ml.zip
python executar_rede_completa.py git_web_ml.zip --saida minhas_execucoes/rede_completa
```

- [Execuções e tempos](../../resultados/fase4/rede_completa/execucoes.csv)
- [Colorações por ID do vértice](../../resultados/fase4/rede_completa/coloracoes.jsonl)
- [Identificação da base, ambiente e decisão do piloto](../../resultados/fase4/rede_completa/metadados.json)

## Resultados

O piloto levou 4,40 s e atingiu uma coloração de 25 cores. Pela regra de orçamento, 100 iterações tiveram tempo projetado de 27,47 s, enquanto 200 tiveram projeção de 54,94 s. Foram escolhidas 100 iterações por semente.

| Método | Cores | Tempo total (s) |
| --- | ---: | ---: |
| Gulosa por grau | 25 | 0,260 |
| DSATUR | 25 | 1,035 |
| DSATUR com busca local | 25 | 1,240 |
| ILS, semente 1 | 25 | 16,292 |
| ILS, semente 2 | 25 | 16,294 |
| ILS, semente 3 | 25 | 16,198 |

Os tempos incluem a construção inicial de cada método e excluem leitura, gravação e validação. As sete colorações, incluindo a do piloto, foram conferidas em todas as arestas. O mesmo resultado de 25 cores foi obtido pelas duas construtivas e pelas três sementes da ILS. Assim, **25 é uma cota superior para o número cromático da rede completa**. Nas condições avaliadas, a gulosa por grau atingiu essa cota no menor tempo.
