"""Executa o piloto da ILS e a bateria de cinco sementes da fase 3."""
import argparse
import csv
import hashlib
import json
import platform
import statistics
from pathlib import Path
from time import perf_counter

from coloracao import ler_instancia
from construtivas import validar
from ils import busca_local_iterada


FRACAO = 0.10
ORCAMENTOS = (100, 300, 500)
SEMENTES_PILOTO = (101, 102, 103)
SEMENTES_BATERIA = (1, 2, 3, 4, 5)
CASOS_PILOTO = (
    "FRONTEIRA_100_1", "BFS_050_3", "BFS_200_1",
    "FRONTEIRA_400_1", "BFS_800_1", "BFS_1600_1",
)


def gravar_csv(caminho, linhas):
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
        escritor.writeheader()
        escritor.writerows(linhas)


def carregar(reexecucao, pasta_instancias, pasta_resultados):
    with (pasta_resultados / "busca_local.csv").open(encoding="utf-8-sig") as arquivo:
        locais = {linha["instancia"]: linha for linha in csv.DictReader(arquivo)}
    dados = {}
    for nome, local in sorted(locais.items()):
        if local["didatica"] == "True":
            continue
        entrada = pasta_instancias / f"{nome}.json"
        ref = reexecucao / "resultados" / nome / "resultado.json"
        exato = json.loads(ref.read_text(encoding="utf-8"))
        sha256 = hashlib.sha256(entrada.read_bytes()).hexdigest()
        if sha256 != exato["sha256_instancia"] or sha256 != local["sha256_instancia"]:
            raise ValueError(f"Referências incompatíveis com a instância {nome}.")
        vertices, arestas = ler_instancia(entrada)
        dados[nome] = (vertices, arestas, sha256, exato, local)
    return dados


def executar(nome, dados, iteracoes, semente):
    vertices, arestas, sha256, exato, local = dados
    inicio = perf_counter()
    resultado = busca_local_iterada(vertices, arestas, iteracoes, FRACAO, semente)
    tempo = perf_counter() - inicio
    k = resultado["cores_ils"]
    validar(vertices, arestas, k, resultado["coloracao_final"])
    otimo = exato["objetivo_UB"] if exato["otimo_comprovado"] else None
    if (
        resultado["cores_dsatur"] != int(local["cores_dsatur"])
        or resultado["cores_busca_local"] != int(local["cores_busca_local"])
        or k > resultado["cores_busca_local"]
        or (otimo is not None and k < otimo)
    ):
        raise ValueError(f"Resultado inconsistente em {nome}, semente {semente}.")
    linha = {
        "instancia": nome, "vertices": len(vertices), "arestas": len(arestas),
        "sha256_instancia": sha256, "semente": semente, "iteracoes": iteracoes,
        "fracao_perturbacao": FRACAO,
        "cores_dsatur": resultado["cores_dsatur"],
        "cores_busca_local": resultado["cores_busca_local"], "cores_ils": k,
        "tempo_total_s": tempo, "otimo_reexecucao": otimo,
        "ub_solver_reexecucao": exato["objetivo_UB"],
        "lb_solver_reexecucao": exato["limite_inferior_LB"],
        "status_solver_reexecucao": exato["status"],
    }
    evidencia = {
        **linha, "melhorias": resultado["melhorias"],
        "coloracao_final": resultado["coloracao_final"],
    }
    return linha, evidencia


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reexecucao", type=Path)
    parser.add_argument("--instancias", type=Path, default=Path("instancias"))
    parser.add_argument("--resultados-anteriores", type=Path, default=Path("resultados/fase3"))
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    dados = carregar(args.reexecucao, args.instancias, args.resultados_anteriores)
    if len(dados) != 34 or not set(CASOS_PILOTO).issubset(dados):
        parser.error("Esperavam-se os 34 subgrafos da fase 2, com os seis casos do piloto.")
    args.saida.mkdir(parents=True, exist_ok=True)
    protocolo = {
        "python": platform.python_version(),
        "sistema": platform.platform(),
        "processador": platform.processor(),
        "instancias_reais": len(dados),
        "fracao_perturbacao": FRACAO,
        "casos_piloto": CASOS_PILOTO,
        "justificativa_amostra": (
            "Uma instância pequena já no ótimo, o caso de validação da ILS, "
            "dois casos principais interrompidos no solver e um caso de cada tamanho exploratório."
        ),
        "orcamentos_testados": ORCAMENTOS,
        "sementes_piloto": SEMENTES_PILOTO,
        "sementes_bateria": SEMENTES_BATERIA,
        "criterio": (
            "Escolher o orçamento com menor soma de cores nas 18 combinações de instância e semente. "
            "Em caso de empate, escolher o menor número de iterações."
        ),
        "tempo_total_s": "Inclui DSATUR, busca local inicial e ILS. Exclui leitura e validação.",
        "referencia_exata": "Ótimos certificados e limites da reexecução da fase 2.",
    }
    (args.saida / "protocolo_ils.json").write_text(
        json.dumps(protocolo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    piloto = []
    placar = []
    for orcamento in ORCAMENTOS:
        rodada = [
            executar(nome, dados[nome], orcamento, semente)[0]
            for nome in CASOS_PILOTO for semente in SEMENTES_PILOTO
        ]
        piloto.extend(rodada)
        placar.append({
            "iteracoes": orcamento,
            "soma_cores": sum(linha["cores_ils"] for linha in rodada),
            "mediana_tempo_s": statistics.median(linha["tempo_total_s"] for linha in rodada),
        })
        print(placar[-1], flush=True)

    # O piloto prioriza a qualidade. Em caso de empate, escolhe o menor orçamento.
    escolhido = min(placar, key=lambda linha: (linha["soma_cores"], linha["iteracoes"]))
    iteracoes = escolhido["iteracoes"]
    gravar_csv(args.saida / "ils_piloto.csv", piloto)
    (args.saida / "decisao_ils.json").write_text(
        json.dumps({"escolhido": escolhido, "placar": placar}, indent=2) + "\n", encoding="utf-8"
    )

    linhas = []
    resumo = []
    with (args.saida / "ils_coloracoes.jsonl").open("w", encoding="utf-8") as arquivo:
        for nome, entrada in dados.items():
            rodada = []
            for semente in SEMENTES_BATERIA:
                linha, evidencia = executar(nome, entrada, iteracoes, semente)
                rodada.append(linha)
                arquivo.write(json.dumps(evidencia, ensure_ascii=False, separators=(",", ":")) + "\n")
            linhas.extend(rodada)
            # Agregue as sementes sem descartar as execuções individuais gravadas no JSONL.
            cores = [linha["cores_ils"] for linha in rodada]
            base = rodada[0]
            resumo.append({
                "instancia": nome, "vertices": base["vertices"], "arestas": base["arestas"],
                "cores_dsatur": base["cores_dsatur"], "cores_busca_local": base["cores_busca_local"],
                "melhor_ils": min(cores), "mediana_ils": statistics.median(cores), "pior_ils": max(cores),
                "sementes_com_melhora": sum(k < base["cores_busca_local"] for k in cores),
                "mediana_tempo_s": statistics.median(linha["tempo_total_s"] for linha in rodada),
                "otimo_reexecucao": base["otimo_reexecucao"],
                "ub_solver_reexecucao": base["ub_solver_reexecucao"],
                "lb_solver_reexecucao": base["lb_solver_reexecucao"],
            })
            print(f"{nome}: {cores}", flush=True)

    gravar_csv(args.saida / "ils_execucoes.csv", linhas)
    gravar_csv(args.saida / "ils_resumo.csv", resumo)


if __name__ == "__main__":
    main()
