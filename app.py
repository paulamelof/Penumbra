"""
Penumbra — interface em Streamlit (Pessoa 4)
Rodar a partir da raiz do projeto:  streamlit run app.py
"""
import pandas as pd
import streamlit as st

from componentes import NOME_TIPO, desenhar_tela, texto_fator
from src import partida as regras
from src.base_conhecimento import montar_base
from src.catalogo import CatalogoInvalido, carregar_catalogo

PASSOS_VISIVEIS = {1: 6, 2: 5, 3: 4, 4: 3}

st.set_page_config(page_title="Penumbra", page_icon="🌫️", layout="wide")
st.title("🌫️ Penumbra")


@st.cache_resource
def carregar():
    catalogo = carregar_catalogo()
    return catalogo, montar_base(catalogo)


# Passo 2: se o CSV estiver quebrado, mostra o erro em vez de travar
try:
    CATALOGO, BASE = carregar()
except CatalogoInvalido as erro:
    st.error(f"O arquivo data/caracteristicas.csv tem problemas:\n\n{erro}")
    st.stop()

POR_ID = {c.id: c for c in CATALOGO}

aba_jogo, aba_base, aba_exp = st.tabs(["Jogo", "Base de conhecimento", "Experimentos"])

# ----------------------------------------------------------------------
# Passo 1: aba Base de conhecimento (só usa o que já está pronto)
# ----------------------------------------------------------------------
with aba_base:
    st.subheader("Características")
    tabela = pd.DataFrame([{
        "id": c.id,
        "Descrição": c.descricao,
        "Tipo": NOME_TIPO[c.tipo],
        "Lado": c.lado,
        "% em humanos": c.p_humano,
        "% em monstros": c.p_monstro,
        "Fator": texto_fator(BASE.fator(c.id)),
        "Anula": c.anula or "",
    } for c in CATALOGO])
    st.dataframe(tabela, hide_index=True, width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Regras de certeza")
        for regra in BASE.regras_certeza:
            st.code(str(regra), language=None)
    with col2:
        st.subheader("Regras de anulação")
        for regra in BASE.regras_anulacao:
            st.code(str(regra), language=None)

# ----------------------------------------------------------------------
# Passos 3 e 4: tela do jogo em MODO TESTE
# Enquanto o agente não existe, você mesma escolhe as pistas e a decisão
# para ver a tela, as mensagens e as telas de fim funcionando.
# ----------------------------------------------------------------------
with aba_jogo:
    if "partida" not in st.session_state:
        st.session_state.partida = regras.nova_partida()
    partida = st.session_state.partida

    st.info("Modo teste da interface: você escolhe as pistas e o tipo real; o resto a tela calcula.")

    nevoa = 6 - PASSOS_VISIVEIS[partida["nivel"]]
    ids = st.multiselect("Pistas vistas (em ordem)", list(POR_ID), default=["olhos_vermelhos", "mochila"],
                         max_selections=6 - nevoa)
    pistas = [None] * nevoa + [POR_ID[i] for i in ids]
    mente = desenhar_tela(partida, pistas, nevoa, BASE, garantia_matar=0.80, garantia_entrar=0.95)

    em_encontro = partida["status"] == "encontro"
    c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
    real = c1.radio("Tipo real (fake)", ["monstro", "humano"], horizontal=True)
    passo = max(len(pistas), 1)
    if c2.button("Matar", disabled=not em_encontro, width="stretch"):
        st.session_state.partida = regras.registrar_decisao(partida, "matar", real, passo)
        st.rerun()
    if c3.button("Deixar entrar", disabled=not em_encontro, width="stretch"):
        st.session_state.partida = regras.registrar_decisao(partida, "permitir", real, passo)
        st.rerun()
    if c4.button("Próxima criatura", disabled=partida["status"] != "decidido", width="stretch"):
        st.session_state.partida = regras.proxima_criatura(partida)
        st.rerun()
    st.caption(f"A IA decidiria: {mente['decisao']} {('(' + mente['tipo'] + ')') if mente['tipo'] else ''}")

    if partida["mensagem"]:
        erro = partida["status"].startswith("derrota") or "humano" in partida["mensagem"]
        (st.error if erro else st.success)(partida["mensagem"])

    status = partida["status"]
    if status == "nivel_concluido":
        st.subheader(f"Nível {partida['nivel']} concluído")
        if st.button("Próximo nível", type="primary"):
            st.session_state.partida = regras.proximo_nivel(partida)
            st.rerun()
    elif status in ("derrota_invadido", "derrota_confianca", "vitoria"):
        titulos = {
            "derrota_invadido": "💀 O abrigo foi invadido",
            "derrota_confianca": "💀 O abrigo perdeu a confiança em você",
            "vitoria": "🏆 O abrigo sobreviveu",
        }
        st.subheader(titulos[status])
        st.write(f"Pontuação final: **{partida['pontos']}**")
        if st.button("Jogar de novo"):
            st.session_state.partida = regras.nova_partida()
            st.rerun()

    if partida["historico"]:
        st.subheader("Histórico")
        st.dataframe(pd.DataFrame(partida["historico"]), hide_index=True, width="stretch")

with aba_exp:
    st.info("Fica pronta quando o ambiente e o agente existirem (src/metricas.py já tem o resumir).")
