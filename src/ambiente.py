import random
import unicodedata

from src.modelos import Acao, Caracteristica, Percepcao, Resultado

MONSTRO = "monstro"
HUMANO = "humano"

PASSOS = 6  # distância inicial e número máximo de passos por criatura
CRIATURAS_POR_NIVEL = 3
NIVEL_MAXIMO = 4
HUMANOS_MORTOS_PARA_PERDER = 3

# Chance de a pista de um passo ser específica, por dificuldade.
CHANCE_ESPECIFICA = {"facil": 0.40, "medio": 0.25, "dificil": 0.15}

# Passos iniciais na névoa (sem pista) por nível: a criatura só é vista de perto.
NEVOA_POR_NIVEL = {1: 0, 2: 1, 3: 2, 4: 3}

# Certeza só de perto: pistas específicas só aparecem a essa distância ou menos.
DISTANCIA_DE_CERTEZA = 2

# Monstros disfarçados: nesses níveis, as genéricas dos monstros saem com o peso dos humanos.
NIVEIS_COM_DISFARCE = {3, 4}

# Parte dos humanos chega doente ou gripada.
CHANCE_DOENTE = 0.15   # ambíguas saem com o peso dos monstros
CHANCE_GRIPADO = 0.15  # os sintomas da gripe saem primeiro, todos juntos
SINTOMAS_GRIPE = ("tossindo", "voz_rouca", "pele_palida", "olhos_vermelhos")

class EstadoInvalido(RuntimeError):
  """Chamada fora de hora (ex.: esperar no último passo, jogar depois do fim)."""


def _normalizar(dificuldade: str) -> str:
  """'Fácil' -> 'facil', 'MÉDIO' -> 'medio'."""
  texto = unicodedata.normalize("NFKD", dificuldade.strip().lower())
  return "".join(ch for ch in texto if not unicodedata.combining(ch))


class Ambiente:
  def __init__(
    self,
    catalogo: list[Caracteristica],
    dificuldade: str = "medio",
    seed: int | None = None,
    nivel_inicial: int = 1,
    campanha: bool = True,
    prop_monstros: float = 0.5,
  ):
    """
    campanha=True: 4 níveis com 3 criaturas cada; matar 3 humanos ou deixar um
      monstro entrar encerra o jogo, e a névoa aumenta a cada nível.
    campanha=False: encontros independentes no nível `nivel_inicial`, sem fim
      de jogo (é o modo das simulações de 500 criaturas).
    """
    dificuldade = _normalizar(dificuldade)
    if dificuldade not in CHANCE_ESPECIFICA:
      raise ValueError(f"dificuldade inválida: {dificuldade!r}")
    if nivel_inicial not in NEVOA_POR_NIVEL:
      raise ValueError(f"nível inicial deve estar entre 1 e {NIVEL_MAXIMO}")
    if not 0 <= prop_monstros <= 1:
      raise ValueError("prop_monstros deve estar entre 0 e 1")

    self.dificuldade = dificuldade
    self.seed = seed if seed is not None else random.SystemRandom().randrange(2**32)
    self.nivel_inicial = nivel_inicial
    self.campanha = campanha
    self.prop_monstros = prop_monstros

    self._especificas = {
      lado: [c for c in catalogo if c.tipo == "especifica" and c.lado == lado]
      for lado in (MONSTRO, HUMANO)
    }
    self._comuns = [c for c in catalogo if c.tipo != "especifica"]

    self.humanos_mortos = 0
    self.fim_de_jogo = False
    self.motivo_fim: str | None = None  # monstro_entrou | tres_humanos_mortos | vitoria

    self._encontros = 0  # quantos encontros já começaram
    self._tipo_real: str | None = None
    self._pistas: list[Caracteristica] = []
    self._passo = 0
    self._nevoa_do_encontro = 0
    self._nivel_do_encontro = nivel_inicial
    self._condicao: str | None = None  # None | "doente" | "gripado" (só humanos)
    self._encerrado = True

  # --- estado visível para a interface ------------------------------------

  @property
  def passo(self) -> int:
    return self._passo

  @property
  def encerrado(self) -> bool:
    """True quando não há criatura em andamento (antes do 1º encontro ou após decidir)."""
    return self._encerrado

  @property
  def tipo_real(self) -> str | None:
    """RI03: só é revelado depois da decisão."""
    return self._tipo_real if self._encerrado else None

  @property
  def nivel(self) -> int:
    """Nível do encontro atual (ou do próximo, se não houver criatura em andamento)."""
    if not self.campanha:
      return self.nivel_inicial
    indice = max(self._encontros - 1, 0) if not self._encerrado else self._encontros
    return min(self.nivel_inicial + indice // CRIATURAS_POR_NIVEL, NIVEL_MAXIMO)

  @property
  def nevoa_passos(self) -> int:
    return NEVOA_POR_NIVEL[self.nivel]

  @property
  def criaturas_no_jogo(self) -> int:
    """Total de criaturas da campanha, a partir do nível inicial."""
    return (NIVEL_MAXIMO - self.nivel_inicial + 1) * CRIATURAS_POR_NIVEL

  # --- ciclo do encontro ---------------------------------------------------

  def novo_encontro(self) -> None:
    if self.fim_de_jogo:
      raise EstadoInvalido(f"o jogo acabou ({self.motivo_fim})")
    if not self._encerrado:
      raise EstadoInvalido("ainda há uma criatura em andamento")

    nevoa = self.nevoa_passos
    self._nivel_do_encontro = self.nivel
    rng = random.Random(f"{self.seed}:{self._encontros}")
    self._encontros += 1

    self._tipo_real = MONSTRO if rng.random() < self.prop_monstros else HUMANO
    self._condicao = self._sortear_condicao(rng) if self._tipo_real == HUMANO else None
    vistas: set[str] = set()
    self._pistas = []
    for i in range(PASSOS - nevoa):
      distancia = PASSOS - nevoa - i  # a 1ª pista visível está na distância PASSOS - nevoa
      pista = self._sortear_pista(rng, self._tipo_real, vistas, distancia)
      vistas.add(pista.id)
      self._pistas.append(pista)

    self._nevoa_do_encontro = nevoa
    self._passo = 0
    self._encerrado = False

  def proximo_passo(self) -> Percepcao:
    """A criatura chega 1 passo mais perto. Na névoa, a característica é None."""
    if self._encerrado:
      raise EstadoInvalido("não há criatura em andamento; chame novo_encontro()")
    if self._passo >= PASSOS:
      raise EstadoInvalido("a criatura está na porta; decida matar ou permitir")

    self._passo += 1
    indice = self._passo - 1 - self._nevoa_do_encontro
    caracteristica = self._pistas[indice] if indice >= 0 else None
    return Percepcao(
      passo=self._passo,
      distancia=PASSOS - self._passo + 1,
      caracteristica=caracteristica,
    )

  def aplicar(
    self,
    acao: Acao,
    *,
    tipo_decisao: str = "desconhecida",
    chance_monstro: float = float("nan"),
    cadeia: list[str] | None = None,
  ) -> Resultado | None:
    """Esperar devolve None (e é proibido no último passo). Matar e permitir encerram o encontro.

    tipo_decisao, chance_monstro e cadeia vêm do agente: o ambiente não os conhece,
    só os copia para o Resultado quando quem chama os informa.
    """
    if self._encerrado:
      raise EstadoInvalido("não há criatura em andamento")
    if self._passo == 0:
      raise EstadoInvalido("chame proximo_passo() antes de agir")

    if acao is Acao.ESPERAR:
      if self._passo >= PASSOS:
        raise EstadoInvalido("no último passo a decisão é obrigatória")
      return None

    tipo = self._tipo_real
    correta = (acao is Acao.MATAR) == (tipo == MONSTRO)
    self._encerrado = True
    self._atualizar_jogo(acao, tipo)

    return Resultado(
      acao=acao,
      tipo_real=tipo,
      correta=correta,
      tipo_decisao=tipo_decisao,
      chance_monstro=chance_monstro,
      passos=self._passo,
      cadeia=list(cadeia) if cadeia else [],
    )

  def _atualizar_jogo(self, acao: Acao, tipo: str) -> None:
    if tipo == HUMANO and acao is Acao.MATAR:
      self.humanos_mortos += 1
    if not self.campanha:
      return
    if tipo == MONSTRO and acao is Acao.PERMITIR:
      self.fim_de_jogo, self.motivo_fim = True, "monstro_entrou"
    elif self.humanos_mortos >= HUMANOS_MORTOS_PARA_PERDER:
      self.fim_de_jogo, self.motivo_fim = True, "tres_humanos_mortos"
    elif self._encontros >= self.criaturas_no_jogo:
      self.fim_de_jogo, self.motivo_fim = True, "vitoria"

  def _sortear_condicao(self, rng: random.Random) -> str | None:
    sorteio = rng.random()
    if sorteio < CHANCE_DOENTE:
      return "doente"
    if sorteio < CHANCE_DOENTE + CHANCE_GRIPADO:
      return "gripado"
    return None

  def _sortear_pista(
    self, rng: random.Random, tipo_real: str, vistas: set[str], distancia: int
  ) -> Caracteristica:
    # Sempre consome um número aleatório, para o sorteio ser estável.
    quer_especifica = rng.random() < CHANCE_ESPECIFICA[self.dificuldade]
    perto = distancia <= DISTANCIA_DE_CERTEZA
    especificas = [c for c in self._especificas[tipo_real] if c.id not in vistas]
    if quer_especifica and perto and especificas:
      pesos = [getattr(c, f"p_{tipo_real}") for c in especificas]
      return rng.choices(especificas, weights=pesos, k=1)[0]

    # Gripado: os sintomas da gripe aparecem antes de qualquer outra pista comum.
    if self._condicao == "gripado":
      sintomas = [c for c in self._comuns if c.id in SINTOMAS_GRIPE and c.id not in vistas]
      if sintomas:
        return rng.choice(sintomas)

    candidatas = [c for c in self._comuns if c.id not in vistas]
    pesos = [self._peso(c, tipo_real) for c in candidatas]
    return rng.choices(candidatas, weights=pesos, k=1)[0]

  def _peso(self, c: Caracteristica, tipo_real: str) -> float:
    """Peso de uma pista comum, com disfarce e doença aplicados."""
    if (tipo_real == MONSTRO and c.tipo == "generica"
        and self._nivel_do_encontro in NIVEIS_COM_DISFARCE):
      return c.p_humano  # monstro disfarçado imita as genéricas dos humanos
    if self._condicao == "doente" and c.tipo == "ambigua":
      return c.p_monstro  # humano doente mostra ambíguas como um monstro
    return getattr(c, f"p_{tipo_real}")