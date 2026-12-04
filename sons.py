"""Sons do Penumbra: efeitos em mp3 guardados em assets/sons/.

Cada evento do jogo aponta para um ou mais arquivos. Quando são vários,
eles tocam ao mesmo tempo (ex.: o monstro comendo + a pessoa gritando).
Se um arquivo não existir, o jogo continua funcionando, só sem aquele som.
"""

from pathlib import Path

PASTA = Path(__file__).resolve().parent / "assets" / "sons"

ARQUIVOS = {
    "monstro_abatido": ["monstro_morrendo.mp3"],
    "humano_entrou": ["porta_abrindo.mp3"],
    "humano_morto": ["erro.mp3", "grito.mp3"],
    "monstro_entrou": ["monstro_comendo.mp3", "grito.mp3"],
    "vitoria": ["vitoria.mp3"],
}


def carregar_sons(evento: str) -> list[bytes]:
    """Os bytes de cada mp3 do evento que existir na pasta."""
    caminhos = [PASTA / nome for nome in ARQUIVOS[evento]]
    return [c.read_bytes() for c in caminhos if c.exists()]