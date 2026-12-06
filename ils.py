"""Busca Local Iterada para coloração de vértices.

Exemplo: python ils.py instancias/BFS_050_3.json --semente 1 --iteracoes 500
"""
import argparse
import hashlib
import json
import math
import random
from pathlib import Path
from time import perf_counter

from busca_local import busca_local
from coloracao import ler_instancia
from construtivas import dsatur, validar


def perturbar(cores, vertices, vizinhos, quantidade, rng):
    """Recolore uma amostra de vértices com cores da paleta atual."""
    candidata = cores.copy()
    paleta = sorted(set(cores.values()))
    for vertice in rng.sample(vertices, quantidade):
        # Consulte o estado da candidata, que já inclui as recolorações feitas nesta rodada.
        proibidas = {candidata[vizinho] for vizinho in vizinhos[vertice]}
        opcoes = [
            cor for cor in paleta
            if cor != candidata[vertice] and cor not in proibidas
        ]
        if opcoes:
            candidata[vertice] = rng.choice(opcoes)
    return candidata


def busca_local_iterada(vertices, arestas, iteracoes, fracao, semente):
    """Combina DSATUR, eliminação de classes e recolorações aleatórias."""
    if iteracoes < 0 or not 0 < fracao <= 1:
        raise ValueError("Use iterações não negativas e fração em (0, 1].")

    rng = random.Random(semente)
    vizinhos = {vertice: [] for vertice in vertices}
    for u, v in arestas:
        vizinhos[u].append(v)
        vizinhos[v].append(u)
    quantidade = min(len(vertices), math.ceil(fracao * len(vertices)))

    k_dsatur, inicial = dsatur(vertices, arestas)
    atual, _ = busca_local(vertices, arestas, inicial)
    k_atual = len(set(atual.values()))
    k_busca_local = k_atual
    melhorias = []

    for passo in range(1, iteracoes + 1):
        candidata = perturbar(atual, vertices, vizinhos, quantidade, rng)
        # Sem perturbação efetiva, a busca local já esgotou os movimentos disponíveis.
        if candidata == atual:
            continue
        candidata, _ = busca_local(vertices, arestas, candidata)
        k_candidata = len(set(candidata.values()))
        if k_candidata < k_atual:
            melhorias.append({"iteracao": passo, "cores": k_candidata})
        # A perturbação usa apenas a paleta atual. A busca local só remove cores.
        # Assim, podemos aceitar a candidata, inclusive ao empatar em qualidade.
        atual, k_atual = candidata, k_candidata

    return {
        "cores_dsatur": k_dsatur,
        "cores_busca_local": k_busca_local,
        "cores_ils": k_atual,
        "vertices_por_perturbacao": quantidade,
        "melhorias": melhorias,
        "coloracao_final": atual,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instancia", type=Path)
    parser.add_argument("--semente", type=int, default=1)
    parser.add_argument("--iteracoes", type=int, default=100)
    parser.add_argument("--fracao", type=float, default=0.10, help="Fração de vértices sorteada em cada perturbação")
    parser.add_argument("--saida", type=Path, help="Arquivo JSON para o resultado")
    args = parser.parse_args()
    if args.iteracoes < 0 or not 0 < args.fracao <= 1:
        parser.error("Use iterações não negativas e fração em (0, 1].")

    vertices, arestas = ler_instancia(args.instancia)
    inicio = perf_counter()
    resultado = busca_local_iterada(vertices, arestas, args.iteracoes, args.fracao, args.semente)
    tempo = perf_counter() - inicio
    validar(vertices, arestas, resultado["cores_ils"], resultado["coloracao_final"])
    texto = json.dumps({
        "instancia": args.instancia.stem,
        "sha256_instancia": hashlib.sha256(args.instancia.read_bytes()).hexdigest(),
        "semente": args.semente,
        "iteracoes": args.iteracoes,
        "fracao_perturbacao": args.fracao,
        "tempo_total_s": tempo,
        **resultado,
    }, ensure_ascii=False, indent=2)
    if args.saida is None:
        print(texto)
    else:
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(texto + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
