"""
Penumbra — interface em Streamlit 
Rodar a partir da raiz do projeto:  streamlit run app.py
"""
import random
import time

import pandas as pd
import streamlit as st

from componentes import NOME_TIPO, desenhar_tela, texto_fator
from sons import carregar_sons
from src import partida as regras
from src.agente import Agente, completar_resultado
from src.ambiente import Ambiente
from src.base_conhecimento import montar_base
from src.catalogo import CatalogoInvalido, carregar_catalogo
from src.metricas import resumir, simular
from src.modelos import Acao

DIFICULDADES = {"Fácil": "facil", "Médio": "medio", "Difícil": "dificil"}
VIDAS = 3
# Personalidades do guarda: combinam os dois botões do agente (confiança e custo de matar humano).
PRESETS = {
    "Equilibrado": dict(confianca=0.7, custo_humano_morto=10),
    "Padrão": dict(confianca=1.0, custo_humano_morto=5),
    "Paranoico": dict(confianca=1.0, custo_humano_morto=1.5),
    "Ingênuo": dict(confianca=1.0, custo_humano_morto=15),
    "Personalizado": None,
}
NOME_TIPO_DECISAO = {"provada": "provada", "garantia": "por garantia", "forcada": "forçada"}

st.set_page_config(page_title="Penumbra", page_icon="🌫️", layout="wide")
st.title("🌫️ Penumbra")

@st.cache_data
def tocar(evento: str) -> list[bytes]:
    return carregar_sons(evento)

@st.cache_resource
def carregar():
    catalogo = carregar_catalogo()
    return catalogo, montar_base(catalogo)


# Se o CSV estiver quebrado, mostra o erro em vez de travar
try:
    CATALOGO, BASE = carregar()
except CatalogoInvalido as erro:
    st.error(f"O arquivo data/caracteristicas.csv tem problemas:\n\n{erro}")
    st.stop()


# ----------------------------------------------------------------------
# Jogo: o Ambiente (Pessoa 2) controla níveis, névoa e fim de jogo;
# o Agente (Pessoa 3) decide; partida.py guarda pontos e histórico.
# ----------------------------------------------------------------------
def iniciar_jogo(cfg: dict) -> None:
    amb = Ambiente(CATALOGO, cfg["dificuldade"], seed=cfg["seed"], nivel_inicial=cfg["nivel_inicial"], campanha=True)
    amb.novo_encontro()
    st.session_state.jogo = dict(
        cfg=cfg, amb=amb, ag=Agente(BASE, cfg["garantia_matar"], cfg["garantia_entrar"], **cfg["guarda"]),
        placar=regras.nova_partida(cfg["nivel_inicial"]), pistas=[], fase="encontro",
        nivel_encontro=amb.nivel, nevoa=amb.nevoa_passos, resultado=None,
    )


def dar_passo() -> None:
    j = st.session_state.jogo
    amb, ag = j["amb"], j["ag"]
    percepcao = amb.proximo_passo()
    j["pistas"].append(percepcao.caracteristica)
    acao = ag.perceber(percepcao)
    if acao == Acao.ESPERAR:
        return
    resultado = completar_resultado(amb.aplicar(acao), ag)
    j["resultado"] = resultado
    j["placar"] = regras.registrar_decisao(
        j["placar"], "matar" if acao == Acao.MATAR else "permitir", resultado.tipo_real, resultado.passos)
    # som da decisão (toca uma vez, no próximo desenho da tela)
    if amb.fim_de_jogo and amb.motivo_fim == "vitoria":
        j["som"] = "vitoria"
    elif resultado.correta:
        j["som"] = "monstro_abatido" if acao == Acao.MATAR else "humano_entrou"
    else:
        j["som"] = "humano_morto" if acao == Acao.MATAR else "monstro_entrou"

    # fase seguinte
    if amb.fim_de_jogo:
        j["fase"] = "fim"
    elif amb.nivel > j["nivel_encontro"]:
        j["fase"] = "nivel_concluido"
    else:
        j["fase"] = "decidido"


def proxima_criatura() -> None:
    j = st.session_state.jogo
    j["amb"].novo_encontro()
    j["placar"] = regras.proxima_criatura(j["placar"])
    j.update(pistas=[], fase="encontro", resultado=None, nevoa=j["amb"].nevoa_passos)


def proximo_nivel() -> None:
    j = st.session_state.jogo
    j["amb"].novo_encontro()
    j["placar"] = regras.proximo_nivel(j["placar"])
    j.update(pistas=[], fase="encontro", resultado=None, nivel_encontro=j["amb"].nivel, nevoa=j["amb"].nevoa_passos)

def sortear_seed() -> None:
    st.session_state.seed = random.randint(0, 99999)

if "seed" not in st.session_state:
    st.session_state.seed = 42

# ---------- Barra lateral ----------
with st.sidebar:
    st.header("Configuração")
    cfg = dict(
        dificuldade=DIFICULDADES[st.selectbox("Dificuldade", list(DIFICULDADES), index=1)],
        nivel_inicial=st.selectbox("Nível inicial", [1, 2, 3, 4]),
        garantia_matar=st.slider("Garantia de matar", 0.70, 0.99, 0.80, 0.01),
        garantia_entrar=st.slider("Garantia de entrada", 0.50, 0.99, 0.95, 0.01),
        seed=int(st.number_input("Seed", min_value=0, step=1, key="seed")),
    )
    st.button("Sortear seed", on_click=sortear_seed, width="stretch")
    nome_guarda = st.selectbox("Personalidade do guarda", list(PRESETS))
    if nome_guarda == "Personalizado":
        cfg["guarda"] = dict(
            confianca=st.slider("Confiança nas pistas", 0.30, 1.00, 0.70, 0.05),
            custo_humano_morto=st.slider("Custo de matar um humano", 1.0, 20.0, 10.0, 0.5),
        )
    else:
        cfg["guarda"] = PRESETS[nome_guarda]
    som_ligado = st.toggle("Som", value=True)
    if st.button("Iniciar jogo", type="primary", width="stretch"):
        iniciar_jogo(cfg)
    st.caption("Mudanças aqui só valem depois de Iniciar jogo.")

aba_jogo, aba_base, aba_exp = st.tabs(["Jogo", "Base de conhecimento", "Experimentos"])

with aba_jogo:
    if "jogo" not in st.session_state:
        st.info("Escolha a configuração na barra lateral e clique em **Iniciar jogo**.")
    else:
        j = st.session_state.jogo
        amb, placar = j["amb"], j["placar"]
        tela = dict(placar, nivel=j["nivel_encontro"], vidas=VIDAS - amb.humanos_mortos)
        desenhar_tela(tela, j["pistas"], j["nevoa"], BASE, j["ag"].registro if j["pistas"] else [],
            garantia_matar=j["cfg"]["garantia_matar"], garantia_entrar=j["cfg"]["garantia_entrar"],
            confianca=j["cfg"]["guarda"]["confianca"])

        # toca o som da última decisão uma vez só (o player fica escondido)
        som = j.pop("som", None)
        if som and som_ligado and tocar(som):
            st.html("<style>[data-testid='stAudio']{display:none}</style>")
            for audio in tocar(som):  # vários arquivos tocam juntos
                st.audio(audio, format="audio/mpeg", autoplay=True)

        # mensagem da última decisão (o tipo real só aparece depois de decidir)
        r = j["resultado"]
        if r:
            tipo = NOME_TIPO_DECISAO.get(r.tipo_decisao, r.tipo_decisao)
            if r.correta and r.acao == Acao.MATAR:
                st.success(f"Era um monstro. Abatido no passo {r.passos} ({tipo}).")
            elif r.correta:
                st.success(f"Era um humano. Sobrevivente entrou no abrigo no passo {r.passos} ({tipo}).")
            elif r.acao == Acao.MATAR:
                st.error(f"Era um humano. Restam {VIDAS - amb.humanos_mortos} vidas ({tipo}).")
            else:
                st.error(f"Era um monstro. O abrigo foi invadido ({tipo}).")

        # controles
        fase = j["fase"]
        c1, c2, c3, c4 = st.columns(4)
        if c1.button("Próximo passo", disabled=fase != "encontro", width="stretch"):
            dar_passo()
            st.rerun()
        if c2.button("Rodar criatura", disabled=fase != "encontro", width="stretch"):
            while st.session_state.jogo["fase"] == "encontro":
                dar_passo()
            st.rerun()
        if c3.button("Próxima criatura", disabled=fase != "decidido", width="stretch"):
            proxima_criatura()
            st.rerun()
        if c4.button("Próximo nível", disabled=fase != "nivel_concluido", type="primary", width="stretch"):
            proximo_nivel()
            st.rerun()
        a1, a2 = st.columns([1, 3])
        automatico = a1.toggle("Automático")
        pausa = a2.slider("Pausa entre passos (s)", 0.3, 3.0, 1.0, 0.1)

        if fase == "nivel_concluido":
            st.subheader(f"Nível {j['nivel_encontro']} concluído")
        if fase == "fim":
            titulos = {
                "monstro_entrou": "💀 O abrigo foi invadido",
                "tres_humanos_mortos": "💀 O abrigo perdeu a confiança em você",
                "vitoria": "🏆 O abrigo sobreviveu",
            }
            with st.container(border=True):
                st.subheader(titulos[amb.motivo_fim])
                acertos = sum(h["acertou"] for h in placar["historico"])
                st.write(f"Pontuação final: **{placar['pontos']}** · acertos: **{acertos} de {len(placar['historico'])}**")
                f1, f2 = st.columns(2)
                if f1.button("Jogar de novo (mesma seed)"):
                    iniciar_jogo(j["cfg"])
                    st.rerun()
                if f2.button("Novo jogo"):
                    iniciar_jogo(dict(j["cfg"], seed=random.randint(0, 99999)))
                    st.rerun()

        with st.expander("Explicação do agente, passo a passo"):
            for linha in j["ag"].explicar() if j["pistas"] else []:
                st.write(linha)

        if placar["historico"]:
            st.subheader("Histórico")
            st.dataframe(pd.DataFrame(placar["historico"]), hide_index=True, width="stretch")

        # modo automático: avança sozinho e redesenha a tela
        if automatico and fase in ("encontro", "decidido", "nivel_concluido"):
            time.sleep(pausa)
            {"encontro": dar_passo, "decidido": proxima_criatura, "nivel_concluido": proximo_nivel}[fase]()
            st.rerun()

# ----------------------------------------------------------------------
# Aba Base de conhecimento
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
# Aba Experimentos: muitas criaturas por nível e dificuldade
# ----------------------------------------------------------------------
with aba_exp:
    st.subheader("Experimentos")
    n = int(st.number_input("Criaturas por combinação de nível e dificuldade", 50, 2000, 300, 50))
    if st.button("Rodar experimento", type="primary"):
        with st.spinner("Simulando..."):
            st.session_state.df = pd.concat([
                simular(n, dif, nivel, seed=cfg["seed"], garantia_matar=cfg["garantia_matar"],
                        garantia_entrar=cfg["garantia_entrar"], **cfg["guarda"])
                for dif in DIFICULDADES.values() for nivel in (1, 2, 3, 4)
            ], ignore_index=True)

    if "df" in st.session_state:
        df = st.session_state.df
        resumo = resumir(df)
        g1, g2, g3 = st.columns(3)
        g1.write("**Acurácia por nível**")
        g1.bar_chart(resumo.pivot(index="nivel", columns="dificuldade", values="acuracia"))
        g2.write("**Passos até decidir**")
        g2.bar_chart(resumo.pivot(index="nivel", columns="dificuldade", values="passos_medios"))
        g3.write("**% de decisões forçadas**")
        g3.bar_chart(resumo.pivot(index="nivel", columns="dificuldade", values="forcadas"))
        st.write("**Resumo e tipos de erro**")
        st.dataframe(resumo, hide_index=True, width="stretch")
        st.download_button("Baixar resultados (CSV)", df.to_csv(index=False), "resultados_penumbra.csv", "text/csv")
