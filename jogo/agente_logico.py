"""Agente lógico de Coup: KB proposicional em sympy, com TELL e ASK."""
from dataclasses import dataclass
from enum import Enum
from itertools import combinations
import re

from sympy import Symbol
from sympy.logic.boolalg import And, Not, Or
from sympy.logic.inference import satisfiable

from .agentes import Agente
from .componentes import Acao, BLOQUEIO_POR_ACAO, PERSONAGEM_POR_ACAO, Personagem, Reacao, TipoReacao

COPIAS_POR_PERSONAGEM = 3

# Da mais valiosa para a menos valiosa; ordem arbitrária, usada só para desempates.
RANKING_FIXO: tuple[Personagem, ...] = (
    Personagem.DUQUE, Personagem.CAPITAO, Personagem.EMBAIXADOR,
    Personagem.ASSASSINO, Personagem.CONDESSA,
)


class Resultado(Enum):
    VERDADEIRO = "VERDADEIRO"
    FALSO = "FALSO"
    DESCONHECIDO = "DESCONHECIDO"


def tem(jogador: str, personagem: Personagem) -> Symbol:
    """Proposição_Posse: jogador possui ao menos uma carta viva de personagem."""
    return Symbol(f"tem_{jogador}_{personagem.name}")


def _no_maximo(proposicoes, n: int):
    """No máximo n das proposições são verdadeiras."""
    return And(*(Not(And(*c)) for c in combinations(proposicoes, n + 1)))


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
    )


class KnowledgeBase:
    def __init__(self):
        self.formulas: list = []
        self.observacoes: list = []
        self.cartas_proprias: dict[Personagem, int] = {}
        self.cartas_reveladas: dict[Personagem, int] = {}
        self.influencias: dict[str, int] = {}
        self.jogadores: list[str] = []
        self.nome_proprio: str | None = None

    def copias_nao_vistas(self, personagem: Personagem) -> int:
        return (COPIAS_POR_PERSONAGEM - self.cartas_proprias.get(personagem, 0)
                - self.cartas_reveladas.get(personagem, 0))

    def sincronizar(self, percepcao) -> None:
        """Recalcula os contadores a partir do estado público e da mão própria."""
        self.nome_proprio = percepcao.nome_proprio
        self.jogadores = [j for j in percepcao.jogadores if j != self.nome_proprio]
        self.influencias = dict(percepcao.influencias)
        self.cartas_proprias = {p: 0 for p in Personagem}
        for p in percepcao.cartas_proprias:
            self.cartas_proprias[p] += 1
        self.cartas_reveladas = {p: 0 for p in Personagem}
        for mortas in percepcao.cartas_reveladas.values():
            for p in mortas:
                self.cartas_reveladas[p] += 1

    def _clausulas_regras(self) -> list:
        regras = []
        for c in Personagem:
            u = max(self.copias_nao_vistas(c), 0)
            posses = [tem(j, c) for j in self.jogadores]
            regras.append(_no_maximo(posses, u))  # u == 0 é a Regra_Exaustão
        for j in self.jogadores:
            k = self.influencias.get(j, 0)
            posses = [tem(j, c) for c in Personagem]
            if k == 0:
                regras.append(And(*(Not(p) for p in posses)))
            else:
                regras.extend((Or(*posses), _no_maximo(posses, k)))
        return regras

    def base_completa(self):
        return And(*self.formulas, *self._clausulas_regras())

    def tell(self, formula) -> bool:
        """Insere formula; se a KB ficar insatisfatível, a inserção é desfeita."""
        if formula in self.formulas:
            return True
        if not satisfiable(And(self.base_completa(), formula)):
            return False
        self.formulas.append(formula)
        return True

    def retratar(self, formula) -> None:
        if formula in self.formulas:
            self.formulas.remove(formula)

    def retratar_jogador(self, jogador: str) -> None:
        simbolos = {tem(jogador, c) for c in Personagem}
        self.formulas = [f for f in self.formulas if not (f.free_symbols & simbolos)]

    def registrar_observacao(self, obs) -> None:
        if obs not in self.observacoes:
            self.observacoes.append(obs)

    def ask(self, alegacao) -> Resultado:
        base = self.base_completa()
        if not satisfiable(And(base, Not(alegacao))):
            return Resultado.VERDADEIRO
        if not satisfiable(And(base, alegacao)):
            return Resultado.FALSO
        return Resultado.DESCONHECIDO

    def explicar(self, jogador: str, personagem: Personagem) -> str:
        """Rótulo da regra que sustenta ASK(tem(jogador, personagem)) = FALSO."""
        if self.copias_nao_vistas(personagem) == 0:
            return "Regra_Exaustão"
        if self.influencias.get(jogador) == 0:
            return "Regra_Eliminado"
        if Not(tem(jogador, personagem)) in self.formulas:
            return "Fato_Negativo_de_Desafio"
        return "inferência combinada (Limite_de_Cópias/Capacidade_da_Mão)"


@dataclass(frozen=True)
class EventoNormalizado:
    tipo: str  # declarou | bloqueou | desafiou | sucesso_desafio | falha_desafio
    #            | perdeu_carta | concluiu_troca | ignorar
    jogador: str | None = None
    acao: Acao | None = None
    alvo: str | None = None
    personagem: Personagem | None = None


_ACAO_POR_VALOR = {a.value: a for a in Acao}
_PERSONAGEM_POR_VALOR = {p.value: p for p in Personagem}
_ID_ASSENTO = re.compile(r"j(\d+)")


def _resolver_id(valor, jogadores):
    """ID de assento ("j1", ...) -> nome, pela posição em jogadores."""
    m = _ID_ASSENTO.fullmatch(valor) if isinstance(valor, str) else None
    if valor is None or valor in jogadores or m is None:
        return valor
    i = int(m.group(1)) - 1
    return jogadores[i] if 0 <= i < len(jogadores) else valor


def _bloqueador_unico(acao):
    donos = BLOQUEIO_POR_ACAO.get(acao, [])
    return donos[0] if len(donos) == 1 else None


def _normalizar_motor(historico, percepcao):
    """Strings do Motor; correlaciona DESAFIOU com SUCESSO/FALHA NO DESAFIO."""
    ultimo_bloqueio = max((i for i, s in enumerate(historico) if ": BLOQUEOU " in s), default=-1)
    acao = bloqueio = desafio = None  # contexto: ação, (autor, personagem), (desafiado, personagem)
    eventos = []
    for i, s in enumerate(historico):
        ev = EventoNormalizado("ignorar")
        if ": DECLAROU " in s:
            autor, _, resto = s.partition(": DECLAROU ")
            nome_acao, _, alvo = resto.partition(" -> ")
            acao, bloqueio = _ACAO_POR_VALOR[nome_acao], None
            ev = EventoNormalizado("declarou", autor, acao, alvo or None)
        elif ": BLOQUEOU " in s:
            autor, _, nome_acao = s.partition(": BLOQUEOU ")
            acao = _ACAO_POR_VALOR[nome_acao]
            p = _bloqueador_unico(acao)
            if p is None and i == ultimo_bloqueio and percepcao.bloqueio == autor:
                p = percepcao.influencia_declarada_bloqueio
            bloqueio = (autor, p)
            ev = EventoNormalizado("bloqueou", autor, acao, None, p)
        elif ": DESAFIOU " in s:
            autor, _, desafiado = s.partition(": DESAFIOU ")
            p = bloqueio[1] if bloqueio else PERSONAGEM_POR_ACAO.get(acao)
            desafio = (desafiado, p)
            ev = EventoNormalizado("desafiou", autor, acao, desafiado, p)
        elif s in ("SUCESSO NO DESAFIO", "FALHA NO DESAFIO") and desafio:
            tipo = "sucesso_desafio" if s.startswith("SUCESSO") else "falha_desafio"
            ev = EventoNormalizado(tipo, desafio[0], None, None, desafio[1])
        elif " perdeu " in s:
            nome, _, p = s.partition(" perdeu ")
            if p in _PERSONAGEM_POR_VALOR:
                ev = EventoNormalizado("perdeu_carta", nome, None, None, _PERSONAGEM_POR_VALOR[p])
        elif s.endswith(": concluiu troca"):
            ev = EventoNormalizado("concluiu_troca", s.removesuffix(": concluiu troca"))
        eventos.append(ev)
    return eventos


def _normalizar_api(historico, percepcao):
    """Dicts da API: enums por name, jogadores por ID de assento."""
    nomes = percepcao.jogadores
    acao = None
    eventos = []
    for item in historico:
        d = item["dados"]
        r = lambda chave: _resolver_id(d.get(chave), nomes)
        p = Personagem[d["influencia"]] if d.get("influencia") else None
        ev = EventoNormalizado("ignorar")
        match item["tipo"]:
            case "acao_declarada":
                acao = Acao[d["acao"]]
                ev = EventoNormalizado("declarou", r("jogador"), acao, r("alvo"))
            case "bloqueio_declarado":
                ev = EventoNormalizado("bloqueou", r("jogador"), acao, None, p)
            case "desafio_declarado":
                ev = EventoNormalizado("desafiou", r("jogador"), acao, r("desafiado"), p)
            case "desafio_resultado":
                tipo = "sucesso_desafio" if d["sucesso"] else "falha_desafio"
                ev = EventoNormalizado(tipo, r("desafiado"), None, None, p)
            case "influencia_perdida":
                ev = EventoNormalizado("perdeu_carta", r("jogador"), None, None, p)
            case "troca_concluida":
                ev = EventoNormalizado("concluiu_troca", r("jogador"))
        eventos.append(ev)
    return eventos


def normalizar_historico(percepcao) -> list[EventoNormalizado]:
    """Um-para-um: `len(resultado) == len(percepcao.historico)`."""
    historico = percepcao.historico
    if historico and isinstance(historico[0], dict):
        return _normalizar_api(historico, percepcao)
    return _normalizar_motor(historico, percepcao)


def _tell_evento(kb: KnowledgeBase, ev: EventoNormalizado) -> list:
    """TELL de um evento; devolve as fórmulas rejeitadas por inconsistência."""
    if ev.jogador == kb.nome_proprio:
        return []
    match ev.tipo:
        case "declarou":
            kb.registrar_observacao(("acao", ev.jogador, ev.acao, ev.alvo))
        case "bloqueou":
            kb.registrar_observacao(("bloqueio", ev.jogador, ev.personagem))
        case "sucesso_desafio":
            if ev.personagem is not None:
                formula = Not(tem(ev.jogador, ev.personagem))
            else:  # bloqueio de Extorquir: o alegado foi Capitão ou Embaixador
                formula = Or(Not(tem(ev.jogador, Personagem.CAPITAO)),
                             Not(tem(ev.jogador, Personagem.EMBAIXADOR)))
            return [] if kb.tell(formula) else [formula]
        case "falha_desafio" | "concluiu_troca":
            kb.retratar_jogador(ev.jogador)
    return []


def atualizar_kb(kb: KnowledgeBase, estado, cursor: int) -> tuple[int, list]:
    """Percepção -> sincroniza contadores -> TELL de `eventos[cursor:]`.
    Devolve o novo cursor e as fórmulas rejeitadas."""
    percepcao = perceber(estado, kb.nome_proprio)
    kb.sincronizar(percepcao)
    eventos = normalizar_historico(percepcao)
    rejeitadas = []
    for ev in eventos[cursor:]:
        rejeitadas += _tell_evento(kb, ev)
    return len(eventos), rejeitadas


PLURAL = {
    Personagem.DUQUE: "Duques", Personagem.ASSASSINO: "Assassinos",
    Personagem.CAPITAO: "Capitães", Personagem.EMBAIXADOR: "Embaixadores",
    Personagem.CONDESSA: "Condessas",
}


@dataclass(frozen=True)
class Justificativa:
    regra: str
    fatos: tuple[str, ...]
    texto: str

    def __str__(self):
        return self.texto


class AgenteLogico(Agente):
    def __init__(self, nome: str, rng=None):  # rng é ignorado: decisões determinísticas
        super().__init__(nome)
        self.kb = KnowledgeBase()
        self.kb.nome_proprio = nome
        self._cursor = 0
        self._rejeitadas: list = []
        self.justificativa: Justificativa | None = None

    def _atualizar(self, estado) -> None:
        self._cursor, rejeitadas = atualizar_kb(self.kb, estado, self._cursor)
        self._rejeitadas += rejeitadas

    def _justificar(self, regra: str, fatos: tuple[str, ...], texto: str) -> None:
        for formula in self._rejeitadas:
            texto += f"; TELL inconsistente ignorado: {formula}"
        self._rejeitadas = []
        self.justificativa = Justificativa(regra, fatos, texto)

    def escolher_acao(self, estado):
        self._atualizar(estado)
        p = perceber(estado, self.nome)
        disponiveis = estado.acoes_disponiveis()
        alvos = [a.nome for a in estado.alvos_disponiveis()]
        moedas = p.moedas[self.nome]

        def escolher(acao, alvo, regra, fatos, texto):
            self._justificar(regra, fatos, texto)
            return acao, alvo

        if Acao.GOLPE in disponiveis and moedas >= 7:
            alvo = min(alvos, key=lambda n: (p.influencias[n], alvos.index(n)))
            return escolher(Acao.GOLPE, alvo, "Golpe_de_Estado", (f"moedas={moedas}",),
                            f"Golpe_de_Estado: {moedas} moedas => golpe em {alvo}, menos influências")

        for acao in (Acao.ASSASSINAR, Acao.IMPOSTO, Acao.EXTORQUIR, Acao.TROCAR):
            c = PERSONAGEM_POR_ACAO[acao]
            if acao not in disponiveis or c not in p.cartas_proprias:
                continue
            fatos = (c.value,)
            if acao is Acao.ASSASSINAR:
                sem_condessa = [n for n in alvos
                                if self.kb.ask(tem(n, Personagem.CONDESSA)) is Resultado.FALSO]
                alvo = (sem_condessa or alvos)[0]
                if sem_condessa:
                    fatos += (f"ASK(tem({alvo}, CONDESSA)) = FALSO",)
            elif acao is Acao.EXTORQUIR:
                alvo = min(alvos, key=lambda n: (-p.moedas[n], alvos.index(n)))
            else:
                alvo = None
            return escolher(acao, alvo, "Ação_com_Personagem_Próprio", fatos,
                            f"Possuo {c.value} => {acao.value}" + (f" em {alvo}" if alvo else ""))

        if Acao.AJUDA_EXTERNA in disponiveis:
            duque = Or(*(tem(n, Personagem.DUQUE) for n in alvos))
            if self.kb.ask(duque) is Resultado.FALSO:
                return escolher(Acao.AJUDA_EXTERNA, None, "Ajuda_Externa",
                                ("ASK(algum adversário tem DUQUE) = FALSO",),
                                "Nenhum adversário possui Duque => ajuda externa")

        return escolher(Acao.RENDA, None, "Renda", (), "Nenhuma regra aplicável => renda")

    def _decidir(self, reacao, regra: str, fatos: tuple[str, ...], texto: str):
        self._justificar(regra, fatos, texto)
        return reacao

    def reagir(self, estado):
        self._atualizar(estado)
        p = perceber(estado, self.nome)
        opcoes = estado.reacoes_disponiveis(self.nome)
        desafio = Reacao(TipoReacao.DESAFIO)
        if p.bloqueio is not None:
            alegacao = (p.bloqueio, p.influencia_declarada_bloqueio)
        elif p.acao_pendente in PERSONAGEM_POR_ACAO:
            alegacao = (estado.jogador_da_vez.nome, PERSONAGEM_POR_ACAO[p.acao_pendente])
        else:
            alegacao = None
        ask = self.kb.ask(tem(*alegacao)) if alegacao and alegacao[1] else None

        if ask is Resultado.FALSO and desafio in opcoes:
            jogador, c = alegacao
            regra = self.kb.explicar(jogador, c)
            return self._decidir(desafio, regra, (f"¬tem({jogador}, {c.name})",),
                                 f"{regra}: {jogador} não possui {c.value} => desafiar")

        for r in opcoes:
            if r.tipo is TipoReacao.BLOQUEIO and r.influencia in p.cartas_proprias:
                return self._decidir(r, "Bloqueio_Próprio", (r.influencia.value,),
                                     f"Possuo {r.influencia.value} => bloquear")

        if (p.acao_pendente is Acao.ASSASSINAR and p.bloqueio is None
                and p.alvo_acao == self.nome and p.influencias[self.nome] == 1):
            fatos = (f"ASK(tem({alegacao[0]}, ASSASSINO)) = {ask.value}",)
            blefe = Reacao(TipoReacao.BLOQUEIO, Personagem.CONDESSA)
            if ask is Resultado.VERDADEIRO and blefe in opcoes:
                return self._decidir(blefe, "Caso_Letal", fatos,
                                     "Caso_Letal: Assassino provado, sem Condessa => blefar Condessa")
            if ask is Resultado.DESCONHECIDO and desafio in opcoes:
                return self._decidir(desafio, "Caso_Letal", fatos,
                                     "Caso_Letal: Assassino não provado, sem Condessa => desafiar")

        return self._decidir(None, "Passar", (), "Nenhuma regra de reação aplicável => passar")

    def escolher_carta_perdida(self, estado, jogador) -> int:
        self._atualizar(estado)
        if jogador.nome != self.nome:
            return 0
        cartas = [c.personagem for c in jogador.cartas]
        i = min(range(len(cartas)), key=lambda i: (-RANKING_FIXO.index(cartas[i]), i))
        self._justificar(
            "Ranking_Fixo", tuple(p.value for p in cartas),
            f"Ranking_Fixo: {cartas[i].value} é a de menor valor => perder {cartas[i].value}")
        return i

    def escolher_troca(self, estado, opcoes) -> tuple[int, ...]:
        self._atualizar(estado)
        k = self.kb.influencias[self.nome]
        ordem = sorted(range(len(opcoes)),
                       key=lambda i: (RANKING_FIXO.index(opcoes[i].personagem), i))
        mantidas = tuple(sorted(ordem[:k]))
        nomes = tuple(opcoes[i].personagem.value for i in mantidas)
        self._justificar("Ranking_Fixo", nomes,
                         f"Ranking_Fixo: maiores valores => manter {', '.join(nomes)}")
        return mantidas
