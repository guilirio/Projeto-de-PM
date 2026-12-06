"""Calibra e avalia a ILS conforme o protocolo experimental da fase 4."""
import argparse
import hashlib
import json
import platform
from itertools import product
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from busca_local import busca_local
from coloracao import ler_instancia, limite_guloso
from construtivas import dsatur, validar
from executar_experimentos_ils import gravar_csv
from ils import busca_local_iterada


def ler_json(caminho):
    return json.loads(caminho.read_bytes())


# A referência exata só é comparável se a identidade da instância for preservada.
def carregar_instancia(reexecucao, ficha):
    nome = ficha["id"]
    caminho = reexecucao / "entrada" / "instancias" / f"{nome}.json"
    vertices, arestas = ler_instancia(caminho)
    hash_entrada = hashlib.sha256(caminho.read_bytes()).hexdigest()
    exato = ler_json(reexecucao / "resultados" / nome / "resultado.json")
    if (
        hash_entrada != exato["sha256_instancia"]
        or len(vertices) != ficha["vertices"]
        or len(arestas) != ficha["arestas"]
    ):
        raise ValueError(f"Entrada incompatível com o protocolo ou a PLI: {nome}.")
    otimo = exato["objetivo_UB"] if exato["otimo_comprovado"] else None
    return vertices, arestas, hash_entrada, otimo


def medir_referencias(dados):
    vertices, arestas, _, otimo = dados
    inicio = perf_counter()
    k_grau, grau = limite_guloso(vertices, arestas)
    k_dsatur, saturacao = dsatur(vertices, arestas)
    tempo_construtivas = perf_counter() - inicio
    inicio = perf_counter()
    _, inicial = dsatur(vertices, arestas)
    local, _ = busca_local(vertices, arestas, inicial)
    tempo_local = perf_counter() - inicio
    k_local = len(set(local.values()))
    for k, cores in [(k_grau, grau), (k_dsatur, saturacao), (k_local, local)]:
        validar(vertices, arestas, k, cores)
        if otimo is not None and k < otimo:
            raise ValueError("Referência heurística abaixo do ótimo certificado.")
    return {
        "cores_melhor_construtiva": min(k_grau, k_dsatur),
        "tempo_duas_construtivas_s": tempo_construtivas,
        "cores_dsatur": k_dsatur,
        "cores_busca_local": k_local,
        "tempo_dsatur_busca_local_s": tempo_local,
    }


def executar(nome, dados, configuracao, semente, grupo, coloracoes):
    vertices, arestas, hash_entrada, otimo = dados
    inicio = perf_counter()
    resultado = busca_local_iterada(
        vertices, arestas, configuracao["iteracoes"], configuracao["fracao"], semente
    )
    tempo = perf_counter() - inicio
    k = resultado["cores_ils"]
    validar(vertices, arestas, k, resultado["coloracao_final"])
    if k > resultado["cores_busca_local"] or (otimo is not None and k < otimo):
        raise ValueError(f"Resultado inconsistente em {nome}, semente {semente}.")
    linha = {
        "grupo": grupo, "instancia": nome, "vertices": len(vertices),
        "arestas": len(arestas), "sha256_instancia": hash_entrada,
        "semente": semente, **configuracao,
        "cores_dsatur": resultado["cores_dsatur"],
        "cores_busca_local": resultado["cores_busca_local"], "cores_ils": k,
        "tempo_total_s": tempo, "otimo_reexecucao": otimo,
    }
    evidencia = {
        **linha,
        "melhorias": resultado["melhorias"],
        "coloracao_final": resultado["coloracao_final"],
    }
    coloracoes.write(json.dumps(evidencia, ensure_ascii=False, separators=(",", ":")) + "\n")
    return linha


# As configurações usam as mesmas combinações de subgrafo e semente no piloto.
def calibrar(pasta, fichas, dados, grade, coloracoes):
    pares = list(product(fichas, grade["sementes_calibracao"]))
    piloto = []
    placar = []
    for cfg in grade["configuracoes"]:
        lote = [
            executar(f["id"], dados[f["id"]], cfg, s, "calibracao", coloracoes)
            for f, s in pares
        ]
        piloto.extend(lote)
        placar.append({
            **cfg,
            "execucoes": len(lote),
            "soma_cores": sum(r["cores_ils"] for r in lote),
            "mediana_tempo_total_s": median(r["tempo_total_s"] for r in lote),
        })
        print(f"Calibração {cfg}: {len(lote)} execuções válidas.", flush=True)
    criterios = grade["criterios_ordem_crescente"]
    placar.sort(key=lambda r: tuple(r[c] for c in criterios))
    gravar_csv(pasta / "calibracao.csv", piloto)
    gravar_csv(pasta / "ranking.csv", placar)
    return {c: placar[0][c] for c in grade["historica"]}


# Os subgrafos reservados medem a escolha feita pelo piloto sem voltar a calibrar.
def avaliar(pasta, fichas, dados, grade, escolhida, coloracoes):
    configuracoes = [("escolhida", escolhida), ("historica", grade["historica"])]
    if escolhida == grade["historica"]:
        configuracoes = [("escolhida_e_historica", escolhida)]
    avaliacao = []
    resumo = []
    for ficha in fichas:
        nome = ficha["id"]
        grafo = dados[nome]
        referencias = medir_referencias(grafo)
        for papel, cfg in configuracoes:
            lote = [
                executar(nome, grafo, cfg, s, papel, coloracoes)
                for s in grade["sementes_avaliacao"]
            ]
            for linha in lote:
                if any(linha[k] != referencias[k] for k in ("cores_dsatur", "cores_busca_local")):
                    raise ValueError(f"Referências determinísticas divergentes para {nome}.")
            avaliacao.extend(lote)
            cores = [r["cores_ils"] for r in lote]
            tempos = [r["tempo_total_s"] for r in lote]
            resumo.append({
                "instancia": nome, "vertices": ficha["vertices"], "arestas": ficha["arestas"],
                "configuracao": papel, **cfg, **referencias, "otimo_reexecucao": grafo[3],
                "melhor_ils": min(cores), "mediana_ils": median(cores), "pior_ils": max(cores),
                "mediana_tempo_ils_s": median(tempos), "soma_tempos_ils_s": sum(tempos),
            })
        print(f"Avaliação de {nome} concluída.", flush=True)
    gravar_csv(pasta / "avaliacao.csv", avaliacao)
    gravar_csv(pasta / "resumo_avaliacao.csv", resumo)


def main():
    raiz = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reexecucao", type=Path, help="Pacote de evidências da PLI extraído")
    parser.add_argument("--protocolo", type=Path, default=raiz / "documents/fase4/protocolo.json")
    parser.add_argument("--saida", required=True, type=Path)
    args = parser.parse_args()
    if args.saida.exists():
        parser.error("A pasta de saída já existe. Escolha uma pasta nova.")
    protocolo = ler_json(args.protocolo)
    fichas = protocolo["instancias"]
    grade = protocolo["ils"]
    dados = {f["id"]: carregar_instancia(args.reexecucao, f) for f in fichas}
    calibracao = [f for f in fichas if f["grupo"] == "calibracao"]
    avaliacao = [f for f in fichas if f["grupo"] == "avaliacao"]

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="ils_fase4_", dir=args.saida.parent) as temporario:
        pasta = Path(temporario) / "resultados"
        pasta.mkdir()
        with (pasta / "coloracoes.jsonl").open("w", encoding="utf-8") as arquivo:
            escolhida = calibrar(pasta, calibracao, dados, grade, arquivo)
            print(f"Configuração selecionada: {escolhida}", flush=True)
            avaliar(pasta, avaliacao, dados, grade, escolhida, arquivo)
        ambiente = {
            "python": platform.python_version(), "sistema": platform.platform(),
            "processador": platform.processor(),
            "sha256_protocolo": hashlib.sha256(args.protocolo.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
            "escolhida": escolhida, "historica": grade["historica"],
            "criterios": grade["criterios_ordem_crescente"],
        }
        (pasta / "decisao.json").write_text(
            json.dumps(ambiente, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        pasta.rename(args.saida.resolve())


if __name__ == "__main__":
    main()
