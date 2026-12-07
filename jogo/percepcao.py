from dataclasses import dataclass

from .componentes import Acao, Personagem


COPIAS_POR_PERSONAGEM = 3


@dataclass(frozen=True)
class Percepcao:
    nome_proprio: str
    cartas_proprias: tuple[Personagem, ...]
    jogadores: tuple[str, ...]
    influencias: dict[str, int]
    moedas: dict[str, int]
    cartas_reveladas: dict[str, tuple[Personagem, ...]]
    acao_pendente: Acao | None
    alvo_acao: str | None
    bloqueio: str | None
    influencia_declarada_bloqueio: Personagem | None
    desafio: str | None
    historico: tuple
    autor_acao: str | None = None


def _nome(jogador) -> str | None:
    return None if jogador is None else jogador.nome


def perceber(estado, nome_proprio: str) -> Percepcao:
    """Adaptador de Percepções: lê só dados públicos e a mão do próprio agente."""
    influencias, moedas, reveladas, proprias = {}, {}, {}, ()
    for j in estado.jogadores:
        moedas[j.nome] = j.moedas
        if hasattr(j, "cartas_mortas"):  # EstadoDoJogo
            reveladas[j.nome] = tuple(c.personagem for c in j.cartas_mortas)
            influencias[j.nome] = 2 - len(j.cartas_mortas)
        else:  # VisaoAgente
            reveladas[j.nome] = tuple(Personagem[n] for n in j.cartas_reveladas)
            influencias[j.nome] = j.influencias
        if j.nome == nome_proprio:
            proprias = tuple(c.personagem for c in j.cartas)
    return Percepcao(
        nome_proprio, proprias, tuple(j.nome for j in estado.jogadores),
        influencias, moedas, reveladas, estado.acao_pendente,
        _nome(estado.alvo_acao), _nome(estado.bloqueio),
        estado.influencia_declarada_bloqueio, _nome(estado.desafio),
        tuple(estado.historico),
        _nome(estado.jogador_da_vez) if estado.acao_pendente is not None else None,
    )

