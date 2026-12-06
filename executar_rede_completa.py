"""Valida a base SNAP e avalia as heurísticas na rede GitHub completa."""
import argparse
import csv
import hashlib
import json
import platform
from io import TextIOWrapper
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

from busca_local import busca_local
from coloracao import limite_guloso
from construtivas import dsatur, validar
from executar_experimentos_ils import gravar_csv
from ils import busca_local_iterada

FONTE = "https://snap.stanford.edu/data/git_web_ml.zip"
PILOTO_ITERACOES = 20
PILOTO_SEMENTE = 101
ORCAMENTOS = (20, 50, 100, 200, 500)
TEMPO_ALVO_S = 30
MARGEM = 1.25
SEMENTES = (1, 2, 3)


# O arquivo de alvos define o conjunto de vértices, inclusive os isolados.
def ler_rede(caminho):
    with ZipFile(caminho) as arquivo:
        with TextIOWrapper(arquivo.open("git_web_ml/musae_git_target.csv"), encoding="utf-8-sig", newline="") as origem:
            vertices = sorted(int(r["id"]) for r in csv.DictReader(origem))
        with TextIOWrapper(arquivo.open("git_web_ml/musae_git_edges.csv"), encoding="utf-8-sig", newline="") as origem:
            arestas = sorted(
                (min(u, v), max(u, v))
                for u, v in ((int(r["id_1"]), int(r["id_2"])) for r in csv.DictReader(origem))
            )
    if vertices != list(range(37700)):
        raise ValueError("Os IDs da base SNAP devem ser 0 a 37699, uma vez cada.")
    if len(arestas) != 289003 or len(set(arestas)) != len(arestas):
        raise ValueError("A base SNAP deve ter 289003 arestas distintas.")
    if any(not 0 <= u < v < len(vertices) for u, v in arestas):
        raise ValueError("Há laços ou extremidades sem cadastro.")
    return vertices, arestas


def dsatur_com_busca_local(vertices, arestas):
    _, inicial = dsatur(vertices, arestas)
    final, _ = busca_local(vertices, arestas, inicial)
    return len(set(final.values())), final


def medir_construtiva(nome, heuristica, vertices, arestas):
    inicio = perf_counter()
    k, cores = heuristica(vertices, arestas)
    tempo = perf_counter() - inicio
    validar(vertices, arestas, k, cores)
    return {
        "metodo": nome, "etapa": "avaliacao", "semente": None,
        "iteracoes": None, "fracao": None, "cores": k, "tempo_s": tempo,
    }, cores


def medir_ils(vertices, arestas, iteracoes, fracao, semente, etapa, k_local):
    inicio = perf_counter()
    resultado = busca_local_iterada(vertices, arestas, iteracoes, fracao, semente)
    tempo = perf_counter() - inicio
    cores = resultado["coloracao_final"]
    k = resultado["cores_ils"]
    validar(vertices, arestas, k, cores)
    if resultado["cores_busca_local"] != k_local or k > k_local:
        raise ValueError("A ILS divergiu da referência da busca local.")
    return {
        "metodo": "ILS", "etapa": etapa, "semente": semente, "iteracoes": iteracoes,
        "fracao": fracao, "cores": k, "tempo_s": tempo,
    }, cores, resultado["melhorias"]


# Extrapole o tempo do piloto com margem antes de escolher o orçamento da ILS.
def escolher_orcamento(tempo_piloto):
    estimativas = {
        n: MARGEM * tempo_piloto * n / PILOTO_ITERACOES for n in ORCAMENTOS
    }
    adequados = [n for n, estimativa in estimativas.items() if estimativa <= TEMPO_ALVO_S]
    return max(adequados, default=PILOTO_ITERACOES), estimativas


def executar(vertices, arestas, fracao, pasta):
    linhas = []
    with (pasta / "coloracoes.jsonl").open("w", encoding="utf-8") as evidencia:
        def salvar(linha, cores, melhorias=None):
            linhas.append(linha)
            registro = {**linha, "cores_por_id": [cores[v] for v in vertices]}
            if melhorias is not None:
                registro["melhorias"] = melhorias
            evidencia.write(json.dumps(registro, separators=(",", ":")) + "\n")
            print(linha, flush=True)

        for nome, heuristica in [
            ("gulosa_por_grau", limite_guloso),
            ("DSATUR", dsatur),
            ("DSATUR_busca_local", dsatur_com_busca_local),
        ]:
            salvar(*medir_construtiva(nome, heuristica, vertices, arestas))
        k_local = linhas[-1]["cores"]
        piloto = medir_ils(vertices, arestas, PILOTO_ITERACOES, fracao, PILOTO_SEMENTE, "piloto", k_local)
        salvar(*piloto)
        orcamento, estimativas = escolher_orcamento(piloto[0]["tempo_s"])
        print(f"Orçamento da ILS: {orcamento} iterações por semente.", flush=True)
        for semente in SEMENTES:
            salvar(*medir_ils(vertices, arestas, orcamento, fracao, semente, "avaliacao", k_local))
    gravar_csv(pasta / "execucoes.csv", linhas)
    return {
        "iteracoes_piloto": PILOTO_ITERACOES, "semente_piloto": PILOTO_SEMENTE,
        "alvo_s_por_semente": TEMPO_ALVO_S, "margem_da_estimativa": MARGEM,
        "estimativas_s": estimativas, "iteracoes_escolhidas": orcamento,
        "sementes_avaliacao": SEMENTES, "fracao": fracao,
        "avaliacoes_ils_acima_do_alvo": sum(
            r["tempo_s"] > TEMPO_ALVO_S for r in linhas if r["metodo"] == "ILS" and r["etapa"] == "avaliacao"
        ),
    }


def main():
    raiz = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="Arquivo git_web_ml.zip do SNAP")
    parser.add_argument("--calibracao", type=Path, default=raiz / "resultados/fase4/ils/decisao.json")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    if args.saida.exists():
        parser.error("A pasta de saída já existe. Escolha uma pasta nova.")
    calibracao = json.loads(args.calibracao.read_bytes())
    fracao = calibracao["escolhida"]["fracao"]
    if not 0 < fracao <= 1:
        parser.error("A calibracao deve indicar uma fração de perturbação em (0, 1].")
    vertices, arestas = ler_rede(args.base)
    print(f"Base validada: {len(vertices)} vértices e {len(arestas)} arestas.", flush=True)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="rede_completa_", dir=args.saida.parent) as temporario:
        pasta = Path(temporario) / "resultados"
        pasta.mkdir()
        decisao = executar(vertices, arestas, fracao, pasta)
        metadados = {
            "fonte": FONTE, "sha256_base_zip": hashlib.sha256(args.base.read_bytes()).hexdigest(),
            "vertices": len(vertices), "arestas": len(arestas),
            "python": platform.python_version(), "sistema": platform.platform(),
            "processador": platform.processor(), "calibracao_subgrafos": calibracao["escolhida"],
            "orcamento_ils": decisao,
        }
        (pasta / "metadados.json").write_text(
            json.dumps(metadados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        pasta.rename(args.saida.resolve())


if __name__ == "__main__":
    main()
