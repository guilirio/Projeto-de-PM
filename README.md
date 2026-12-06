# Otimização Combinatória em Redes Sociais: Aplicações do Problema de Coloração de Vértices

Trabalho Prático da disciplina **GCC118 – Programação Matemática**
Departamento de Ciência da Computação – Universidade Federal de Lavras (UFLA)
Semestre letivo 2026/2

- **Autor:** Guilherme Lirio Miranda
- **Docentes:** Mayron César O. Moreira (DCC) e Andreza C. Beezão Moreira (DMM)
- **Modalidade:** Opção A – problema real com dados públicos

---

## Sumário

1. [Sobre o projeto](#1-sobre-o-projeto)
2. [Status das fases](#2-status-das-fases)
3. [Base de dados](#3-base-de-dados)
4. [Formulação matemática (PLI)](#4-formulação-matemática-pli)
5. [Construção das instâncias](#5-construção-das-instâncias)
6. [Ambiente e dependências](#6-ambiente-e-dependências)
7. [Estrutura do repositório](#7-estrutura-do-repositório)
8. [Como reproduzir](#8-como-reproduzir)
9. [Resultados da Fase 2](#9-resultados-da-fase-2)
10. [Limitações](#10-limitações)
11. [Próximas etapas](#11-próximas-etapas)
12. [Referências](#12-referências)
13. [Resultados da Fase 3](#13-resultados-da-fase-3)
14. [Resultados e reprodução da Fase 4](#14-resultados-e-reprodução-da-fase-4)

---

## 1. Sobre o projeto

O projeto modela e resolve o **Problema de Coloração de Vértices** sobre uma rede social de desenvolvedores de software (GitHub). O objetivo é atribuir uma cor a cada vértice de modo que vértices adjacentes tenham cores distintas, minimizando o número de cores utilizadas (número cromático, χ(G)).

Cada classe de cor é um **conjunto independente**: um grupo de usuários sem conexão direta entre si. Minimizar o número de cores equivale a particionar a rede no menor número possível desses grupos.

> **Observação:** essa interpretação é estrutural. Ela não garante independência estatística entre usuários nem elimina influências indiretas, por exemplo em testes A/B.

O trabalho percorre o ciclo completo da Programação Matemática: coleta de dados, modelagem exata em PLI, métodos heurísticos, validação e análise de incertezas.

## 2. Status das fases

| Fase | Entregável | Prazo | Status |
|------|-----------|-------|--------|
| 0 | Proposta (problema e fonte de dados) | até 28/08 | Concluída |
| 1 | Análise exploratória dos dados | até 09/10 | Concluída |
| 2 | Modelagem matemática (PLI) e testes em solver | até 30/10 | Concluída |
| 3 | Métodos heurísticos e comparação com o exato | 22/11 às 23h55, por e-mail | Concluída |
| 4 | Validação exata e análise de incertezas (entrega final) | até 04/12 | Relatório consolidado |
| 5 | Apresentação oral | 10/12 e 11/12 | Pendente |

## 3. Base de dados

Os dados vêm da **Stanford Large Network Dataset Collection (SNAP)**, dataset **MUSAE GitHub Social Network**, gerado a partir da API pública do GitHub. Cada vértice é um desenvolvedor e cada aresta indica que dois desenvolvedores se seguem mutuamente.

| Característica | Valor |
|----------------|-------|
| Tipo de grafo | Não direcionado |
| Vértices (\|V\|) | 37.700 |
| Arestas (\|E\|) | 289.003 |
| Densidade | ≈ 0,000407 (rede esparsa) |
| Grau médio / mediano / máximo | ≈ 15,33 / 6 / 9.458 |
| Componentes conexas | 1 |

Arquivos utilizados:

- `musae_git_edges.csv`: lista de arestas do grafo.
- `musae_git_target.csv`: cadastro de vértices (apenas os IDs são usados na coloração).
- `musae_git_features.json`: usado somente para conferir a correspondência dos IDs; os atributos não entram no modelo.

**Verificações de qualidade:** não há arestas duplicadas, laços (self-loops) nem vértices isolados. Os IDs formam o intervalo contínuo de 0 a 37.699. Essas verificações confirmam a consistência estrutural dos arquivos, mas não demonstram ausência de ruído na rede observada.

## 4. Formulação matemática (PLI)

Seja G = (V, E) um grafo simples, não direcionado e não vazio, com n = |V| e m = |E|. Seja C = {1, …, K} o conjunto de cores disponíveis, onde K é obtido por uma **coloração gulosa válida** (vértices por grau decrescente, desempate pelo menor ID, menor cor livre). Assim, χ(G) ≤ K. A coloração gulosa só define a cota K e **não** é fornecida como solução inicial ao solver.

**Variáveis**

- `x[v,c]` ∈ {0,1}: vale 1 se o vértice v recebe a cor c.
- `y[c]` ∈ {0,1}: vale 1 se a cor c está ativada.

**Modelo**

```
min  z = Σ_{c ∈ C} y[c]                                   (1)

s.a. Σ_{c ∈ C} x[v,c] = 1             ∀ v ∈ V              (2)
     x[v,c] ≤ y[c]                    ∀ v ∈ V, c ∈ C      (3)
     x[u,c] + x[v,c] ≤ 1              ∀ {u,v} ∈ E, c ∈ C  (4)
     y[c] ≥ y[c+1]                    c = 1, …, K-1       (5)
     x[v,c], y[c] ∈ {0,1}                                  (6)
```

- (1) minimiza o número de cores ativadas.
- (2) atribui exatamente uma cor a cada vértice.
- (3) ativa qualquer cor que tenha sido atribuída.
- (4) impede conflitos entre vizinhos.
- (5) é a quebra de simetria: ordena as ativações sem excluir o ótimo.

**Tamanho do modelo (antes do presolve)**

```
N_variáveis = (n + 1) · K
N_restrições = n + n·K + m·K + (K - 1)
```

Para a rede completa com a cota ingênua K = n = 37.700, seriam 1.421.327.700 variáveis e 10.895.413.100 restrições apenas de incompatibilidade em arestas. Isso motiva a **restrição de escopo** adotada: o modelo exato é testado em subgrafos induzidos.

**Relaxação linear:** para K ≥ 2, x[v,c] = y[c] = 1/K é viável e dá objetivo 1, o que explica os limites inferiores fracos (LB = 1) observados em instâncias maiores. Isso não implica que exista coloração inteira com uma cor.

## 5. Construção das instâncias

Em vez de resolver a rede inteira, o modelo é avaliado em **subgrafos induzidos** G[S], mantendo todas as arestas originais com ambos os extremos em S.

| Conjunto | Vértices por instância | Seleção | Sementes | Total |
|----------|-----------------------|---------|----------|-------|
| Principal | 25, 50, 100, 200 e 400 | BFS e fronteira | 3 por combinação | 30 |
| Exploratório | 800 e 1.600 | BFS | 2 por tamanho | 4 |

- **BFS:** raiz sorteada uniformemente; a lista de vizinhos é embaralhada a cada expansão; a busca para ao atingir n vértices.
- **Fronteira:** raiz sorteada; a cada passo escolhe-se uniformemente um vértice entre os vizinhos ainda não incluídos.
- **Sementes (principal):** `10000(a+1) + 100(b+1) + r`, com a = 0 (BFS) ou 1 (fronteira), b = 0,…,4 (tamanhos) e r = 1,2,3.
- **Sementes (exploratório):** `30000 + n + r`.
- Cada JSON registra a raiz, a semente, os IDs originais e as arestas.

Um triângulo (n = 3, m = 3, K = 3; 12 variáveis e 23 restrições) é usado apenas como teste didático da tradução do modelo e não entra na contagem das instâncias.

## 6. Ambiente e dependências

| Item | Versão / detalhe |
|------|------------------|
| Python | 3.12.14 nas fases 2 e 3, 3.12.16 na fase 4 |
| PuLP | 4.2.0 |
| Solver | COIN_CMD / CBC (selecionado automaticamente pelo PuLP) |
| Pacote CBC | `cbcbox` 2.929 (executável CBC Devel, compilado em 23/03/2026) |
| Sistema | Windows 11 |
| Processador | AMD Ryzen 5 3600 |
| Memória física | 31,89 GiB reportados pelo Windows na fase 4 |

Instale as dependências do projeto com Python 3.12:

```bash
python -m pip install -r requirements.txt
```

## 7. Estrutura do repositório

- `instancias/` contém os 34 subgrafos em JSON, além do triângulo didático.
- `coloracao.py` resolve uma instância por PLI e `executar_lote.py` roda uma pasta sequencialmente.
- `construtivas.py`, `busca_local.py` e `ils.py` implementam os métodos da fase 3.
- `executar_experimentos_ils.py` repete o piloto e a bateria da ILS.
- `executar_trabalho.py` oferece um teste rápido e executa as baterias das fases 2 a 4.
- `resultados/fase3/` reúne as medições, o protocolo experimental e a comparação por instância.
- `documents/fase4/` reúne o protocolo e a análise da fase 4. Os dados e as evidências estão em `resultados/fase4/`.
- [Relatório consolidado](documents/Projeto-de-PM-Relat%C3%B3rio.pdf) contém as fases 0 a 4. A fase 4 começa na página numerada **17** e as Referências estão na **22**.

## 8. Como reproduzir

### Execução pelo script

No PowerShell, na raiz do projeto, crie um ambiente virtual com Python 3.12 e instale as dependências. Execute o teste rápido para confirmar que o solver e a ILS funcionam.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe executar_trabalho.py teste
```

O teste usa um triângulo e deve obter três cores tanto na PLI quanto na ILS. Para rodar as baterias das fases 2 a 4:

```powershell
.\.venv\Scripts\python.exe executar_trabalho.py completo
```

A execução completa pode levar vários minutos. Ela roda uma nova bateria da PLI na pasta `fase2/` e usa a referência exata publicada, extraída em `referencia/`, para as comparações das fases 3 e 4. A rede completa recebe a fração da calibração recém-gerada e estima seu próprio orçamento de iterações com um piloto.

O modo completo baixa a base SNAP. Se você já tiver o ZIP da base, passe o caminho com `--base` para executar com o arquivo local.

```powershell
.\.venv\Scripts\python.exe executar_trabalho.py completo --base "C:\dados\git_web_ml.zip"
```

Por padrão, o script cria uma pasta nova em `minhas_execucoes/` e mostra seu caminho no terminal. Use `--saida "caminho"` para informar uma pasta que ainda não existe. Se uma etapa falhar, a execução para e os arquivos já produzidos ficam nessa pasta.

| Resultado | Arquivo ou pasta dentro da execução |
| --- | --- |
| Teste do triângulo | `triangulo_pli/resultado.json` e `triangulo_ils.json` |
| PLI em lote | `fase2/resumo.csv` e os arquivos do solver por instância em `fase2/` |
| Construtivas, busca local e ILS | `fase3/`, incluindo `experimentos_ils/` |
| Calibração e rede completa | `fase4/ils/decisao.json` e `fase4/rede_completa/execucoes.csv` |
| Incerteza e validação exata | `fase4/incerteza/comparacao.csv` e `fase4/validacao_exata/comparacao_exata.csv` |

### Execução por etapa

Use os JSONs versionados em `instancias/`. Cada execução do solver gera `modelo.lp`, `solver.log` e `resultado.json`. O lote também gera `resumo.csv`.

```bash
python executar_lote.py instancias --tempo 30 --saida minhas_execucoes/fase2/resultados
```

A execução acima cria uma nova referência exata. Para conferir os resultados publicados, baixe o [pacote da reexecução de 20/11/2026](resultados/fase2/PM_Fase2_Reexecucao_2026-11-20.zip). Ele inclui as entradas usadas, os modelos LP, os logs do CBC e os resultados por instância. O [CSV de comparação](resultados/fase3/comparacao_metodos.csv) identifica a referência de cada linha.

Para repetir as heurísticas com essa referência, execute na raiz do projeto:

```bash
python -m zipfile -e resultados/fase2/PM_Fase2_Reexecucao_2026-11-20.zip minhas_execucoes
python construtivas.py minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20 --saida minhas_execucoes/historico
python busca_local.py minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20 --saida minhas_execucoes/historico
python executar_experimentos_ils.py minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20 --instancias minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20/entrada/instancias --resultados-anteriores minhas_execucoes/historico --saida minhas_execucoes/historico/experimentos_ils
```

Os hashes SHA-256 publicados identificam os bytes dos JSONs usados no Windows, com quebras de linha CRLF. O Git armazena esses JSONs com LF. As duas representações descrevem os mesmos grafos. Use as entradas extraídas do ZIP para conferir os hashes históricos.

Os scripts de avaliação das construtivas e da busca local esperam a pasta `entrada/instancias/` e os resultados em `resultados/` dentro da pasta passada como argumento. Para avaliar os métodos com uma nova referência, copie `instancias/` para `minhas_execucoes/fase2/entrada/instancias/` e rode:

```bash
python construtivas.py minhas_execucoes/fase2 --saida minhas_execucoes/fase3
python busca_local.py minhas_execucoes/fase2 --saida minhas_execucoes/fase3
python executar_experimentos_ils.py minhas_execucoes/fase2 --resultados-anteriores minhas_execucoes/fase3 --saida minhas_execucoes/fase3/experimentos_ils
```

Para executar somente a ILS em uma instância:

```bash
python ils.py instancias/BFS_050_3.json --iteracoes 500 --fracao 0.10 --semente 1
```

## 9. Resultados da Fase 2

### Escolha do orçamento de tempo

Um piloto com 6 casos testou 30, 60 e 120 s. Pela regra de decisão registrada (só aumentar o tempo se houvesse mais soluções inteiras ou ótimos), os três orçamentos resultaram em 3 soluções e 2 ótimos, e foi escolhido o limite de **30 s**. O piloto justifica uma escolha prática, mas não prova que o orçamento seja ideal.

### Visão geral (34 instâncias, limite de 30 s)

| Situação | Instâncias |
|----------|-----------|
| Ótimo comprovado | 27 |
| Solução inteira sem prova de ótimo | 1 (BFS_200_1: UB = 8, LB = 7, gap 12,5%) |
| Sem solução inteira retornada | 6 |

A ausência de solução devolvida **não** significa inviabilidade: toda instância possui a coloração gulosa válida com K cores.

### Comparação por tamanho e seleção (conjunto principal)

| n | BFS: ótimos | BFS: mediana t (s) | Fronteira: ótimos | Fronteira: mediana t (s) |
|---|-------------|--------------------|-------------------|--------------------------|
| 25 | 3/3 | 0,17 | 3/3 | 0,10 |
| 50 | 3/3 | 0,52 | 3/3 | 0,13 |
| 100 | 3/3 | 0,97 | 3/3 | 0,23 |
| 200 | 2/3 | 3,62 | 3/3 | 0,68 |
| 400 | 1/3 | 33,13 | 3/3 | 4,27 |

Principais observações:

- As instâncias de fronteira são esparsas e foram todas resolvidas ao ótimo.
- As amostras BFS são mais densas (para n = 400, entre 1.626 e 2.556 arestas, contra 518 a 593 na fronteira) e concentram as instâncias sem solução.
- Em 4 das 30 instâncias principais o solver encontrou menos cores que a cota gulosa K, mostrando que K não deve ser lido como ótimo.
- Nas instâncias resolvidas ao ótimo com UB = K, a PLI fornece a certificação que a gulosa sozinha não oferece.
- As 4 instâncias exploratórias (n = 800 e 1.600) terminaram por limite de tempo sem solução inteira.

As tabelas da fase 2 registram a bateria originalmente entregue. Para a fase 3 foi feita uma nova execução com o mesmo limite solicitado de 30 s, que certificou 25 ótimos, devolveu uma solução inteira sem prova de ótimo e encerrou oito casos sem solução inteira. O resumo da fase 3 identifica a execução usada na comparação.

## 10. Limitações

- A seleção de subgrafos é local, usa uma única rede e admite sobreposição de vértices: as 34 instâncias **não** são observações independentes nem amostras uniformes.
- Houve uma execução por instância e orçamento; não foram feitas repetições para estimar a variabilidade temporal.
- Os resultados **não** sustentam generalização para outras redes, comparação entre solvers ou afirmação de impossibilidade de resolver a rede completa.
- A formulação é exata para cada subgrafo. A certificação do ótimo depende do término da execução, e o número cromático da rede completa não foi determinado.
- Os tempos medidos (chamada Python, executável CBC) e o limite solicitado são grandezas diferentes. O backend pode ultrapassar o limite antes de verificar a parada.
- O tempo do piloto foi guiado por testes preliminares e reutiliza casos da bateria; não é validação independente.

## 11. Próximas etapas

- **Fase 5:** apresentação oral de 10 a 15 minutos da modelagem e dos resultados.

## 12. Referências

- Rozemberczki, B.; Allen, C.; Sarkar, R. *Multi-scale Attributed Node Embedding* (2019). [Artigo](https://arxiv.org/abs/1909.13021) · [Base GitHub Social Network no SNAP](https://snap.stanford.edu/data/github-social.html)
- Brélaz, D. *New methods to color the vertices of a graph* (1979). [Artigo sobre DSATUR](https://doi.org/10.1145/359094.359101)
- Lourenço, H. R.; Martin, O. C.; Stützle, T. *Iterated Local Search* (2001). [Artigo sobre ILS](https://arxiv.org/abs/math/0102188)
- Enunciado do Trabalho Prático, GCC118 – Programação Matemática, UFLA, 2026/2.

## 13. Resultados da Fase 3

A fase 3 compara gulosa por grau, DSATUR, DSATUR com busca local por eliminação de classes e Busca Local Iterada (ILS). O piloto selecionou **500 iterações**, com perturbação em **10% dos vértices**. A bateria final usou cinco sementes por subgrafo e validou as 170 colorações.

| Método | Ótimos atingidos entre os 25 certificados na reexecução |
|---|---:|
| Gulosa por grau | 21 |
| DSATUR | 24 |
| DSATUR com busca local | 24 |
| ILS, mediana das cinco sementes | 24 |
| ILS, melhor das cinco sementes | 25 |

Em `BFS_050_3`, a ILS reduziu de sete para seis cores em duas sementes e igualou o ótimo. A gulosa por grau já atingia seis cores nesse caso. Nos 34 subgrafos, a melhor das duas construtivas igualou em número de cores a melhor das cinco execuções da ILS. Toda a redução observada ao ampliar o orçamento do piloto também ocorreu em `BFS_050_3`. A fase 3 priorizou os subgrafos para comparar as heurísticas e a PLI nas mesmas entradas.

- [Comparação por instância, incluindo a PLI](resultados/fase3/comparacao_metodos.csv)
- [Protocolo e decisão do piloto](resultados/fase3/experimentos_ils/decisao_ils.json)
- [Resumo das cinco sementes](resultados/fase3/experimentos_ils/ils_resumo.csv)
- [Colorações validadas por execução](resultados/fase3/experimentos_ils/ils_coloracoes.jsonl)

## 14. Resultados e reprodução da Fase 4

- **Calibração da ILS.** O piloto escolheu 500 iterações e perturbação de 20%. Nos 22 subgrafos reservados, a ILS igualou o número de cores da melhor das construtivas e do DSATUR com busca local. [Protocolo](documents/fase4/protocolo.md) · [Calibração e avaliação](documents/fase4/calibracao_ils.md) · [Pseudocódigos](documents/fase4/algoritmos.md)
- **Rede completa.** Gulosa por grau, DSATUR, busca local e ILS obtiveram colorações próprias com 25 cores nos 37.700 vértices e 289.003 arestas. A gulosa por grau obteve essa cota no menor tempo da bateria. [Rede completa](documents/fase4/rede_completa.md)
- **Incerteza e validação exata.** Nos 144 cenários, o reparo foi mais rápido em todos os casos. Entre os 24 grafos com ótimo certificado pela PLI, o DSATUR do zero atingiu 24 ótimos e o reparo atingiu 16. [Cenários de incerteza](documents/fase4/incerteza.md) · [Validação exata e tempos por instância](documents/fase4/validacao_exata.md)

Na raiz do projeto, com as dependências da seção 6 instaladas, execute no PowerShell:

```powershell
python -m zipfile -e resultados/fase2/PM_Fase2_Reexecucao_2026-11-20.zip minhas_execucoes
python executar_ils_fase4.py minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20 --saida minhas_execucoes/ils_fase4

curl.exe -fL -o minhas_execucoes/git_web_ml.zip https://snap.stanford.edu/data/git_web_ml.zip
python executar_rede_completa.py minhas_execucoes/git_web_ml.zip --calibracao minhas_execucoes/ils_fase4/decisao.json --saida minhas_execucoes/rede_completa

python executar_incerteza.py --instancias minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20/entrada/instancias --saida minhas_execucoes/incerteza
$env:CBCBOX_BUILD = 'generic'
python executar_pli_cenarios.py --instancias minhas_execucoes/PM_Fase2_Reexecucao_2026-11-20/entrada/instancias --cenarios minhas_execucoes/incerteza/cenarios.jsonl --saida minhas_execucoes/validacao_exata
```

Use uma pasta de saída nova para reexecutar cada etapa. O comando da rede completa usa a calibração recém-gerada. Ao omitir `--calibracao`, o programa usa a decisão arquivada com os resultados publicados. A validação exata usa os mesmos cenários que a comparação heurística. Os tempos medidos em outra máquina podem alterar a decisão entre configurações empatadas em número de cores.
