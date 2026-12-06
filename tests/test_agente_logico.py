"""Teste final do AgenteLogico (critérios de conclusão do requisito 10)."""
from jogo import (Acao, AgenteAleatorio, AgenteLogico, Carta, EstadoDoJogo,
                  Personagem as P, Reacao, TipoReacao, agentes_aleatorios, jogar_partida)
from jogo.agente_logico import KnowledgeBase, Resultado, perceber, tem

DESAFIO = Reacao(TipoReacao.DESAFIO)


def montar(maos, mortas=None, vez=0):
    """Estado do Motor com mãos e cartas mortas fixas; `maos` é {nome: [Personagem]}."""
    e = EstadoDoJogo.nova_partida(list(maos), seed=0)
    for j in e.jogadores:
        j.cartas = [Carta(p) for p in maos[j.nome]]
        j.cartas_mortas = [Carta(p) for p in (mortas or {}).get(j.nome, [])]
    e.turno_atual = vez
    return e


def kb_de(estado, nome="Eu"):
    kb = KnowledgeBase()
    kb.sincronizar(perceber(estado, nome))
    return kb


def test_exaustao_tres_copias_contabilizadas():
    e = montar({"Eu": [P.DUQUE, P.DUQUE], "A": [P.CONDESSA], "B": [P.CAPITAO, P.CAPITAO]},
               mortas={"A": [P.DUQUE]})
    kb = kb_de(e)
    assert kb.ask(tem("A", P.DUQUE)) is Resultado.FALSO
    assert kb.ask(tem("B", P.DUQUE)) is Resultado.FALSO


def test_eliminacao_um_restante():
    e = montar({"Eu": [P.DUQUE, P.CAPITAO], "A": [P.ASSASSINO], "B": [P.EMBAIXADOR, P.EMBAIXADOR]},
               mortas={"A": [P.CONDESSA]})
    kb = kb_de(e)
    for p in (P.DUQUE, P.CAPITAO, P.EMBAIXADOR, P.CONDESSA):
        assert kb.tell(~tem("A", p))
    assert kb.ask(tem("A", P.ASSASSINO)) is Resultado.VERDADEIRO


def test_bluff_provado_leva_a_desafio_com_justificativa():
    e = montar({"A": [P.CONDESSA, P.CAPITAO], "Eu": [P.DUQUE, P.DUQUE], "B": [P.ASSASSINO]},
               mortas={"B": [P.DUQUE]})
    e.declarar_acao(Acao.IMPOSTO)
    agente = AgenteLogico("Eu")
    assert agente.reagir(e) == DESAFIO
    assert "Exaustão" in agente.justificativa.regra
    assert "A não possui Duque" in str(agente.justificativa)


def test_incerteza_passa():
    e = montar({"A": [P.CONDESSA, P.CAPITAO], "Eu": [P.CAPITAO, P.EMBAIXADOR], "B": [P.ASSASSINO, P.DUQUE]})
    e.declarar_acao(Acao.IMPOSTO)
    agente = AgenteLogico("Eu")
    assert agente.reagir(e) is None
    assert agente.justificativa.regra == "Passar"


def test_tell_incremental_e_retratacao():
    e = montar({"A": [P.CONDESSA, P.CAPITAO], "Eu": [P.CAPITAO, P.EMBAIXADOR], "B": [P.ASSASSINO, P.DUQUE]})
    agente = AgenteLogico("Eu")
    desafio_a = ["A: DECLAROU Imposto", "B: DESAFIOU A"]
    negativo = ~tem("A", P.DUQUE)

    e.historico += desafio_a + ["SUCESSO NO DESAFIO"]
    agente._atualizar(e)
    assert negativo in agente.kb.formulas  # desafio bem-sucedido gera fato negativo

    e.historico += ["A: iniciou troca", "A: concluiu troca"]
    agente._atualizar(e)
    assert negativo not in agente.kb.formulas  # troca retrata

    e.historico += desafio_a + ["SUCESSO NO DESAFIO"]
    agente._atualizar(e)
    assert negativo in agente.kb.formulas
    e.historico += desafio_a + ["FALHA NO DESAFIO"]
    agente._atualizar(e)
    assert negativo not in agente.kb.formulas  # desafio falho retrata


class MaoArmadilhada(list):
    """Lista cujo conteúdo não pode ser lido; `len` continua funcionando."""
    def __getitem__(self, i):
        raise AssertionError("leitura de carta de adversário")

    def __iter__(self):
        raise AssertionError("leitura de carta de adversário")


def test_privacidade_nao_le_maos_de_adversarios():
    def armadilhar(e):
        for j in e.jogadores:
            if j.nome != "Eu":
                j.cartas = MaoArmadilhada(j.cartas)
        return e

    maos = {"Eu": [P.DUQUE, P.CAPITAO], "A": [P.CONDESSA, P.CAPITAO], "B": [P.ASSASSINO, P.DUQUE]}
    e = armadilhar(montar(maos))
    agente = AgenteLogico("Eu")
    assert agente.escolher_acao(e)[0] in e.acoes_disponiveis()
    assert agente.escolher_carta_perdida(e, e.jogadores[1]) == 0

    e = armadilhar(montar(maos, vez=1))
    e.declarar_acao(Acao.IMPOSTO)
    assert agente.reagir(e) in (None, DESAFIO)


def jogar(seed):
    e = EstadoDoJogo.nova_partida(["Logico", "Ana", "Bia"], seed=seed)
    agentes = agentes_aleatorios(e)
    agentes["Logico"] = AgenteLogico("Logico")
    jogar_partida(e, agentes, max_turnos=200)
    return e


def test_partidas_completas_contra_aleatorio():
    for seed in (0, 1, 2):
        e = jogar(seed)
        assert e.historico[-1].startswith(("VENCEDOR", "Partida encerrada"))


def test_determinismo():
    assert jogar(3).historico == jogar(3).historico
    e = montar({"Eu": [P.DUQUE, P.CAPITAO], "A": [P.CONDESSA, P.CAPITAO], "B": [P.ASSASSINO, P.DUQUE]})
    a, b = AgenteLogico("Eu"), AgenteLogico("Eu")
    assert a.escolher_acao(e) == b.escolher_acao(e)
    assert a.justificativa == b.justificativa


def test_api_partida_com_agente_logico():
    from api.servico import FABRICAS_AGENTES
    from tests.test_api import TestClient, agente, app, criar, esperar, preparar

    preparar()
    assert "logico" in FABRICAS_AGENTES
    with TestClient(app) as client:
        criada = criar(client, [agente("Ana", "logico"), agente("Bia", "aleatorio")], seed=1)
        final = esperar(client, criada["partida_id"], criada["token_observador"],
                        lambda v: v["status"] != "em_andamento", prazo=30)
    assert final["status"] == "finalizada"
