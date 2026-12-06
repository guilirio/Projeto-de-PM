"""Compara as construtivas nos subgrafos da bateria reexecutada da fase 2."""
import argparse
import csv
import hashlib
import heapq
import json
from pathlib import Path
from time import perf_counter

from coloracao import ler_instancia, limite_guloso


def dsatur(vertices, arestas):
    """Escolhe por saturação, grau no subgrafo ainda sem cor e menor ID."""
    adj = {v: [] for v in vertices}
    for u, v in arestas:
        adj[u].append(v)
        adj[v].append(u)
    proibidas = {v: set() for v in vertices}
    grau_restante = {v: len(adj[v]) for v in vertices}
    fila = [(0, -grau_restante[v], v) for v in vertices]
    heapq.heapify(fila)
    cores = {}
    while fila:
        saturacao, grau, v = heapq.heappop(fila)
        # A fila guarda prioridades antigas. Ignore registros que já ficaram desatualizados.
        if v in cores or (saturacao, grau) != (-len(proibidas[v]), -grau_restante[v]):
            continue
        cor = 1
        while cor in proibidas[v]:
            cor += 1
        cores[v] = cor
        for vizinho in adj[v]:
            if vizinho in cores:
                continue
            proibidas[vizinho].add(cor)
            grau_restante[vizinho] -= 1
            heapq.heappush(fila, (-len(proibidas[vizinho]), -grau_restante[vizinho], vizinho))
    return len(set(cores.values())), cores


def validar(vertices, arestas, k, cores):
    if set(cores) != set(vertices) or len(set(cores.values())) != k:
        raise ValueError("A atribuição ou a contagem de cores está incompleta.")
    if any(cores[u] == cores[v] for u, v in arestas):
        raise ValueError("A coloração contém conflito entre dois vizinhos.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bateria", type=Path, help="Pasta da reexecução da fase 2")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    instancias = sorted((args.bateria / "entrada" / "instancias").glob("*.json"))
    if not instancias:
        parser.error("Nenhuma instância encontrada na pasta da bateria.")
    args.saida.mkdir(parents=True, exist_ok=True)
    linhas = []
    for entrada in instancias:
        ref = args.bateria / "resultados" / entrada.stem / "resultado.json"
        exato = json.loads(ref.read_text(encoding="utf-8"))
        sha256 = hashlib.sha256(entrada.read_bytes()).hexdigest()
        # A comparação só vale se o método exato usou os mesmos bytes da instância.
        if sha256 != exato["sha256_instancia"]:
            raise ValueError(f"A entrada de {entrada.stem} difere da usada pelo solver.")
        vertices, arestas = ler_instancia(entrada)
        otimo = exato["objetivo_UB"] if exato["otimo_comprovado"] else None
        for nome, construir in [("gulosa_grau", limite_guloso), ("dsatur", dsatur)]:
            inicio = perf_counter()
            k, cores = construir(vertices, arestas)
            tempo = perf_counter() - inicio
            validar(vertices, arestas, k, cores)
            if otimo is not None and k < otimo:
                raise ValueError(f"Resultado inconsistente com ótimo certificado em {entrada.stem}.")
            linhas.append({
                "instancia": entrada.stem, "didatica": entrada.stem == "triangulo",
                "sha256_instancia": sha256, "vertices": len(vertices), "arestas": len(arestas),
                "metodo": nome, "cores": k, "tempo_construcao_s": tempo,
                "otimo_reexecucao": otimo,
                "excesso_sobre_otimo": None if otimo is None else k - otimo,
            })
    with (args.saida / "construtivas.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(linhas[0]))
        writer.writeheader()
        writer.writerows(linhas)
    print(f"{len(linhas)} colorações verificadas em {len(instancias)} instâncias.")


if __name__ == "__main__":
    main()
