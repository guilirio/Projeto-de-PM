"""Compara o reparo e o DSATUR em cenários de incerteza da Fase 4."""
import argparse
import hashlib
import json
import platform
import random
from collections import Counter
from itertools import combinations
from math import inf
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from coloracao import ler_instancia
from construtivas import dsatur, validar
from executar_experimentos_ils import gravar_csv


def aplicar_alteracoes(arestas, operacao, alteracoes):
    """Aplica a diferença registrada e devolve a lista ordenada de arestas."""
    if operacao == "adicao":
        return sorted(arestas.union(alteracoes))
    if operacao == "remocao":
        return sorted(arestas.difference(alteracoes))
    raise ValueError(f"Operação desconhecida: {operacao}")


# As proporções menores usam prefixos da amostra maior para a mesma semente.
def gerar_cenarios(vertices, arestas, plano):
    base = set(arestas)
    niveis = sorted(plano["percentuais_do_total_de_arestas"])
    tamanhos = {p: (len(base) * p + 50) // 100 for p in niveis}
    for operacao in plano["operacoes"]:
        if operacao == "adicao":
            candidatos = [e for e in combinations(vertices, 2) if e not in base]
        elif operacao == "remocao":
            candidatos = arestas
        else:
            raise ValueError(f"Operação desconhecida: {operacao}")
        for semente in plano["sementes"]:
            amostra = random.Random(semente).sample(candidatos, tamanhos[niveis[-1]])
            for percentual in niveis:
                alteracoes = amostra[:tamanhos[percentual]]
                yield operacao, semente, percentual, alteracoes, aplicar_alteracoes(
                    base, operacao, alteracoes
                )


# Recolora os vértices selecionados nos conflitos e preserve as demais atribuições.
def reparar(vertices, arestas, original):
    bloqueados = [max(u, v) for u, v in arestas if original[u] == original[v]]
    if not bloqueados:
        return original, 0
    adj = {v: [] for v in vertices}
    for u, v in arestas:
        adj[u].append(v)
        adj[v].append(u)
    cores = original.copy()
    paleta_original = sorted(set(original.values()))
    cores_novas = []
    for v in set(bloqueados):
        del cores[v]
    for v in sorted(set(bloqueados)):
        proibidas = {cores[u] for u in adj[v] if u in cores}
        admissivel = next(
            (c for c in paleta_original + cores_novas if c not in proibidas), None
        )
        if admissivel is None:
            admissivel = paleta_original[-1] + len(cores_novas) + 1
            cores_novas.append(admissivel)
        cores[v] = admissivel
    return cores, len(bloqueados)


def custo_atribuicao(custos):
    """Atribuição quadrada de custo mínimo pelo algoritmo húngaro."""
    n = len(custos)
    potencial_linha = [0] * (n + 1)
    potencial_coluna = [0] * (n + 1)
    linha_da_coluna = [0] * (n + 1)
    for linha in range(1, n + 1):
        linha_da_coluna[0] = linha
        anterior = [0] * (n + 1)
        distancia = [inf] * (n + 1)
        visitada = [False] * (n + 1)
        coluna = 0
        while linha_da_coluna[coluna]:
            visitada[coluna] = True
            origem = linha_da_coluna[coluna]
            delta = inf
            proxima = 0
            for j in range(1, n + 1):
                if visitada[j]:
                    continue
                reduzido = custos[origem - 1][j - 1] - potencial_linha[origem] - potencial_coluna[j]
                if reduzido < distancia[j]:
                    distancia[j] = reduzido
                    anterior[j] = coluna
                if distancia[j] < delta:
                    delta = distancia[j]
                    proxima = j
            for j in range(n + 1):
                if visitada[j]:
                    potencial_linha[linha_da_coluna[j]] += delta
                    potencial_coluna[j] -= delta
                else:
                    distancia[j] -= delta
            coluna = proxima
        # A coluna livre fecha um caminho que amplia a atribuição em uma linha.
        while coluna:
            origem = anterior[coluna]
            linha_da_coluna[coluna] = linha_da_coluna[origem]
            coluna = origem
    return sum(custos[linha_da_coluna[j] - 1][j - 1] for j in range(1, n + 1))


# O alinhamento ótimo evita contar uma troca de nomes de cores como recoloração.
def recoloridos(original, nova):
    sobreposicao = Counter((original[v], nova[v]) for v in original)
    rotulos_a = sorted(set(original.values()))
    rotulos_b = sorted(set(nova.values()))
    n = max(len(rotulos_a), len(rotulos_b))
    # Rótulo None representa uma classe fictícia sem vértices.
    rotulos_a.extend([None] * (n - len(rotulos_a)))
    rotulos_b.extend([None] * (n - len(rotulos_b)))
    custos = [[-sobreposicao[a, b] for b in rotulos_b] for a in rotulos_a]
    return len(original) + custo_atribuicao(custos)


def avaliar_cenario(vertices, arestas, original):
    inicio = perf_counter()
    reparada, conflitos = reparar(vertices, arestas, original)
    tempo_reparo = perf_counter() - inicio
    inicio = perf_counter()
    k_zero, do_zero = dsatur(vertices, arestas)
    tempo_zero = perf_counter() - inicio
    k_reparo = len(set(reparada.values()))
    validar(vertices, arestas, k_reparo, reparada)
    validar(vertices, arestas, k_zero, do_zero)
    return {
        "conflitos_iniciais": conflitos,
        "cores_reparo": k_reparo,
        "cores_dsatur_do_zero": k_zero,
        "recoloridos_reparo": recoloridos(original, reparada),
        "recoloridos_dsatur_do_zero": recoloridos(original, do_zero),
        "tempo_reparo_s": tempo_reparo,
        "tempo_dsatur_do_zero_s": tempo_zero,
    }, reparada, do_zero


def executar(pasta, entradas, plano):
    linhas = []
    originais = {}
    with (pasta / "cenarios.jsonl").open("w", encoding="utf-8") as arquivo:
        for nome in plano["instancias"]:
            caminho = entradas / f"{nome}.json"
            vertices, arestas = ler_instancia(caminho)
            hash_entrada = hashlib.sha256(caminho.read_bytes()).hexdigest()
            k_original, original = dsatur(vertices, arestas)
            validar(vertices, arestas, k_original, original)
            originais[nome] = {"sha256_instancia": hash_entrada, "cores_por_id": original}
            for op, semente, p, delta, alteradas in gerar_cenarios(vertices, arestas, plano):
                medidas, reparada, do_zero = avaliar_cenario(vertices, alteradas, original)
                if op == "remocao" and medidas["conflitos_iniciais"]:
                    raise ValueError("A remoção de arestas criou conflitos.")
                linha = {
                    "cenario": f"{nome}_{op}_{p:02d}_{semente}",
                    "instancia": nome, "sha256_instancia": hash_entrada,
                    "operacao": op, "semente": semente, "percentual": p,
                    "vertices": len(vertices), "arestas_originais": len(arestas),
                    "arestas_alteradas": len(delta), "arestas_cenario": len(alteradas),
                    "referencia_pli_planejada": (
                        nome in plano["pli"]["instancias"] and semente in plano["pli"]["sementes"]
                    ),
                    "cores_original": k_original, **medidas,
                }
                linhas.append(linha)
                evidencia = {
                    **linha, "alteracoes": delta,
                    "cores_reparo_por_id": reparada, "cores_dsatur_do_zero_por_id": do_zero,
                }
                arquivo.write(json.dumps(evidencia, separators=(",", ":")) + "\n")
    gravar_csv(pasta / "comparacao.csv", linhas)
    (pasta / "originais.json").write_text(json.dumps(originais, separators=(",", ":")) + "\n", encoding="utf-8")


def main():
    raiz = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancias", type=Path, default=raiz / "instancias")
    parser.add_argument("--protocolo", type=Path, default=raiz / "documents/fase4/protocolo.json")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    if args.saida.exists():
        parser.error("A pasta de saída já existe. Escolha uma pasta nova.")
    bruto = args.protocolo.read_bytes()
    plano = json.loads(bruto)["incerteza"]
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="incerteza_", dir=args.saida.parent) as temporario:
        pasta = Path(temporario) / "resultados"
        pasta.mkdir()
        executar(pasta, args.instancias, plano)
        metadados = {
            "python": platform.python_version(), "sistema": platform.platform(),
            "processador": platform.processor(),
            "sha256_protocolo": hashlib.sha256(bruto.replace(b"\r\n", b"\n")).hexdigest(),
        }
        (pasta / "metadados.json").write_text(
            json.dumps(metadados, indent=2) + "\n", encoding="utf-8"
        )
        pasta.rename(args.saida.resolve())


if __name__ == "__main__":
    main()
