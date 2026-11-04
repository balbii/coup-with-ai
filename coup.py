
from dataclasses import dataclass, field
from enum import Enum
from typing import List
import random


# 1. PERSONAGENS DO COUP
class Personagem(Enum):
    DUQUE = "Duque"
    ASSASSINO = "Assassino"
    CAPITAO = "Capitão"
    EMBAIXADOR = "Embaixador"
    CONDESSA = "Condessa"


# 2. CLASSE CARTA
@dataclass
class Carta:
    personagem: Personagem

    def __str__(self):
        return self.personagem.value


# 3. CLASSE JOGADOR
@dataclass
class Jogador:
    nome: str
    cartas: List[Carta] = field(default_factory=list)
    moedas: int = 2
    cartas_mortas: List[Carta] = field(default_factory=list)

    @property
    def esta_vivo(self):
        return len(self.cartas) > 0

    def revelar_carta(self, carta: Carta):
        if carta not in self.cartas:
            return False

        self.cartas.remove(carta)
        self.cartas_mortas.append(carta)
        return True


# 4. CLASSE ESTADO DO JOGO
@dataclass
class EstadoDoJogo:
    jogadores: List[Jogador]
    baralho: List[Carta] = field(default_factory=list)    
    turno_atual: int = 0
    historico: List[str] = field(default_factory=list)

    @classmethod
    def nova_partida(cls, nomes_jogadores):
        if not 2 <= len(nomes_jogadores) <= 6:
            raise ValueError("Coup exige de 2 a 6 jogadores.")

        if len(set(nomes_jogadores)) != len(nomes_jogadores):
            raise ValueError("Os nomes devem ser únicos.")

        # Cria os jogadores
        jogadores = [
            Jogador(nome=nome)
            for nome in nomes_jogadores
        ]

        # Cria 3 cartas de cada personagem
        baralho = [
            Carta(personagem)
            for personagem in Personagem
            for _ in range(3)
        ]

        # Embaralha as 15 cartas
        random.shuffle(baralho)

        # Distribui 2 cartas por jogador
        for jogador in jogadores:
            for _ in range(2):
                jogador.cartas.append(baralho.pop())

        return cls(
            jogadores=jogadores,
            baralho=baralho,
            turno_atual=0,
            historico=["Partida iniciada"]
        )

    @property
    def jogador_da_vez(self):
        return self.jogadores[self.turno_atual]

    def obter_descarte(self):
        return [
            carta
            for jogador in self.jogadores
            for carta in jogador.cartas_mortas
        ]

    def mostrar_estado(self):
        print("\n===== ESTADO DO JOGO =====")

        for jogador in self.jogadores:
            cartas = [str(c) for c in jogador.cartas]
            mortas = [str(c) for c in jogador.cartas_mortas]

            print(f"\nJogador: {jogador.nome}")
            print(f"Cartas: {cartas}")
            print(f"Moedas: {jogador.moedas}")
            print(f"Cartas mortas: {mortas}")
            print(f"Vivo: {jogador.esta_vivo}")

        print(f"\nCartas no baralho: {len(self.baralho)}")
        print(f"Cartas no descarte: {len(self.obter_descarte())}")
        print(f"Turno de: {self.jogador_da_vez.nome}")
        print(f"Histórico: {self.historico}")
