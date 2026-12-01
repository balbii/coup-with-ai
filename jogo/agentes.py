
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple
import random

from .componentes import Acao, Carta, Jogador, Reacao, ACOES_COM_ALVO


# 1. INTERFACE QUE TODO AGENTE DEVE IMPLEMENTAR
# O agente apenas lê o estado e devolve decisões.
# Quem altera o estado é o loop da partida.
class Agente(ABC):

    def __init__(self, nome: str):
        self.nome = nome

    @abstractmethod
    def escolher_acao(
        self,
        estado
    ) -> Tuple[Acao, Optional[str]]:
        """Ação do turno e nome do alvo, ou None se a ação não tem alvo."""

    @abstractmethod
    def reagir(self, estado) -> Optional[Reacao]:
        """Reação à ação declarada, ou None para passar."""

    @abstractmethod
    def escolher_carta_perdida(
        self,
        estado,
        jogador: Jogador
    ) -> int:
        """Índice da influência que o jogador revela ao perder."""

    @abstractmethod
    def escolher_troca(
        self,
        estado,
        opcoes: List[Carta]
    ) -> Tuple[int, ...]:
        """Índices das cartas que o jogador mantém na troca."""


# 2. AGENTE QUE SORTEIA ENTRE AS OPÇÕES LEGAIS
class AgenteAleatorio(Agente):

    def __init__(
        self,
        nome: str,
        rng: random.Random = None,
        chance_de_reagir: float = 0.25
    ):
        super().__init__(nome)
        self.rng = rng if rng is not None else random.Random()
        self.chance_de_reagir = chance_de_reagir

    def escolher_acao(self, estado):
        acao = self.rng.choice(estado.acoes_disponiveis())

        if acao in ACOES_COM_ALVO:
            alvo = self.rng.choice(estado.alvos_disponiveis())
            return acao, alvo.nome

        return acao, None

    def reagir(self, estado):
        reacoes = estado.reacoes_disponiveis(self.nome)

        if not reacoes:
            return None

        if self.rng.random() >= self.chance_de_reagir:
            return None

        return self.rng.choice(reacoes)

    def escolher_carta_perdida(self, estado, jogador):
        return self.rng.randrange(len(jogador.cartas))

    def escolher_troca(self, estado, opcoes):
        quantidade = len(estado.jogador_da_vez.cartas)

        indices = list(range(len(opcoes)))
        self.rng.shuffle(indices)

        return tuple(indices[:quantidade])
