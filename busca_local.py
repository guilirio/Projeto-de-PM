"""Aplica busca local por eliminação de classes à coloração do DSATUR."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

from coloracao import ler_instancia
from construtivas import dsatur, validar


def eliminar_classe(cores, membros, paleta, vizinhos):
    """Encontra um destino para cada membro antes de alterar a coloração."""
    # Os membros da classe não são adjacentes entre si e podem receber destinos independentemente.
    destinos = {}
    for vertice in membros:
        proibidas = {cores[vizinho] for vizinho in vizinhos[vertice]}
        cor = next((c for c in paleta if c not in proibidas), None)
        if cor is None:
            return None
        destinos[vertice] = cor
    return destinos


def busca_local(vertices, arestas, coloracao_inicial):
    """Reduz classes até nenhuma eliminação direta ser possível."""
    cores = dict(coloracao_inicial)
    vizinhos = {v: [] for v in vertices}
    for u, v in arestas:
        vizinhos[u].append(v)
        vizinhos[v].append(u)

    eliminacoes = []
    while True:
        classes = {}
        for vertice in vertices:
            classes.setdefault(cores[vertice], []).append(vertice)

        ordem = sorted(classes, key=lambda cor: (len(classes[cor]), cor))
        for cor in ordem:
            paleta = [outra for outra in sorted(classes) if outra != cor]
            destinos = eliminar_classe(cores, classes[cor], paleta, vizinhos)
            if destinos is not None:
                # Aplique a mudança em bloco e recalcule as classes antes da próxima tentativa.
                cores.update(destinos)
                eliminacoes.append({"cor_eliminada": cor, "vertices_movidos": len(destinos)})
                break
        else:
            return cores, eliminacoes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bateria", type=Path, help="Pasta da reexecução da fase 2")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    instancias = sorted((args.bateria / "entrada" / "instancias").glob("*.json"))
    if not instancias:
        parser.error("Nenhuma instância encontrada na pasta da bateria.")

    linhas = []
    detalhes = {}
    for entrada in instancias:
        ref = args.bateria / "resultados" / entrada.stem / "resultado.json"
        exato = json.loads(ref.read_text(encoding="utf-8"))
        sha256 = hashlib.sha256(entrada.read_bytes()).hexdigest()
        if sha256 != exato["sha256_instancia"]:
            raise ValueError(f"A instância {entrada.stem} difere da usada pelo solver.")
        vertices, arestas = ler_instancia(entrada)

        inicio = perf_counter()
        k_inicial, inicial = dsatur(vertices, arestas)
        tempo_dsatur = perf_counter() - inicio
        validar(vertices, arestas, k_inicial, inicial)

        inicio = perf_counter()
        final, eliminacoes = busca_local(vertices, arestas, inicial)
        tempo_busca = perf_counter() - inicio
        k_final = len(set(final.values()))
        validar(vertices, arestas, k_final, final)
        otimo = exato["objetivo_UB"] if exato["otimo_comprovado"] else None
        if k_final != k_inicial - len(eliminacoes) or (otimo is not None and k_final < otimo):
            raise ValueError(f"Contagem de cores inconsistente em {entrada.stem}.")

        linha = {
            "instancia": entrada.stem, "didatica": entrada.stem == "triangulo",
            "sha256_instancia": sha256, "vertices": len(vertices), "arestas": len(arestas),
            "cores_dsatur": k_inicial, "cores_busca_local": k_final,
            "cores_eliminadas": len(eliminacoes), "otimo_reexecucao": otimo,
            "tempo_dsatur_s": tempo_dsatur, "tempo_busca_local_s": tempo_busca,
            "tempo_total_s": tempo_dsatur + tempo_busca,
        }
        linhas.append(linha)
        detalhes[entrada.stem] = {
            **linha, "eliminacoes": eliminacoes, "coloracao_final": final,
        }

    args.saida.mkdir(parents=True, exist_ok=True)
    with (args.saida / "busca_local.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(linhas[0]))
        writer.writeheader()
        writer.writerows(linhas)
    (args.saida / "busca_local_resultados.json").write_text(
        json.dumps(detalhes, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
