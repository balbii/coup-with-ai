

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple

# 1. PERSONAGENS DO COUP
class Personagem(Enum):
    DUQUE = "Duque"
    ASSASSINO = "Assassino"
    CAPITAO = "Capitão"
    EMBAIXADOR = "Embaixador"
    CONDESSA = "Condessa"

# 2. CLASSE AÇÃO
class Acao(Enum):
    RENDA = "Renda"
    AJUDA_EXTERNA = "Ajuda externa"
    IMPOSTO = "Imposto"
    GOLPE = "Golpe de Estado"
    ASSASSINAR = "Assassinar"
    EXTORQUIR = "Extorquir"
    TROCAR = "Trocar"

# 2.1 Descricao por acao
DESCRICAO_POR_ACAO = {
    Acao.RENDA : "ganhe 1 moeda do tesouro.",
    Acao.AJUDA_EXTERNA : "ganhe 2 moedas do tesouro.",
    Acao.IMPOSTO : "ganhe 3 moedas do tesouro.",
    Acao.GOLPE : "pague 7 moedas e escolha um alvo para perder uma influência. Quando um jogador inicia sua rodada com 10 moedas ele é obrigado a dar um GOLPE.",
    Acao.ASSASSINAR : "pague 3 moedas e escolha um alvo para perder uma influência.",
    Acao.EXTORQUIR : "escolha um alvo e roube 2 de suas moedas",
    Acao.TROCAR : "adicione 2 cartas à sua mão e devolva 2 cartas para o baralho."
}

# Ações que exigem um alvo
ACOES_COM_ALVO = {
    Acao.GOLPE,
    Acao.ASSASSINAR,
    Acao.EXTORQUIR
}

# Ações em que o alvo perde uma influência
ACOES_QUE_TIRAM_INFLUENCIA = {
    Acao.GOLPE,
    Acao.ASSASSINAR
}

# 2.2 RESPOSTA DE OUTRO JOGADOR A UMA AÇÃO DECLARADA
class TipoReacao(Enum):
    DESAFIO = "Desafio"
    BLOQUEIO = "Bloqueio"

@dataclass(frozen=True)
class Reacao:
    tipo: TipoReacao
    influencia: Optional[Personagem] = None

    def __str__(self):
        if self.influencia is None:
            return self.tipo.value
        return f"{self.tipo.value} com {self.influencia.value}"


# 3. MAPEAMENTO GLOBAL EFEITOS DE PERSONAGEM

ACAO_POR_PERSONAGEM = {
    Personagem.DUQUE: Acao.IMPOSTO,
    Personagem.ASSASSINO: Acao.ASSASSINAR,
    Personagem.CAPITAO: Acao.EXTORQUIR,
    Personagem.EMBAIXADOR: Acao.TROCAR,
    Personagem.CONDESSA: None
}

PERSONAGEM_POR_ACAO = {
    acao : personagem
    for personagem, acao in ACAO_POR_PERSONAGEM.items()
    if acao
}

BLOQUEIO_POR_ACAO = {
    Acao.RENDA : [],
    Acao.AJUDA_EXTERNA : [Personagem.DUQUE],
    Acao.IMPOSTO : [],
    Acao.GOLPE : [],
    Acao.ASSASSINAR : [Personagem.CONDESSA],
    Acao.EXTORQUIR : [Personagem.CAPITAO, Personagem.EMBAIXADOR],
    Acao.TROCAR : []
}

BLOQUEIO_POR_PERSONAGEM = {
    personagem: acao
    for acao, personagens in BLOQUEIO_POR_ACAO.items()
    for personagem in personagens
}

BLOQUEIO_POR_PERSONAGEM.update({
    Personagem.ASSASSINO: None
})

# 3. CLASSE CARTA
# 3. CLASSE CARTA
@dataclass
class Carta:
    personagem: Personagem

    def __str__(self):
        return self.personagem.value

    def _acao(self):
        return ACAO_POR_PERSONAGEM[self.personagem]

    def _bloqueavel(self):
        if self._acao():
            return BLOQUEIO_POR_ACAO[self._acao()]
        else:
            return None

    def _bloqueia(self):
        return BLOQUEIO_POR_PERSONAGEM[self.personagem]

    def descricao(self):
        texto_nome = self.personagem.value

        if self._acao():
            texto_acao = DESCRICAO_POR_ACAO[self._acao()]
        else:
            texto_acao = ""

        if self._bloqueavel():
            texto_bloqueavel = f" Ação pode ser bloqueada por {self._bloqueavel()}."
        else:
            texto_bloqueavel = " Ação não pode ser bloqueada."

        if self._bloqueia():
            texto_bloqueio = f" Pode bloquear {self._bloqueia()}."
        else:
            texto_bloqueio = ""

        print(texto_nome + ": " + texto_acao + texto_bloqueavel + texto_bloqueio)
# 4. CLASSE JOGADOR
@dataclass
class Jogador:
    nome: str
    cartas: List[Carta] = field(default_factory=list)
    moedas: int = 2
    cartas_mortas: List[Carta] = field(default_factory=list)

    @property
    def esta_vivo(self):
        return len(self.cartas) > 0

    def buscar_carta(self, carta: Carta):
        if carta not in self.cartas:
            return False
  
        return True
    
    def descartar_carta(self, carta: Carta):
        if not self.buscar_carta(carta):
            raise ValueError("O jogador nao possui essa carta")

        self.cartas.remove(carta)
        self.cartas_mortas.append(carta)
        return