"""Executa o teste rápido ou as baterias das fases 2, 3 e 4."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from urllib.request import urlretrieve
from zipfile import BadZipFile, ZipFile

from executar_rede_completa import FONTE


RAIZ = Path(__file__).resolve().parent
REFERENCIA = "PM_Fase2_Reexecucao_2026-11-20"


def executar(descricao, programa, *argumentos, ambiente=None):
    """Usa o mesmo Python do script e interrompe a sequência se uma etapa falhar."""
    print(f"\n{descricao}", flush=True)
    subprocess.run(
        [sys.executable, str(RAIZ / programa), *map(str, argumentos)],
        cwd=RAIZ, env=ambiente, check=True,
    )


def teste(saida, ambiente):
    # O triângulo tem ótimo conhecido de três cores e exercita o solver instalado.
    executar("Fase 2 — PLI no triângulo", "coloracao.py",
             RAIZ / "instancias/triangulo.json", "--tempo", 10,
             "--saida", saida / "triangulo_pli", ambiente=ambiente)
    executar("Fase 3 — ILS no triângulo", "ils.py",
             RAIZ / "instancias/triangulo.json", "--iteracoes", 10,
             "--saida", saida / "triangulo_ils.json")


def completo(saida, base, ambiente):
    if base is None:
        base = saida / "git_web_ml.zip"
        print("Baixando a base da rede completa do SNAP.", flush=True)
        urlretrieve(FONTE, base)

    # As fases 3 e 4 usam a referência publicada, com os JSONs originais do ZIP.
    with ZipFile(RAIZ / "resultados/fase2" / f"{REFERENCIA}.zip") as arquivo:
        arquivo.extractall(saida / "referencia")
    referencia = saida / "referencia" / REFERENCIA
    instancias = referencia / "entrada/instancias"

    executar("Fase 2 — PLI nos subgrafos", "executar_lote.py",
             RAIZ / "instancias", "--tempo", 30, "--saida", saida / "fase2",
             ambiente=ambiente)

    fase3 = saida / "fase3"
    executar("Fase 3 — Heurísticas construtivas", "construtivas.py",
             referencia, "--saida", fase3)
    executar("Fase 3 — Busca local", "busca_local.py", referencia, "--saida", fase3)
    executar("Fase 3 — Experimentos da ILS", "executar_experimentos_ils.py",
             referencia, "--instancias", instancias, "--resultados-anteriores", fase3,
             "--saida", fase3 / "experimentos_ils")

    fase4 = saida / "fase4"
    calibracao = fase4 / "ils"
    incerteza = fase4 / "incerteza"
    # Encaminha a calibração e os cenários recém-gerados às etapas que os consomem.
    executar("Fase 4 — Calibração e avaliação da ILS", "executar_ils_fase4.py",
             referencia, "--saida", calibracao)
    executar("Fase 4 — Heurísticas na rede completa", "executar_rede_completa.py",
             base, "--calibracao", calibracao / "decisao.json",
             "--saida", fase4 / "rede_completa")
    executar("Fase 4 — Cenários de incerteza", "executar_incerteza.py",
             "--instancias", instancias, "--saida", incerteza)
    executar("Fase 4 — Validação exata dos cenários", "executar_pli_cenarios.py",
             "--instancias", instancias, "--cenarios", incerteza / "cenarios.jsonl",
             "--saida", fase4 / "validacao_exata", ambiente=ambiente)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", nargs="?", choices=("teste", "completo"), default="teste")
    parser.add_argument("--saida", type=Path, help="Pasta nova para guardar esta execução")
    parser.add_argument("--base", type=Path, help="ZIP local da rede SNAP para o modo completo")
    args = parser.parse_args()

    if args.base and (args.modo != "completo" or not args.base.is_file()):
        parser.error("--base exige o modo completo e um arquivo ZIP existente")
    base = args.base.resolve() if args.base else None

    # Cada execução tem uma pasta própria. Uma saída explícita precisa ser nova.
    try:
        if args.saida:
            saida = args.saida.resolve()
            saida.mkdir(parents=True)
        else:
            pasta_execucoes = RAIZ / "minhas_execucoes"
            pasta_execucoes.mkdir(exist_ok=True)
            saida = Path(mkdtemp(prefix=f"{args.modo}_", dir=pasta_execucoes))
    except OSError as erro:
        parser.error(str(erro))

    print(f"Resultados desta execução em {saida}", flush=True)
    # O CBC genérico é a variante usada na validação exata publicada da fase 4.
    ambiente = {**os.environ, "CBCBOX_BUILD": "generic"}
    try:
        if args.modo == "teste":
            teste(saida, ambiente)
        else:
            completo(saida, base, ambiente)
    except (subprocess.CalledProcessError, OSError, BadZipFile) as erro:
        parser.exit(1, f"Execução interrompida. Arquivos gerados em {saida}\n{erro}\n")
    print(f"\nExecução concluída. Resultados em {saida}")


if __name__ == "__main__":
    main()
