
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple
import random

from .componentes import Personagem, Acao, Carta, Jogador
from .componentes import Reacao, TipoReacao
from .componentes import ACOES_COM_ALVO, ACOES_QUE_TIRAM_INFLUENCIA
from .componentes import PERSONAGEM_POR_ACAO, BLOQUEIO_POR_ACAO

# Custo em moedas das ações que exigem pagamento
CUSTO_POR_ACAO = {
    Acao.GOLPE: 7,
    Acao.ASSASSINAR: 3
}



# 5. CLASSE ESTADO DO JOGO
@dataclass
class EstadoDoJogo:
    jogadores: List[Jogador]
    baralho: List[Carta] = field(default_factory=list)
    turno_atual: int = 0
    historico: List[str] = field(default_factory=list)
    seed : int = None
    rng: random.Random = None

    cartas_em_troca: List[Carta] = field(default_factory=list)    
    alvo_acao: Jogador = None
    bloqueio: Jogador = None
    influencia_declarada_bloqueio: Personagem = None
    desafio: Jogador = None
    sucesso_desafio: bool = None

    desafio_pendente: bool = False
    acao_pendente: Acao = None
    troca_pendente: bool = False

    @classmethod
    def nova_partida(cls, nomes_jogadores, seed = None):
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

        rng = random.Random(seed)

        # Embaralha as 15 cartas
        rng.shuffle(baralho)

        # Distribui 2 cartas por jogador
        for jogador in jogadores:
            for _ in range(2):
                jogador.cartas.append(baralho.pop())
       
        return cls(
            jogadores=jogadores,
            baralho=baralho,
            turno_atual=0,
            historico=["Partida iniciada"],
            seed=seed,
            rng=rng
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

    # 8. LOCALIZA JOGADOR
    def _buscar_jogador(self, nome: str):
        if nome is None:
            raise ValueError("Nome nao pode ser nulo.")

        for jogador in self.jogadores:
            if jogador.nome == nome:

                if not jogador.esta_vivo:
                    raise ValueError(
                        "O jogador já foi eliminado."
                    )

                return jogador

        raise ValueError("Jogador não encontrado.")

    # 8.1 AÇÕES QUE O JOGADOR DA VEZ PODE DECLARAR AGORA
    def acoes_disponiveis(self):
        moedas = self.jogador_da_vez.moedas

        if moedas >= 10:
            return [Acao.GOLPE]

        return [
            acao
            for acao in Acao
            if moedas >= CUSTO_POR_ACAO.get(acao, 0)
        ]

    # 8.2 ALVOS QUE O JOGADOR DA VEZ PODE ESCOLHER
    def alvos_disponiveis(self):
        return [
            jogador
            for jogador in self.jogadores
            if jogador.esta_vivo
            and jogador is not self.jogador_da_vez
        ]

    # 8.3 REAÇÕES QUE UM JOGADOR PODE DECLARAR AGORA
    def reacoes_disponiveis(self, nome: str):
        if self.acao_pendente is None or self.desafio is not None:
            return []

        jogador = self._buscar_jogador(nome)

        # Com bloqueio declarado, só resta desafiar o bloqueio
        if self.bloqueio is not None:
            if jogador is self.bloqueio:
                return []
            return [Reacao(TipoReacao.DESAFIO)]

        if jogador is self.jogador_da_vez:
            return []

        reacoes = []

        if self.acao_pendente in PERSONAGEM_POR_ACAO:
            reacoes.append(Reacao(TipoReacao.DESAFIO))

        # Assassinar e Extorquir só podem ser bloqueados pelo alvo
        if (
            self.acao_pendente not in ACOES_COM_ALVO
            or jogador is self.alvo_acao
        ):
            reacoes.extend(
                Reacao(TipoReacao.BLOQUEIO, personagem)
                for personagem in BLOQUEIO_POR_ACAO[self.acao_pendente]
            )

        return reacoes

    # 8.4 QUEM PERDE INFLUÊNCIA NO DESAFIO CORRENTE
    @property
    def perdedor_do_desafio(self):
        if self.desafio is None:
            return None

        if not self.sucesso_desafio:
            return self.desafio

        if self.bloqueio is not None:
            return self.bloqueio

        return self.jogador_da_vez

    # 8.5 SE A AÇÃO PENDENTE AINDA VAI ACONTECER
    def _motivo_sem_efeito(self):
        if self.acao_pendente is None:
            return "Nenhuma acao declarada."

        if (
            self.acao_pendente in ACOES_COM_ALVO
            and not self.alvo_acao.esta_vivo
        ):
            return "Acao sem efeito: alvo fora do jogo."

        if self.bloqueio is not None:
            if self.sucesso_desafio is not True:
                return "Acao bloqueada."
        elif self.sucesso_desafio is True:
            return "Acao contestada."

        return None

    @property
    def acao_tera_efeito(self):
        return self._motivo_sem_efeito() is None

    # 9. JOGADOR DA VEZ DECLARA AS ACAO
    def declarar_acao(
        self,
        acao: Acao,
        alvo: Optional[str] = None 
    ):

        # Verifica se a ação existe
        if not isinstance(acao, Acao):
            raise ValueError("Ação desconhecida.")

        # Verifica se a partida terminou
        if self.vencedor is not None:
            raise ValueError("A partida já terminou.")

        # Verifica se existe acao nao resolvida
        if self.acao_pendente:
            raise ValueError(
                "Finalize a acao atual antes de declarar uma nova acao."
            )

        # Verifica se existe bloqueio nao resolvido
        if self.bloqueio:
            raise ValueError(
                "Resolva o bloqueio antes de declarar uma nova acao."
            )

        # Verifica se existe desafio nao resolvido
        if self.desafio:
            raise ValueError(
                "Resolva ao desafio antes de declarar uma nova acao."
            )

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

        # Valida o alvo
        vitima = None

        if acao in ACOES_COM_ALVO:
            vitima = self._buscar_jogador(alvo)
            if vitima is self.jogador_da_vez:
                raise ValueError(
                    "O alvo não pode ser você mesmo"
                )

        elif alvo is not None:
            raise ValueError(
                "Esta ação não aceita alvo."
            )

        # Valida o custo
        custo = CUSTO_POR_ACAO.get(acao, 0)

        if jogador.moedas < custo:
            raise ValueError(
                f"São necessárias {custo} moedas."
            )

        self.acao_pendente = acao
        self.alvo_acao = vitima

        # REGISTRA A AÇÃO NO HISTÓRICO
        descricao = f"{jogador.nome}: DECLAROU {acao.value}"

        if acao in ACOES_COM_ALVO:
            descricao += f" -> {vitima.nome}"

        self.historico.append(descricao)
        return

# 10. JOGADOR DECLARA BLOQUEAR ACAO DE JOGADOR ATUAL USANDO INFLUENCIA
    def bloqueio_acao(self, nome_jogador_bloqueando: str, influencia_declarada: Personagem):

        jogador_bloqueando = self._buscar_jogador(nome_jogador_bloqueando)

        # Valida se jogador existe
        if jogador_bloqueando not in self.jogadores:
            raise ValueError(f"Jogador {jogador_bloqueando.nome} não existe")

        # Valida se jogador esta vivo
        if not jogador_bloqueando.esta_vivo:
            raise ValueError(f"Jogador {jogador_bloqueando.nome} não está vivo")

        # Valida se jogador é diferente do jogador da vez
        if jogador_bloqueando is self.jogador_da_vez:
            raise ValueError("Você não pode bloquear a si mesmo.")

        # Valida se acao já não foi declarada
        if self.acao_pendente is None:
            raise ValueError("Acao deve ser declarada antes de bloqueio")

        # Valida se bloqueio já foi declarado
        if self.bloqueio is not None:
            raise ValueError("Apenas um bloqueio pode ser declarado por vez")
        
        # Valida se desafio já foi declarado
        if self.desafio is not None:
            raise ValueError("Bloqueio deve ser declarado antes de desafio")
        
        # Valida se influencia não foi declarada
        if influencia_declarada is None:
            raise ValueError("Deve declarar influência para realizar bloqueio")

        # Valida se acao pode ser bloqueada
        if not BLOQUEIO_POR_ACAO[self.acao_pendente]:      
            raise ValueError("Acao nao pode ser bloqueada")
        
        # Valida se acao pode ser bloqueada pela carta declarada
        if not influencia_declarada in BLOQUEIO_POR_ACAO[self.acao_pendente]:
            raise ValueError(f"{self.acao_pendente} so pode ser bloqueada declarando {BLOQUEIO_POR_ACAO[self.acao_pendente]}.")
        
        # Assassinar ou Extorquir so pode ser bloqueado pelo alvo da acao
        elif self.acao_pendente is Acao.ASSASSINAR or self.acao_pendente is Acao.EXTORQUIR:
            if jogador_bloqueando is not self.alvo_acao:
                raise ValueError(f"{self.acao_pendente} só pode ser bloqueada pelo alvo da acao.")
    
        self.bloqueio = jogador_bloqueando
        self.influencia_declarada_bloqueio = influencia_declarada
        
        # REGISTRA A AÇÃO NO HISTÓRICO
        descricao = f"{jogador_bloqueando.nome}: BLOQUEOU {self.acao_pendente.value}"

        self.historico.append(descricao)

        return
            
# 11. JOGADOR REALIZA DESAFIO
    def desafio_acao(self, nome_jogador_desafiando: str):
        
        # Valida se jogador existe e está vivo
        jogador_desafiando = self._buscar_jogador(nome_jogador_desafiando)

        # Valida se acao ainda não foi declarada
        if self.acao_pendente is None:
            raise ValueError("Acao deve ser declarada antes de bloqueio")
        
        # Valida se desafio já foi declarado
        if self.desafio is not None:
            raise ValueError("Somente um desafio pode ser declarado por vez")

        # Trata separadamente desafio de bloqueio e desafio de acao normal
        # Valida e decide quem deve mostrar a carta
        if self.bloqueio is not None:
            # BLOQUEIO

            # Valida se jogador desafiando não é quem fez o bloqueio
            if jogador_desafiando is self.bloqueio:
                raise ValueError("Jogador que realizou bloqueio nao pode desafiar a si mesmo")
                 
            carta = Carta(self.influencia_declarada_bloqueio)
            jogador = self.bloqueio

        else:
            # ACAO NORMAL

            # Valida se acao pode ser desafiada
            if not self.acao_pendente in PERSONAGEM_POR_ACAO:
                raise ValueError(f"{self.acao_pendente} nao pode ser contestada.")

            # Valida se jogador desfiando não é quem declarou a acao
            if jogador_desafiando is self.jogador_da_vez:
                raise ValueError("Jogador que realizou acao nao pode desafiar a si mesmo")
                        
            carta = Carta(PERSONAGEM_POR_ACAO[self.acao_pendente])
            jogador = self.jogador_da_vez
        
        self.desafio = jogador_desafiando
        self.desafio_pendente = True

        # REGISTRA A AÇÃO NO HISTÓRICO
        descricao = f"{jogador_desafiando.nome}: DESAFIOU {jogador.nome}"
        self.historico.append(descricao)     

        if jogador.buscar_carta(carta):
            # Jogador desafiado tinha a carta            
            self.sucesso_desafio = False

            # Jogador revela influência e troca
            jogador.cartas.remove(carta)
            self.baralho.append(carta)
            self.rng.shuffle(self.baralho)
            jogador.cartas.append(self.baralho.pop())
            return
        else:
            # Jogador desafiado nao tinha a carta
            self.sucesso_desafio = True
            return


# 12. RESOLVER DESAFIO
    def resolver_desafio(self, indice_carta: int):

        if self.desafio is None:
            raise ValueError("Nenhum desafio para ser resolvido.")

        vitima = self.perdedor_do_desafio

        if (
            type(indice_carta) is not int
            or not 0 <= indice_carta < len(vitima.cartas)
        ):
            raise ValueError(
                "Informe um índice válido da carta "
                "que será revelada."
            )

        if self.sucesso_desafio:
            self.historico.append("SUCESSO NO DESAFIO")
        else:
            self.historico.append("FALHA NO DESAFIO")

        carta_perdida = vitima.cartas[indice_carta]
        vitima.descartar_carta(carta_perdida)

        descricao = f"{vitima.nome} perdeu {carta_perdida.personagem.value}"
        self.historico.append(descricao)

        self.desafio_pendente = False

        return
            
# 13. EXECUTAR AS AÇÕES DO COUP
    def executar_acao(
        self,
        indice_carta: Optional[int] = None
    ):
      
        vitima = self.alvo_acao
        jogador = self.jogador_da_vez          

        if self.acao_pendente is None:
            raise ValueError("Nenhuma acao para ser resolvida.")

        motivo = self._motivo_sem_efeito()

        if motivo is not None:
            self.historico.append(motivo)
            self.acao_pendente = None
            return

        # Valida a carta que será perdida
        if self.acao_pendente in ACOES_QUE_TIRAM_INFLUENCIA:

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

        # 12.1. RENDA (+1 moeda)
        if self.acao_pendente == Acao.RENDA:
            jogador.moedas += 1

        # 12.2. AJUDA EXTERNA (+2 moedas)
        elif self.acao_pendente == Acao.AJUDA_EXTERNA:
            jogador.moedas += 2

        # 12.3. IMPOSTO / DUQUE (+3 moedas)
        elif self.acao_pendente == Acao.IMPOSTO:
            jogador.moedas += 3

        # 12.4. GOLPE DE ESTADO (-7 moedas)
        # 12.5. ASSASSINAR (-3 moedas)
        elif self.acao_pendente in CUSTO_POR_ACAO:
            jogador.moedas -= CUSTO_POR_ACAO[self.acao_pendente]

            vitima.descartar_carta(carta_perdida)

        # 12.6. EXTORQUIR / CAPITÃO
        elif self.acao_pendente == Acao.EXTORQUIR:

            # Rouba até 2 moedas do alvo
            quantidade = min(2, vitima.moedas)

            vitima.moedas -= quantidade
            jogador.moedas += quantidade

        # 12.7. TROCAR / EMBAIXADOR
        elif self.acao_pendente == Acao.TROCAR:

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
            self.acao_pendente = None
            return

        # REGISTRAR A AÇÃO NO HISTÓRICO
        descricao = f"{jogador.nome}: REALIZOU {self.acao_pendente.value}"
        if self.acao_pendente in ACOES_COM_ALVO:
            descricao += f" -> {vitima.nome}"

        self.historico.append(descricao)

        if self.acao_pendente in ACOES_QUE_TIRAM_INFLUENCIA:
            descricao2 = f"{vitima.nome} perdeu {carta_perdida.personagem.value}"
            self.historico.append(descricao2)

        self.acao_pendente = None
        return     


    # 14. CONSULTAR CARTAS DISPONÍVEIS NA TROCA
    def opcoes_de_troca(self):

        if not self.troca_pendente:
            raise ValueError(
                "Não existe troca pendente."
            )

        return (
            self.jogador_da_vez.cartas
            + self.cartas_em_troca
        )

    # 15. FINALIZAR A TROCA DO EMBAIXADOR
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
        self.rng.shuffle(self.baralho)

              
        self.troca_pendente = False

        # Registra a conclusão da troca
        self.historico.append(
            f"{self.jogador_da_vez.nome}: concluiu troca"
        )
        return

    # 16. Variaveis que sao resetadas por turno
    def _reseta_variavies(self):
            self.cartas_em_troca = []
            self.alvo_acao = None
            self.bloqueio = None
            self.influencia_declarada_bloqueio = None
            self.desafio = None
            self.sucesso_desafio = None
            self.desafio_pendente = False
            return

    # 17. FIM DE TURNO
    def finalizar_turno(self):
        if self.desafio_pendente:
            raise ValueError("Desafio pendente.")
        
        if self.acao_pendente:
            raise ValueError("Acao pendente.")
        
        if self.troca_pendente:
            raise ValueError("Troca pendente.")

        self._reseta_variavies()

        descricao = "Fim do turno"
        self.historico.append(descricao)

        self._proximo_turno()
        return

    # 18. MOSTRAR O ESTADO DO JOGO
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

        if self.seed:
            print(f"[Seed: {self.seed}]")
        else:
            print("[Sem seed]")

        print(f"Desafio pendente: {self.desafio_pendente}")
        print(f"Acao pendente: {not self.acao_pendente is None}")
        print(f"Troca pendente: {self.troca_pendente}")

        if self.vencedor is not None:
            print(f"Vencedor: {self.vencedor.nome}")
        else:
            print(f"Turno de: {self.jogador_da_vez.nome}")

    # 19. MOSTRAR O HISTÓRICO, UM EVENTO POR LINHA
    def mostrar_historico(self):
        print("\n===== HISTÓRICO =====\n")

        for evento in self.historico:
            print(evento)
