"""Simulações e resumo dos experimentos.

Contrato:
  simular(n, dificuldade, nivel, seed, garantias) -> DataFrame (um Resultado por linha)
      -> fica para quando ambiente.py e agente.py existirem.
  resumir(df) -> DataFrame com as métricas por nível e dificuldade.
"""

import pandas as pd

from src.modelos import Acao, Resultado


def resultados_para_df(resultados: list[Resultado], **extras) -> pd.DataFrame:
    """Transforma uma lista de Resultado em tabela. extras = colunas fixas (ex.: nivel=2)."""
    linhas = []
    for r in resultados:
        linhas.append({
            **extras,
            "acao": r.acao.value,
            "tipo_real": r.tipo_real,
            "correta": r.correta,
            "tipo_decisao": r.tipo_decisao,
            "chance_monstro": r.chance_monstro,
            "passos": r.passos,
            "monstro_admitido": r.acao == Acao.PERMITIR and r.tipo_real == "monstro",
            "humano_morto": r.acao == Acao.MATAR and r.tipo_real == "humano",
        })
    return pd.DataFrame(linhas)


def resumir(df: pd.DataFrame) -> pd.DataFrame:
    """Métricas por grupo (nivel e/ou dificuldade, se existirem as colunas)."""
    grupos = [c for c in ("nivel", "dificuldade") if c in df.columns]
    if not grupos:
        df = df.assign(geral="todos")
        grupos = ["geral"]

    def pct(serie, valor):
        return (serie == valor).mean()

    resumo = df.groupby(grupos).agg(
        criaturas=("correta", "size"),
        acuracia=("correta", "mean"),
        passos_medios=("passos", "mean"),
        provadas=("tipo_decisao", lambda s: pct(s, "provada")),
        por_garantia=("tipo_decisao", lambda s: pct(s, "garantia")),
        forcadas=("tipo_decisao", lambda s: pct(s, "forcada")),
        monstros_admitidos=("monstro_admitido", "sum"),
        humanos_mortos=("humano_morto", "sum"),
    )
    # acurácia só das decisões provadas: tem que ser 100% (se não for, é bug)
    provadas = df[df["tipo_decisao"] == "provada"]
    if len(provadas):
        resumo["acuracia_provadas"] = provadas.groupby(grupos)["correta"].mean()
    return resumo.reset_index()



def simular(n: int, dificuldade: str, nivel: int, seed: int = 0,
            garantia_matar: float = 0.80, garantia_entrar: float = 0.95,
            confianca: float = 1.0, custo_humano_morto: float = 5) -> pd.DataFrame:
    """Joga n criaturas independentes (sem fim de jogo) e devolve um Resultado por linha."""
    from src.agente import Agente, completar_resultado
    from src.ambiente import Ambiente
    from src.base_conhecimento import montar_base
    from src.catalogo import carregar_catalogo

    catalogo = carregar_catalogo()
    agente = Agente(montar_base(catalogo), garantia_matar, garantia_entrar, confianca, custo_humano_morto)
    ambiente = Ambiente(catalogo, dificuldade, seed=seed, nivel_inicial=nivel, campanha=False)


    resultados = []
    for _ in range(n):
        ambiente.novo_encontro()
        while True:
            acao = agente.perceber(ambiente.proximo_passo())
            if acao != Acao.ESPERAR:
                break
        resultados.append(completar_resultado(ambiente.aplicar(acao), agente))
    return resultados_para_df(resultados, nivel=nivel, dificuldade=dificuldade)