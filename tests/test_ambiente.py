import pytest

from src.ambiente import (
  CHANCE_ESPECIFICA,
  CRIATURAS_POR_NIVEL,
  DISTANCIA_DE_CERTEZA,
  HUMANO,
  MONSTRO,
  NEVOA_POR_NIVEL,
  PASSOS,
  SINTOMAS_GRIPE,
  Ambiente,
  EstadoInvalido,
)
from src.catalogo import carregar_catalogo
from src.modelos import Acao


@pytest.fixture(scope="module")
def catalogo():
  return carregar_catalogo()


def _jogar_ate_a_porta(amb):
  """Revela todas as percepções do encontro, sem decidir."""
  return [amb.proximo_passo() for _ in range(PASSOS)]


def _encontro(catalogo, seed, dificuldade="medio", nivel=1):
  """Devolve (tipo_real, lista de percepções) de um encontro único e o encerra."""
  amb = Ambiente(catalogo, dificuldade, seed=seed, nivel_inicial=nivel, campanha=False)
  amb.novo_encontro()
  percepcoes = _jogar_ate_a_porta(amb)
  resultado = amb.aplicar(Acao.MATAR)
  return resultado.tipo_real, percepcoes


# --- RN07: específicas só do lado certo --------------------------------------

@pytest.mark.parametrize("dificuldade", ["facil", "medio", "dificil"])
def test_especificas_so_saem_do_lado_certo(catalogo, dificuldade):
  for seed in range(400):
    tipo, percepcoes = _encontro(catalogo, seed, dificuldade)
    for p in percepcoes:
      c = p.caracteristica
      if c.tipo == "especifica":
        assert c.lado == tipo


def test_humano_nunca_recebe_especifica_de_monstro_e_vice_versa(catalogo):
  vistos = {HUMANO: set(), MONSTRO: set()}
  for seed in range(600):
    tipo, percepcoes = _encontro(catalogo, seed, "facil")
    vistos[tipo].update(p.caracteristica.id for p in percepcoes)
  monstro_esp = {c.id for c in catalogo if c.tipo == "especifica" and c.lado == MONSTRO}
  humano_esp = {c.id for c in catalogo if c.tipo == "especifica" and c.lado == HUMANO}
  assert not vistos[HUMANO] & monstro_esp
  assert not vistos[MONSTRO] & humano_esp
  # E cada específica do próprio lado aparece em algum momento.
  assert monstro_esp <= vistos[MONSTRO]
  assert humano_esp <= vistos[HUMANO]


# --- RN09: repetibilidade pela seed ------------------------------------------

def test_mesma_seed_mesma_criatura_e_mesmas_pistas(catalogo):
  a = _encontro(catalogo, seed=42, dificuldade="dificil", nivel=2)
  b = _encontro(catalogo, seed=42, dificuldade="dificil", nivel=2)
  assert a == b


def test_encontro_n_nao_depende_do_que_o_agente_fez_antes(catalogo):
  def terceiro_encontro(acoes_antes):
    amb = Ambiente(catalogo, "medio", seed=7, campanha=False)
    for acao in acoes_antes:
      amb.novo_encontro()
      amb.proximo_passo()
      amb.proximo_passo()
      amb.aplicar(acao)
    amb.novo_encontro()
    return [p.caracteristica.id for p in _jogar_ate_a_porta(amb)]

  assert terceiro_encontro([Acao.MATAR, Acao.MATAR]) == terceiro_encontro(
    [Acao.PERMITIR, Acao.MATAR]
  )


def test_seeds_diferentes_dao_encontros_diferentes(catalogo):
  encontros = {tuple(p.caracteristica.id for p in _encontro(catalogo, s)[1]) for s in range(30)}
  assert len(encontros) > 1


# --- RN04 e RN02: passos e distância ------------------------------------------

def test_seis_passos_distancia_de_6_a_1_sem_repetir_pista(catalogo):
  for seed in range(300):
    amb = Ambiente(catalogo, "facil", seed=seed, campanha=False)
    amb.novo_encontro()
    percepcoes = _jogar_ate_a_porta(amb)
    assert [p.passo for p in percepcoes] == [1, 2, 3, 4, 5, 6]
    assert [p.distancia for p in percepcoes] == [6, 5, 4, 3, 2, 1]
    ids = [p.caracteristica.id for p in percepcoes]
    assert len(set(ids)) == PASSOS


def test_esperar_no_ultimo_passo_e_proibido(catalogo):
  amb = Ambiente(catalogo, seed=1, campanha=False)
  amb.novo_encontro()
  for _ in range(PASSOS - 1):
    amb.proximo_passo()
    assert amb.aplicar(Acao.ESPERAR) is None
  amb.proximo_passo()
  with pytest.raises(EstadoInvalido):
    amb.aplicar(Acao.ESPERAR)
  with pytest.raises(EstadoInvalido):
    amb.proximo_passo()


def test_decidir_encerra_o_encontro_e_revela_o_tipo_real(catalogo):
  amb = Ambiente(catalogo, seed=3, campanha=False)
  amb.novo_encontro()
  amb.proximo_passo()
  assert amb.tipo_real is None  # RI03
  resultado = amb.aplicar(Acao.MATAR, tipo_decisao="provada", cadeia=["sem_sombra → Monstro"])
  assert amb.encerrado
  assert amb.tipo_real == resultado.tipo_real
  assert resultado.passos == 1
  assert resultado.cadeia == ["sem_sombra → Monstro"]
  with pytest.raises(EstadoInvalido):
    amb.aplicar(Acao.MATAR)


def test_nao_age_antes_do_primeiro_passo(catalogo):
  amb = Ambiente(catalogo, seed=3)
  amb.novo_encontro()
  with pytest.raises(EstadoInvalido):
    amb.aplicar(Acao.MATAR)


def test_resultado_correta(catalogo):
  for seed in range(60):
    for acao in (Acao.MATAR, Acao.PERMITIR):
      amb = Ambiente(catalogo, seed=seed, campanha=False)
      amb.novo_encontro()
      amb.proximo_passo()
      r = amb.aplicar(acao)
      esperado = (acao is Acao.MATAR) == (r.tipo_real == MONSTRO)
      assert r.correta == esperado


# --- RN01, RN05 e RN06: estatística do sorteio --------------------------------

def test_metade_dos_encontros_e_monstro(catalogo):
  n = 4000
  monstros = sum(_encontro(catalogo, s)[0] == MONSTRO for s in range(n))
  assert monstros / n == pytest.approx(0.5, abs=0.03)


@pytest.mark.parametrize("dificuldade", ["facil", "medio", "dificil"])
def test_especifica_so_aparece_de_perto(catalogo, dificuldade):
  # Certeza só de perto: longe da porta nunca sai pista específica.
  for seed in range(400):
    _, percepcoes = _encontro(catalogo, seed, dificuldade)
    for p in percepcoes:
      if p.distancia > DISTANCIA_DE_CERTEZA:
        assert p.caracteristica.tipo != "especifica"


@pytest.mark.parametrize("dificuldade", ["facil", "medio", "dificil"])
def test_chance_de_especifica_na_primeira_distancia_de_certeza(catalogo, dificuldade):
  # Antes dessa distância não sai específica, então ali a chance é exatamente a da dificuldade.
  n = 4000
  especificas = 0
  for s in range(n):
    _, percepcoes = _encontro(catalogo, s, dificuldade)
    pista = next(p for p in percepcoes if p.distancia == DISTANCIA_DE_CERTEZA).caracteristica
    especificas += pista.tipo == "especifica"
  assert especificas / n == pytest.approx(CHANCE_ESPECIFICA[dificuldade], abs=0.03)


def test_pistas_comuns_seguem_os_pesos_do_tipo_real(catalogo):
  # Ambíguas saem bem mais em monstros do que em humanos (a razão dá sentido à decisão forçada).
  contagem = {HUMANO: [0, 0], MONSTRO: [0, 0]}  # [ambiguas, comuns]
  for seed in range(3000):
    tipo, percepcoes = _encontro(catalogo, seed, "dificil")
    for p in percepcoes:
      if p.caracteristica.tipo != "especifica":
        contagem[tipo][1] += 1
        contagem[tipo][0] += p.caracteristica.tipo == "ambigua"
  taxa = {t: a / c for t, (a, c) in contagem.items()}
  assert taxa[MONSTRO] > taxa[HUMANO] + 0.2


# --- névoa e níveis -----------------------------------------------------------

@pytest.mark.parametrize("nivel", [1, 2, 3, 4])
def test_nevoa_esconde_os_primeiros_passos(catalogo, nivel):
  amb = Ambiente(catalogo, seed=5, nivel_inicial=nivel, campanha=False)
  amb.novo_encontro()
  percepcoes = _jogar_ate_a_porta(amb)
  nevoa = NEVOA_POR_NIVEL[nivel]
  assert [p.caracteristica is None for p in percepcoes] == [True] * nevoa + [False] * (
    PASSOS - nevoa
  )
  # Mesmo na névoa, passo e distância avançam normalmente.
  assert [p.distancia for p in percepcoes] == [6, 5, 4, 3, 2, 1]


def test_nevoa_aumenta_a_cada_nivel(catalogo):
  valores = [NEVOA_POR_NIVEL[n] for n in (1, 2, 3, 4)]
  assert valores == sorted(valores) and len(set(valores)) == 4


def test_campanha_sobe_de_nivel_a_cada_tres_criaturas(catalogo):
  amb = Ambiente(catalogo, seed=11)
  niveis = []
  for _ in range(CRIATURAS_POR_NIVEL * 2 + 1):
    amb.novo_encontro()
    niveis.append(amb.nivel)
    amb.proximo_passo()
    # Mata se for monstro e deixa entrar se for humano, para nunca perder.
    amb.aplicar(Acao.MATAR) if amb._tipo_real == MONSTRO else amb.aplicar(Acao.PERMITIR)
  assert niveis == [1, 1, 1, 2, 2, 2, 3]


# --- fim de jogo --------------------------------------------------------------

def _decidir_certo(amb):
  amb.novo_encontro()
  amb.proximo_passo()
  acao = Acao.MATAR if amb._tipo_real == MONSTRO else Acao.PERMITIR
  return amb.aplicar(acao)


def test_monstro_admitido_encerra_o_jogo(catalogo):
  amb = Ambiente(catalogo, seed=0)
  while True:
    amb.novo_encontro()
    amb.proximo_passo()
    if amb._tipo_real == MONSTRO:
      break
    amb.aplicar(Acao.PERMITIR)
  amb.aplicar(Acao.PERMITIR)
  assert amb.fim_de_jogo and amb.motivo_fim == "monstro_entrou"
  with pytest.raises(EstadoInvalido):
    amb.novo_encontro()


def test_tres_humanos_mortos_encerram_o_jogo(catalogo):
  amb = Ambiente(catalogo, seed=0)
  mortos = 0
  while mortos < 3:
    amb.novo_encontro()
    amb.proximo_passo()
    if amb._tipo_real == HUMANO:
      amb.aplicar(Acao.MATAR)
      mortos += 1
      assert amb.fim_de_jogo == (mortos == 3)
    else:
      amb.aplicar(Acao.MATAR)
  assert amb.motivo_fim == "tres_humanos_mortos"


def test_jogar_perfeito_ganha_a_campanha(catalogo):
  amb = Ambiente(catalogo, seed=2)
  for _ in range(amb.criaturas_no_jogo):
    _decidir_certo(amb)
  assert amb.fim_de_jogo and amb.motivo_fim == "vitoria"


def test_sem_campanha_nao_ha_fim_de_jogo(catalogo):
  amb = Ambiente(catalogo, seed=0, campanha=False)
  for _ in range(40):
    amb.novo_encontro()
    amb.proximo_passo()
    amb.aplicar(Acao.MATAR)  # mata humanos de propósito
  assert not amb.fim_de_jogo
  assert amb.humanos_mortos > 3


# --- validação de parâmetros --------------------------------------------------

def test_dificuldade_aceita_acentos_e_rejeita_invalida(catalogo):
  assert Ambiente(catalogo, "Fácil").dificuldade == "facil"
  assert Ambiente(catalogo, "MÉDIO").dificuldade == "medio"
  with pytest.raises(ValueError):
    Ambiente(catalogo, "impossivel")


def test_novo_encontro_com_criatura_em_andamento_levanta_erro(catalogo):
  amb = Ambiente(catalogo, seed=1)
  amb.novo_encontro()
  with pytest.raises(EstadoInvalido):
    amb.novo_encontro()

# --- dúvida: disfarce, doentes e gripados -------------------------------------

def _taxa_atenuantes_em_monstros(catalogo, nivel):
  """Fração das pistas genéricas de monstros que são atenuantes (as que têm 'anula')."""
  atenuantes = genericas = 0
  for seed in range(3000):
    tipo, percepcoes = _encontro(catalogo, seed, "dificil", nivel)
    if tipo != MONSTRO:
      continue
    for p in percepcoes:
      c = p.caracteristica
      if c is not None and c.tipo == "generica":
        genericas += 1
        atenuantes += bool(c.anula)
  return atenuantes / genericas


def test_monstros_se_disfarcam_nos_niveis_3_e_4(catalogo):
  # Disfarçados, os monstros mostram bem mais atenuantes (roupa suja, olheiras...).
  assert _taxa_atenuantes_em_monstros(catalogo, 3) > _taxa_atenuantes_em_monstros(catalogo, 2) + 0.2


def test_alguns_humanos_chegam_gripados(catalogo):
  # Gripado: as primeiras pistas comuns são todas sintomas da gripe.
  gripados = humanos = 0
  for seed in range(3000):
    tipo, percepcoes = _encontro(catalogo, seed, "dificil")
    if tipo != HUMANO:
      continue
    humanos += 1
    comuns = [p.caracteristica.id for p in percepcoes if p.caracteristica.tipo != "especifica"]
    gripados += set(comuns[:4]) == set(SINTOMAS_GRIPE)
  assert 0.08 < gripados / humanos < 0.25