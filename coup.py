
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple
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


# 4. CLASSE AÇÃO
class Acao(Enum):
    RENDA = "Renda"
    AJUDA_EXTERNA = "Ajuda externa"
    IMPOSTO = "Imposto"
    GOLPE = "Golpe de Estado"
    ASSASSINAR = "Assassinar"
    EXTORQUIR = "Extorquir"
    TROCAR = "Trocar"


# 5. CLASSE ESTADO DO JOGO
@dataclass
class EstadoDoJogo:
    jogadores: List[Jogador]
    baralho: List[Carta] = field(default_factory=list)
    turno_atual: int = 0
    historico: List[str] = field(default_factory=list)

    cartas_em_troca: List[Carta] = field(default_factory=list)
    troca_pendente: bool = False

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

    # 6. IDENTIFICAR O VENCEDOR
    @property
    def vencedor(self):
        vivos = [
            jogador
            for jogador in self.jogadores
            if jogador.esta_vivo
        ]

        if len(vivos) == 1:
            return vivos[0]

        return None

    # 7. AVANÇAR PARA O PRÓXIMO JOGADOR
    def _proximo_turno(self):
        if self.vencedor is not None:
            return

        for _ in range(len(self.jogadores)):
            self.turno_atual = (
                self.turno_atual + 1
            ) % len(self.jogadores)

            if self.jogador_da_vez.esta_vivo:
                return

    # 8. LOCALIZAR E VALIDAR O ALVO
    def _buscar_alvo(self, nome: Optional[str]):
        if nome is None:
            raise ValueError("Esta ação exige um alvo.")

        for jogador in self.jogadores:
            if jogador.nome == nome:

                if jogador is self.jogador_da_vez:
                    raise ValueError(
                        "Você não pode escolher a si mesmo."
                    )

                if not jogador.esta_vivo:
                    raise ValueError(
                        "O alvo já foi eliminado."
                    )

                return jogador

        raise ValueError("Alvo não encontrado.")

    # 9. EXECUTAR AS AÇÕES DO COUP
    def executar_acao(
        self,
        acao: Acao,
        alvo: Optional[str] = None,
        indice_carta: Optional[int] = None
    ):

        # Verifica se a ação existe
        if not isinstance(acao, Acao):
            raise ValueError("Ação desconhecida.")

        # Verifica se a partida terminou
        if self.vencedor is not None:
            raise ValueError("A partida já terminou.")

        # Verifica se existe troca pendente
        if self.troca_pendente:
            raise ValueError(
                "Finalize a troca de cartas antes de agir."
            )

        jogador = self.jogador_da_vez

        # Regra das 10 moedas
        if jogador.moedas >= 10 and acao != Acao.GOLPE:
            raise ValueError(
                "Com 10 ou mais moedas, o golpe é obrigatório."
            )

        # Ações que exigem um alvo
        acoes_com_alvo = {
            Acao.GOLPE,
            Acao.ASSASSINAR,
            Acao.EXTORQUIR
        }

        # Valida o alvo
        vitima = None

        if acao in acoes_com_alvo:
            vitima = self._buscar_alvo(alvo)

        elif alvo is not None:
            raise ValueError(
                "Esta ação não aceita alvo."
            )

        # Valida o custo e a carta que será perdida
        if acao in {Acao.GOLPE, Acao.ASSASSINAR}:

            custo = 7 if acao == Acao.GOLPE else 3

            if jogador.moedas < custo:
                raise ValueError(
                    f"São necessárias {custo} moedas."
                )

            if (
                type(indice_carta) is not int
                or not 0 <= indice_carta < len(vitima.cartas)
            ):
                raise ValueError(
                    "Informe um índice válido da carta "
                    "que o alvo perderá."
                )

            # Recupera o objeto Carta da mão da vítima
            carta_perdida = vitima.cartas[indice_carta]

        elif indice_carta is not None:
            raise ValueError(
                "Esta ação não utiliza índice de carta."
            )

        # 9.1. RENDA (+1 moeda)
        if acao == Acao.RENDA:
            jogador.moedas += 1

        # 9.2. AJUDA EXTERNA (+2 moedas)
        elif acao == Acao.AJUDA_EXTERNA:
            jogador.moedas += 2

        # 9.3. IMPOSTO / DUQUE (+3 moedas)
        elif acao == Acao.IMPOSTO:
            jogador.moedas += 3

        # 9.4. GOLPE DE ESTADO (-7 moedas)
        elif acao == Acao.GOLPE:
            jogador.moedas -= 7

            
            vitima.revelar_carta(carta_perdida)

        # 9.5. ASSASSINAR (-3 moedas)
        elif acao == Acao.ASSASSINAR:
            jogador.moedas -= 3

            
            vitima.revelar_carta(carta_perdida)

        # 9.6. EXTORQUIR / CAPITÃO
        elif acao == Acao.EXTORQUIR:

            # Rouba até 2 moedas do alvo
            quantidade = min(2, vitima.moedas)

            vitima.moedas -= quantidade
            jogador.moedas += quantidade

        # 9.7. TROCAR / EMBAIXADOR
        elif acao == Acao.TROCAR:

            # Verifica se há cartas suficientes
            if len(self.baralho) < 2:
                raise ValueError(
                    "Não há cartas suficientes para a troca."
                )

            # Compra duas cartas do baralho
            self.cartas_em_troca = [
                self.baralho.pop(),
                self.baralho.pop()
            ]

            # Marca a troca como pendente
            self.troca_pendente = True

            # Registra a ação no histórico
            self.historico.append(
                f"{jogador.nome}: iniciou troca"
            )

            # A troca precisa ser finalizada
            return

        # 10. REGISTRAR A AÇÃO NO HISTÓRICO
        descricao = f"{jogador.nome}: {acao.value}"

        if acao in acoes_com_alvo:
            descricao += f" -> {vitima.nome}"

        self.historico.append(descricao)

        # 11. AVANÇAR O TURNO
        self._proximo_turno()

    # 12. CONSULTAR CARTAS DISPONÍVEIS NA TROCA
    def opcoes_de_troca(self):

        if not self.troca_pendente:
            raise ValueError(
                "Não existe troca pendente."
            )

        return (
            self.jogador_da_vez.cartas
            + self.cartas_em_troca
        )

    # 13. FINALIZAR A TROCA DO EMBAIXADOR
    def finalizar_troca(self, indices: Tuple[int, ...]):

        # Verifica se existe troca pendente
        if not self.troca_pendente:
            raise ValueError(
                "Não existe troca pendente."
            )

        # Reúne todas as cartas disponíveis
        opcoes = self.opcoes_de_troca()

        # Quantidade de cartas que o jogador deve manter
        quantidade_a_manter = len(
            self.jogador_da_vez.cartas
        )

        # Valida as escolhas do jogador
        if (
            not isinstance(indices, tuple)
            or len(indices) != quantidade_a_manter
            or any(type(i) is not int for i in indices)
            or len(set(indices)) != quantidade_a_manter
            or any(
                i < 0 or i >= len(opcoes)
                for i in indices
            )
        ):
            raise ValueError(
                "Escolha índices distintos e válidos "
                "para manter suas cartas."
            )

        # Cartas escolhidas pelo jogador
        escolhidas = [
            opcoes[i]
            for i in indices
        ]

        # Cartas que serão devolvidas ao baralho
        devolvidas = [
            carta
            for i, carta in enumerate(opcoes)
            if i not in indices
        ]

        # Atualiza a mão do jogador
        self.jogador_da_vez.cartas = escolhidas

        # Devolve as cartas restantes ao baralho
        self.baralho.extend(devolvidas)

        # Embaralha novamente o baralho
        random.shuffle(self.baralho)

        # Limpa o estado da troca
        self.cartas_em_troca = []
        self.troca_pendente = False

        # Registra a conclusão da troca
        self.historico.append(
            f"{self.jogador_da_vez.nome}: concluiu troca"
        )

        # Avança para o próximo jogador
        self._proximo_turno()

    # 14. MOSTRAR O ESTADO DO JOGO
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

        print(f"Troca pendente: {self.troca_pendente}")

        if self.vencedor is not None:
            print(f"Vencedor: {self.vencedor.nome}")
        else:
            print(f"Turno de: {self.jogador_da_vez.nome}")

        print(f"Histórico: {self.historico}")
