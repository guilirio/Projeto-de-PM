"""Resolve pela PLI os cenários de incerteza marcados no protocolo da Fase 4."""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from coloracao import ler_instancia
from construtivas import validar
from executar_experimentos_ils import gravar_csv
from executar_incerteza import aplicar_alteracoes


def cenarios_planejados(caminho, plano):
    esperados = {
        f"{nome}_{op}_{p:02d}_{semente}"
        for nome, op, p, semente in product(
            plano["pli"]["instancias"], plano["operacoes"],
            plano["percentuais_do_total_de_arestas"], plano["pli"]["sementes"]
        )
    }
    with caminho.open(encoding="utf-8") as arquivo:
        selecionados = [r for r in map(json.loads, arquivo) if r["referencia_pli_planejada"]]
    if Counter(r["cenario"] for r in selecionados) != Counter(esperados):
        raise ValueError("Os cenários marcados divergem do protocolo.")
    return selecionados


# Recrie o grafo a partir da entrada e das arestas alteradas usadas pelas heurísticas.
def reconstruir(registro, entradas):
    nome = registro["instancia"]
    cenario = "{instancia}_{operacao}_{percentual:02d}_{semente}".format_map(registro)
    if cenario != registro["cenario"]:
        raise ValueError(f"Identificação inconsistente em {cenario}.")
    origem = entradas / f"{nome}.json"
    bruto = origem.read_bytes()
    normalizado = bruto.replace(b"\r\n", b"\n")
    hashes_compativeis = {
        hashlib.sha256(b).hexdigest()
        for b in (bruto, normalizado, normalizado.replace(b"\n", b"\r\n"))
    }
    if registro["sha256_instancia"] not in hashes_compativeis:
        raise ValueError(f"Entrada original divergente em {nome}.")
    vertices, arestas = ler_instancia(origem)
    base = set(arestas)
    delta = [tuple(e) for e in registro["alteracoes"]]
    if len(delta) != len(set(delta)) or len(delta) != (len(base) * registro["percentual"] + 50) // 100:
        raise ValueError(f"Quantidade de alterações incorreta em {cenario}.")
    ids = set(vertices)
    if any(u not in ids or v not in ids or u >= v for u, v in delta):
        raise ValueError(f"Aresta inválida em {cenario}.")
    alteradas = aplicar_alteracoes(base, registro["operacao"], delta)
    if (
        len(vertices) != registro["vertices"]
        or len(base) != registro["arestas_originais"]
        or len(alteradas) != registro["arestas_cenario"]
        or base.symmetric_difference(alteradas) != set(delta)
    ):
        raise ValueError(f"Grafo reconstruído incompatível em {cenario}.")
    for metodo in ("reparo", "dsatur_do_zero"):
        cores = {int(v): c for v, c in registro[f"cores_{metodo}_por_id"].items()}
        validar(vertices, alteradas, registro[f"cores_{metodo}"], cores)
    return vertices, alteradas


def executar(registro, entradas, evidencias, solver, limite):
    nome = registro["cenario"]
    vertices, arestas = reconstruir(registro, entradas)
    pasta = evidencias / nome
    pasta.mkdir()
    instancia = pasta / "grafo.json"
    instancia.write_text(
        json.dumps({"vertices": vertices, "arestas": arestas}, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    subprocess.run(
        [sys.executable, str(solver), "grafo.json", "--tempo", str(limite), "--saida", "."],
        cwd=pasta, check=True, stdout=subprocess.DEVNULL,
    )
    r = json.loads((pasta / "resultado.json").read_bytes())
    if (
        r["sha256_instancia"] != hashlib.sha256(instancia.read_bytes()).hexdigest()
        or r["vertices"] != len(vertices)
        or r["arestas"] != len(arestas)
    ):
        raise ValueError(f"Resultado da PLI não corresponde a {nome}.")
    ub, lb = r["objetivo_UB"], r["limite_inferior_LB"]
    if r["solucao_validada"]:
        cores = {int(v): c for v, c in r["coloracao"].items()}
        validar(vertices, arestas, r["cores_utilizadas"], cores)
    # O limite de uma execução interrompida pode ser útil sem certificar o ótimo.
    otimo = ub if r["otimo_comprovado"] else None
    if otimo is not None and (r["status"] != "Optimal" or r["cores_utilizadas"] != otimo or lb != otimo):
        raise ValueError(f"Certificação inconsistente em {nome}.")
    k_reparo, k_zero = registro["cores_reparo"], registro["cores_dsatur_do_zero"]
    if lb is not None and lb > min(k_reparo, k_zero) + 1e-6:
        raise ValueError(f"Limite inferior incompatível com coloração viável em {nome}.")
    print(f"{nome}: {r['status']}, UB={ub}, LB={lb}.", flush=True)
    return {
        **{k: registro[k] for k in (
            "cenario", "instancia", "operacao", "percentual", "semente", "vertices",
            "arestas_cenario", "conflitos_iniciais", "cores_reparo", "cores_dsatur_do_zero",
            "recoloridos_reparo", "recoloridos_dsatur_do_zero",
            "tempo_reparo_s", "tempo_dsatur_do_zero_s",
        )},
        "sha256_grafo": r["sha256_instancia"],
        "status_pli": r["status"], "solver": r["solver"], "solver_versao": r["solver_versao"],
        "ub_pli": ub, "lb_pli": lb, "cores_solucao_pli": r["cores_utilizadas"],
        "otimo_certificado": otimo,
        "excesso_reparo": None if otimo is None else k_reparo - otimo,
        "excesso_dsatur_do_zero": None if otimo is None else k_zero - otimo,
        "tempo_modelagem_pli_s": r["tempo_modelagem_s"],
        "tempo_chamada_pli_s": r["tempo_resolucao_s"],
        "tempo_total_pli_s": r["tempo_modelagem_s"] + r["tempo_resolucao_s"],
        "variaveis_pli": r["variaveis"], "restricoes_pli": r["restricoes"],
    }


def main():
    raiz = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancias", type=Path, default=raiz / "instancias")
    parser.add_argument("--protocolo", type=Path, default=raiz / "documents/fase4/protocolo.json")
    parser.add_argument("--cenarios", type=Path, default=raiz / "resultados/fase4/incerteza/cenarios.jsonl")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    if args.saida.exists():
        parser.error("A pasta de saída já existe. Escolha uma pasta nova.")
    bruto = args.protocolo.read_bytes()
    plano = json.loads(bruto)["incerteza"]
    limite = plano["pli"]["limite_s"]
    selecionados = cenarios_planejados(args.cenarios, plano)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with (
        TemporaryDirectory(prefix="pli_publicacao_", dir=args.saida.parent) as temporario,
        TemporaryDirectory(prefix="pli_cbc_") as temporario_cbc,
    ):
        pasta = Path(temporario) / "resultados"
        pasta.mkdir()
        # O COIN_CMD do PuLP 4.2.0 separa os argumentos do CBC por espaços.
        # Use o diretório temporário do sistema para os arquivos do solver.
        evidencias = Path(temporario_cbc)
        linhas = [
            executar(r, args.instancias, evidencias, raiz / "coloracao.py", limite)
            for r in selecionados
        ]
        gravar_csv(pasta / "comparacao_exata.csv", linhas)
        with ZipFile(pasta / "evidencias.zip", "w", compression=ZIP_DEFLATED) as zip_saida:
            for caminho in sorted(evidencias.glob("*/*")):
                zip_saida.write(caminho, caminho.relative_to(evidencias))
        metadados = {
            "python": platform.python_version(), "sistema": platform.platform(),
            "processador": platform.processor(), "limite_pli_s": limite,
            "sha256_protocolo_lf": hashlib.sha256(bruto.replace(b"\r\n", b"\n")).hexdigest(),
            "sha256_cenarios_lf": hashlib.sha256(args.cenarios.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        }
        (pasta / "metadados.json").write_text(
            json.dumps(metadados, indent=2) + "\n", encoding="utf-8"
        )
        pasta.rename(args.saida.resolve())


if __name__ == "__main__":
    main()
