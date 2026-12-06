from dataclasses import asdict, dataclass, fields
from enum import Enum
from itertools import combinations
from types import MappingProxyType
from typing import Iterable, Literal, TypeVar

from .agentes import Agente
from .componentes import (
    ACOES_COM_ALVO, ACOES_QUE_TIRAM_INFLUENCIA, BLOQUEIO_POR_ACAO,
    PERSONAGEM_POR_ACAO, Acao, Personagem, Reacao, TipoReacao,
)
from .estado import CUSTO_POR_ACAO
from .percepcao import COPIAS_POR_PERSONAGEM, Percepcao, perceber


class PerfilHeuristico(str, Enum):
    OFENSIVO = "ofensivo"
    EQUILIBRADO = "equilibrado"
    DEFENSIVO = "defensivo"
    PERSONALIZADO = "personalizado"


@dataclass(frozen=True)
class PesosHeuristicos:
    agressividade: int
    economia: int
    sobrevivencia: int
    tolerancia_risco: int

    def __post_init__(self):
        for campo in fields(self):
            valor = getattr(self, campo.name)
            if type(valor) is not int or not 0 <= valor <= 100:
                raise ValueError(f"O peso '{campo.name}' deve ser um inteiro de 0 a 100.")


PERFIS_HEURISTICOS = MappingProxyType({
    PerfilHeuristico.OFENSIVO: PesosHeuristicos(90, 40, 45, 75),
    PerfilHeuristico.EQUILIBRADO: PesosHeuristicos(60, 70, 65, 40),
    PerfilHeuristico.DEFENSIVO: PesosHeuristicos(40, 65, 95, 15),
})


@dataclass(frozen=True)
class ConfiguracaoHeuristica:
    perfil: PerfilHeuristico = PerfilHeuristico.EQUILIBRADO
    pesos: PesosHeuristicos | None = None

    def __post_init__(self):
        perfil = PerfilHeuristico(self.perfil)
        pesos_base = PERFIS_HEURISTICOS.get(perfil)
        if self.pesos is None and pesos_base is None:
            raise ValueError("Informe os quatro pesos para o perfil personalizado.")
        if self.pesos is not None and not isinstance(self.pesos, PesosHeuristicos):
            raise ValueError("Informe os pesos heurísticos na configuração.")
        if self.pesos is not None and self.pesos != pesos_base:
            perfil = PerfilHeuristico.PERSONALIZADO
        object.__setattr__(self, "perfil", perfil)
        object.__setattr__(self, "pesos", self.pesos if self.pesos is not None else pesos_base)


Parametro = Literal["agressividade", "economia", "sobrevivencia", "tolerancia_risco"]
TipoDecisao = Literal["acao", "reacao", "carta_perdida", "troca"]
T = TypeVar("T")


@dataclass(frozen=True)
class Opcao:
    descricao: str
    acao: str | None = None
    alvo: str | None = None
    reacao: str | None = None
    influencia: str | None = None
    indices: tuple[int, ...] = ()


@dataclass(frozen=True)
class Caracteristica:
    nome: str
    parametro: Parametro
    valor: float


@dataclass(frozen=True)
class Contribuicao:
    caracteristica: Caracteristica
    peso: float
    valor: float


@dataclass(frozen=True)
class Avaliacao:
    opcao: Opcao
    pontuacao: float
    contribuicoes: tuple[Contribuicao, ...]


@dataclass(frozen=True)
class Alternativa:
    opcao: Opcao
    pontuacao: float


@dataclass(frozen=True)
class JustificativaHeuristica:
    tipo: TipoDecisao
    perfil: str
    pesos: PesosHeuristicos
    escolhida: Avaliacao
    alternativas: tuple[Alternativa, ...]

    def serializar(self) -> dict:
        return asdict(self)

    def __str__(self) -> str:
        criterios = ", ".join(
            f"{c.caracteristica.nome}: {c.valor:+.2f}"
            for c in self.escolhida.contribuicoes if c.valor
        )
        detalhe = f" ({criterios})" if criterios else ""
        return f"{self.escolhida.opcao.descricao} · {self.escolhida.pontuacao:.2f} pontos{detalhe}"


GANHO_ECONOMICO = {Acao.RENDA: 1, Acao.AJUDA_EXTERNA: 2, Acao.IMPOSTO: 3}
LIMITE_EXTORSAO = 2
MOEDAS_DE_AMEACA = CUSTO_POR_ACAO[Acao.GOLPE]
VALOR_POR_CARTA = {
    Personagem.DUQUE: (0.20, 1.00, 0.35),
    Personagem.ASSASSINO: (1.00, 0.45, 0.10),
    Personagem.CAPITAO: (0.55, 0.75, 0.65),
    Personagem.EMBAIXADOR: (0.15, 0.20, 0.75),
    Personagem.CONDESSA: (0.00, 0.00, 1.00),
}
FORCA_DO_INDICIO = (1.0, 0.50, 0.30, 0.15)


def avaliar(opcao: Opcao, caracteristicas: Iterable[Caracteristica], pesos: PesosHeuristicos) -> Avaliacao:
    contribuicoes = []
    for caracteristica in caracteristicas:
        peso = getattr(pesos, caracteristica.parametro)
        if caracteristica.parametro == "tolerancia_risco":
            peso = 100 - peso
        peso /= 100
        contribuicoes.append(Contribuicao(caracteristica, peso, peso * caracteristica.valor))
    return Avaliacao(opcao, sum(c.valor for c in contribuicoes), tuple(contribuicoes))


def _copias_disponiveis(p: Percepcao, carta: Personagem) -> int:
    conhecidas = p.cartas_proprias.count(carta) + sum(
        reveladas.count(carta) for reveladas in p.cartas_reveladas.values()
    )
    return max(0, COPIAS_POR_PERSONAGEM - conhecidas)


def _risco_de_blefe(p: Percepcao, carta: Personagem | None) -> float:
    if carta is None or carta in p.cartas_proprias:
        return 0.0
    if _copias_disponiveis(p, carta) == 0:
        return 1.0
    return 0.60 if len(p.cartas_proprias) == 1 else 0.40


def _valor_da_mao(cartas: tuple[Personagem, ...]) -> tuple[float, float, float]:
    valores = [VALOR_POR_CARTA[carta] for carta in Personagem if carta in cartas]
    divisor = max(1, len(cartas))
    return tuple(sum(v[i] for v in valores) / divisor for i in range(3))


def _criterios_da_mao(cartas: tuple[Personagem, ...]) -> tuple[Caracteristica, ...]:
    ataque, economia, defesa = _valor_da_mao(cartas)
    return (
        Caracteristica("Potencial ofensivo da mão", "agressividade", ataque),
        Caracteristica("Potencial econômico da mão", "economia", economia),
        Caracteristica("Proteção oferecida pela mão", "sobrevivencia", defesa),
    )


def _criterios_acao(p: Percepcao, acao: Acao, alvo: str | None) -> tuple[Caracteristica, ...]:
    dano = acao in ACOES_QUE_TIRAM_INFLUENCIA
    moedas_alvo = p.moedas[alvo] if alvo is not None else 0
    ganho = min(LIMITE_EXTORSAO, moedas_alvo) if acao is Acao.EXTORQUIR else GANHO_ECONOMICO.get(acao, 0)
    bloqueavel = any(_copias_disponiveis(p, carta) for carta in BLOQUEIO_POR_ACAO[acao])
    risco = max(_risco_de_blefe(p, PERSONAGEM_POR_ACAO.get(acao)), 0.15 * bloqueavel)
    qualidade = sum(_valor_da_mao(p.cartas_proprias)) / 3
    return (
        Caracteristica("Potencial de causar dano", "agressividade", 0.65 * dano),
        Caracteristica("Possibilidade de eliminar o alvo", "agressividade",
                       0.35 if dano and p.influencias[alvo] == 1 else 0),
        Caracteristica("Pressão sobre o alvo com recursos", "agressividade",
                       0.25 * min(moedas_alvo / MOEDAS_DE_AMEACA, 1) if dano else 0),
        Caracteristica("Moedas retiradas do alvo", "agressividade",
                       0.30 * ganho / LIMITE_EXTORSAO if acao is Acao.EXTORQUIR else 0),
        Caracteristica("Ganho de moedas", "economia", ganho / 4),
        Caracteristica("Custo da ação", "economia", -0.55 * CUSTO_POR_ACAO.get(acao, 0) / MOEDAS_DE_AMEACA),
        Caracteristica("Oportunidade de renovar a mão", "sobrevivencia",
                       0.40 * (1 - qualidade) if acao is Acao.TROCAR else 0),
        Caracteristica("Risco estratégico de blefe ou bloqueio", "tolerancia_risco", -risco),
    )


def _avaliar_reacao(p: Percepcao, reacao: Reacao) -> tuple[Opcao, tuple[Caracteristica, ...]]:
    alvo_proprio = p.alvo_acao == p.nome_proprio
    ultima_carta = len(p.cartas_proprias) == 1
    ameaca = p.acao_pendente is Acao.ASSASSINAR and alvo_proprio
    moedas_em_jogo = min(p.moedas[p.nome_proprio], LIMITE_EXTORSAO) / LIMITE_EXTORSAO
    evita_extorsao = moedas_em_jogo if alvo_proprio and p.acao_pendente is Acao.EXTORQUIR else 0
    if reacao.tipo is TipoReacao.BLOQUEIO:
        carta = reacao.influencia
        return Opcao(f"Bloquear com {carta.value}", alvo=p.autor_acao,
                     reacao="BLOQUEIO", influencia=carta.name), (
            Caracteristica("Influência protegida", "sobrevivencia", (1.0 if ultima_carta else 0.75) * ameaca),
            Caracteristica("Moedas protegidas", "economia", 0.70 * evita_extorsao),
            Caracteristica("Ganho adversário impedido", "agressividade",
                           0.35 if p.acao_pendente is Acao.AJUDA_EXTERNA else 0),
            Caracteristica("Risco estratégico do bloqueio", "tolerancia_risco", -_risco_de_blefe(p, carta)),
        )

    alvo = p.bloqueio or p.autor_acao
    carta = p.influencia_declarada_bloqueio if p.bloqueio else PERSONAGEM_POR_ACAO[p.acao_pendente]
    restantes = _copias_disponiveis(p, carta)
    indicio = FORCA_DO_INDICIO[restantes]
    derruba_bloqueio_proprio = p.bloqueio is not None and p.autor_acao == p.nome_proprio
    return Opcao(f"Desafiar {alvo}", alvo=alvo, reacao="DESAFIO", influencia=carta.name), (
        Caracteristica("Pressão sobre o desafiado", "agressividade", indicio),
        Caracteristica("Oportunidade de recuperar a ação", "agressividade", 0.30 * indicio * derruba_bloqueio_proprio),
        Caracteristica("Moedas que o desafio pode proteger", "economia", 0.70 * indicio * evita_extorsao),
        Caracteristica("Influência que o desafio pode proteger", "sobrevivencia", indicio * ameaca),
        Caracteristica("Custo estratégico de perder o desafio", "tolerancia_risco",
                       -(1.0 if ultima_carta else 0.80) if restantes else 0),
    )


class AgenteHeuristico(Agente):
    def __init__(self, nome: str, configuracao: ConfiguracaoHeuristica | None = None):
        super().__init__(nome)
        self.configuracao = configuracao or ConfiguracaoHeuristica()
        self.justificativa: JustificativaHeuristica | None = None

    def _escolher(self, tipo: TipoDecisao,
                  candidatos: Iterable[tuple[T, Opcao, tuple[Caracteristica, ...]]]) -> T:
        pesos = self.configuracao.pesos
        avaliacoes = [(decisao, avaliar(opcao, criterios, pesos)) for decisao, opcao, criterios in candidatos]
        decisao, escolhida = max(avaliacoes, key=lambda item: item[1].pontuacao)
        self.justificativa = JustificativaHeuristica(
            tipo, self.configuracao.perfil.value, pesos, escolhida,
            tuple(Alternativa(a.opcao, a.pontuacao) for _, a in avaliacoes if a is not escolhida),
        )
        return decisao

    def escolher_acao(self, estado):
        p = perceber(estado, self.nome)
        alvos = tuple(j.nome for j in estado.alvos_disponiveis())
        acoes = estado.acoes_disponiveis()
        return self._escolher("acao", (
            ((acao, alvo), Opcao(f"{acao.value} contra {alvo}" if alvo is not None else acao.value,
                                 acao=acao.name, alvo=alvo), _criterios_acao(p, acao, alvo))
            for acao in Acao if acao in acoes
            for alvo in (alvos if acao in ACOES_COM_ALVO else (None,))
        ))

    def reagir(self, estado):
        p = perceber(estado, self.nome)
        opcoes = [(None, Opcao("Passar", reacao="PASSAR"), ())]
        opcoes.extend((reacao, *_avaliar_reacao(p, reacao)) for reacao in estado.reacoes_disponiveis(self.nome))
        return self._escolher("reacao", opcoes)

    def escolher_carta_perdida(self, estado, jogador):
        cartas = perceber(estado, self.nome).cartas_proprias
        return self._escolher("carta_perdida", (
            (i, Opcao(f"Revelar {carta.value}", influencia=carta.name, indices=(i,)),
             _criterios_da_mao(cartas[:i] + cartas[i + 1:]))
            for i, carta in enumerate(cartas)
        ))

    def escolher_troca(self, estado, opcoes):
        quantidade = len(perceber(estado, self.nome).cartas_proprias)
        return self._escolher("troca", (
            (indices, Opcao("Manter " + ", ".join(opcoes[i].personagem.value for i in indices), indices=indices),
             _criterios_da_mao(tuple(opcoes[i].personagem for i in indices)))
            for indices in combinations(range(len(opcoes)), quantidade)
        ))
