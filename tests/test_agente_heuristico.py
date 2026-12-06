import asyncio
import json

import httpx
import pytest

from api.app import app, partidas
from api.servico import VisaoAgente
from jogo import Acao, AgenteAleatorio, AgenteLogico, Carta, EstadoDoJogo, Personagem as P, Reacao, TipoReacao
from jogo.agente_heuristico import AgenteHeuristico, ConfiguracaoHeuristica, PesosHeuristicos, PerfilHeuristico
from jogo.partida import jogar_partida


def montar(*maos):
    estado = EstadoDoJogo.nova_partida(list("ABC"[:len(maos)]), seed=3)
    for jogador, mao in zip(estado.jogadores, maos):
        jogador.cartas = [Carta(p) for p in mao]
    return estado


def test_perfis_e_personalizacao_mudam_a_escolha_e_a_pontuacao():
    estado = montar([P.DUQUE, P.CAPITAO], [P.CONDESSA, P.EMBAIXADOR])
    estado.jogador_da_vez.moedas = 7
    estado.jogadores[1].moedas = 0
    ofensivo = AgenteHeuristico("A", ConfiguracaoHeuristica(PerfilHeuristico.OFENSIVO))
    equilibrado = AgenteHeuristico("A")
    defensivo = AgenteHeuristico("A", ConfiguracaoHeuristica(PerfilHeuristico.DEFENSIVO))
    personalizado = AgenteHeuristico("A", ConfiguracaoHeuristica(pesos=PesosHeuristicos(0, 100, 0, 0)))
    assert ofensivo.escolher_acao(estado) == (Acao.ASSASSINAR, "B")
    assert equilibrado.escolher_acao(estado) == defensivo.escolher_acao(estado) == (Acao.IMPOSTO, None)
    assert personalizado.escolher_acao(estado) == (Acao.IMPOSTO, None)
    agentes = (ofensivo, equilibrado, defensivo, personalizado)
    assert len({a.justificativa.perfil for a in agentes}) == 4
    assert len({a.justificativa.pesos for a in agentes}) == 4
    assert personalizado.justificativa.escolhida.pontuacao > equilibrado.justificativa.escolhida.pontuacao


@pytest.mark.parametrize("valor", [-1, 101, 1.5, True, "50"])
def test_pesos_invalidos(valor):
    with pytest.raises(ValueError, match="agressividade"):
        PesosHeuristicos(valor, 10, 10, 10)
    with pytest.raises(ValueError, match="quatro pesos"):
        ConfiguracaoHeuristica(PerfilHeuristico.PERSONALIZADO)


def test_justificativa_usa_a_mesma_avaliacao_e_desempate_deterministico():
    estado = montar([P.CONDESSA, P.EMBAIXADOR], [P.CAPITAO, P.ASSASSINO], [P.DUQUE])
    estado.jogador_da_vez.moedas = 10
    agente = AgenteHeuristico("A", ConfiguracaoHeuristica(pesos=PesosHeuristicos(0, 0, 0, 100)))
    assert agente.escolher_acao(estado) == (Acao.GOLPE, "B")
    justificativa = agente.justificativa
    assert len(justificativa.alternativas) == 1
    assert justificativa.alternativas[0].opcao.alvo == "C"
    assert agente.escolher_acao(estado) == (Acao.GOLPE, "B")
    assert agente.justificativa == justificativa
    dados = json.loads(json.dumps(justificativa.serializar()))
    assert dados["escolhida"]["opcao"]["alvo"] == "B"

    estado.jogador_da_vez.moedas = 2
    scores = []
    for tolerancia in (0, 100):
        agente = AgenteHeuristico("A", ConfiguracaoHeuristica(pesos=PesosHeuristicos(0, 100, 0, tolerancia)))
        agente.escolher_acao(estado)
        avaliacao = agente.justificativa.escolhida
        assert avaliacao.pontuacao == sum(c.valor for c in avaliacao.contribuicoes)
        for c in avaliacao.contribuicoes:
            assert -1 <= c.caracteristica.valor <= 1
            assert c.valor == c.peso * c.caracteristica.valor
        candidatos = (avaliacao, *agente.justificativa.alternativas)
        scores.append(next(a.pontuacao for a in candidatos if a.opcao.acao == "IMPOSTO"))
        assert avaliacao.pontuacao == max(a.pontuacao for a in candidatos)
    assert scores[0] < scores[1]


def test_bloqueio_legitimo_e_desafio_de_bloqueio_com_blefe_conhecido():
    estado = montar([P.ASSASSINO, P.DUQUE], [P.CONDESSA, P.EMBAIXADOR])
    estado.jogador_da_vez.moedas = 3
    estado.declarar_acao(Acao.ASSASSINAR, "B")
    agente = AgenteHeuristico("B")
    assert agente.reagir(estado) == Reacao(TipoReacao.BLOQUEIO, P.CONDESSA)
    assert agente.justificativa.escolhida.opcao.influencia == "CONDESSA"

    estado = montar([P.DUQUE, P.CAPITAO], [P.CAPITAO, P.EMBAIXADOR], [])
    estado.jogadores[2].cartas_mortas = [Carta(P.DUQUE), Carta(P.DUQUE)]
    estado.declarar_acao(Acao.AJUDA_EXTERNA)
    estado.bloqueio_acao("B", P.DUQUE)
    agente = AgenteHeuristico("A")
    assert agente.reagir(estado) == Reacao(TipoReacao.DESAFIO)
    assert agente.justificativa.escolhida.opcao.alvo == "B"
    estado.desafio_acao("A")
    assert estado.sucesso_desafio
    estado.resolver_desafio(0)


def test_perda_e_troca_preservam_as_cartas_valorizadas():
    estado = montar([P.ASSASSINO, P.DUQUE], [P.CAPITAO, P.EMBAIXADOR])
    agressivo = AgenteHeuristico("A", ConfiguracaoHeuristica(pesos=PesosHeuristicos(100, 0, 0, 0)))
    economico = AgenteHeuristico("A", ConfiguracaoHeuristica(pesos=PesosHeuristicos(0, 100, 0, 0)))
    assert agressivo.escolher_carta_perdida(estado, estado.jogador_da_vez) == 1
    assert economico.escolher_carta_perdida(estado, estado.jogador_da_vez) == 0
    estado.declarar_acao(Acao.TROCAR)
    estado.executar_acao()
    opcoes = estado.opcoes_de_troca()
    indices = economico.escolher_troca(estado, opcoes)
    assert len(indices) == len(set(indices)) == 2
    assert P.DUQUE in [opcoes[i].personagem for i in indices]
    estado.finalizar_troca(indices)


def test_percepcao_ignora_mao_adversaria_e_baralho():
    estado = montar([P.ASSASSINO, P.DUQUE], [P.CAPITAO, P.EMBAIXADOR])
    visao = VisaoAgente(estado, "A", [])

    class Adversario:
        def __getattr__(self, nome):
            assert nome != "cartas", "O agente tentou ler a mão adversária"
            return getattr(visao.jogadores[1], nome)

    class VisaoProtegida:
        jogadores = (visao.jogadores[0], Adversario())

        def __getattr__(self, nome):
            assert nome != "baralho", "O agente tentou ler o baralho"
            return getattr(visao, nome)

    agente = AgenteHeuristico("A")
    esperado = agente.escolher_acao(estado), agente.justificativa
    assert (agente.escolher_acao(VisaoProtegida()), agente.justificativa) == esperado
    estado.jogadores[1].cartas[0] = Carta(P.CONDESSA)
    assert (agente.escolher_acao(estado), agente.justificativa) == esperado


@pytest.mark.parametrize("adversario", [AgenteAleatorio, AgenteLogico])
def test_partida_completa_pelo_motor(adversario):
    estado = EstadoDoJogo.nova_partida(["A", "B"], seed=3)
    assert jogar_partida(estado, {"A": AgenteHeuristico("A"), "B": adversario("B")}) is not None


def test_api_configura_assentos_e_guarda_justificativas_sem_publica_las():
    async def executar():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            perfis = (await client.get("/agentes/heuristico/perfis")).json()
            assert set(perfis) == {"ofensivo", "defensivo", "equilibrado"}
            pesos = {**perfis["ofensivo"], "agressividade": 100}
            jogadores = [
                {"nome": "A", "controlador": "agente", "agente_id": "heuristico",
                 "config_heuristica": {"perfil": "ofensivo", "pesos": pesos}},
                {"nome": "B", "controlador": "agente", "agente_id": "heuristico",
                 "config_heuristica": {"perfil": "defensivo"}},
                {"nome": "C", "controlador": "agente", "agente_id": "logico"},
                {"nome": "D", "controlador": "agente", "agente_id": "aleatorio"},
            ]
            resposta = await client.post("/partidas", json={"jogadores": jogadores, "seed": 3})
            assert resposta.status_code == 201, resposta.text
            criada = resposta.json()
            partida = partidas[criada["partida_id"]]
            try:
                await asyncio.wait_for(partida.tarefa, timeout=30)
                assert partida.estado.vencedor is not None
                assert partida.configuracoes_heuristicas["j1"].perfil == PerfilHeuristico.PERSONALIZADO
                assert partida.configuracoes_heuristicas["j1"].pesos == PesosHeuristicos(**pesos)
                assert partida.configuracoes_heuristicas["j2"].perfil == PerfilHeuristico.DEFENSIVO
                assert partida.justificativas_heuristicas["d1"][0] == "j1"
                assert partida.justificativas_heuristicas["d1"][1].pesos == PesosHeuristicos(**pesos)
                publica = await client.get(f"/partidas/{partida.id}", headers={
                    "Authorization": f"Bearer {criada['token_observador']}",
                })
                assert publica.json()["status"] == "finalizada"
                assert "justificativa" not in publica.text and "pesos" not in publica.text
                assert "minhas_cartas" not in publica.json()
            finally:
                partidas.pop(partida.id)

    asyncio.run(executar())


@pytest.mark.parametrize("configuracao, tipo", [
    ({"perfil": "desconhecido"}, "heuristico"),
    ({"perfil": "personalizado"}, "heuristico"),
    ({"pesos": {"agressividade": 50}}, "heuristico"),
    ({"pesos": {"agressividade": 101, "economia": 50, "sobrevivencia": 50, "tolerancia_risco": 50}}, "heuristico"),
    ({"pesos": {"agressividade": True, "economia": 50, "sobrevivencia": 50, "tolerancia_risco": 50}}, "heuristico"),
    ({"perfil": "defensivo"}, "aleatorio"),
])
def test_api_rejeita_configuracao_invalida(configuracao, tipo):
    async def executar():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            resposta = await client.post("/partidas", json={"jogadores": [
                {"nome": "A", "controlador": "humano"},
                {"nome": "B", "controlador": "agente", "agente_id": tipo, "config_heuristica": configuracao},
            ]})
            assert resposta.status_code == 422
            assert resposta.json().get("mensagem") or resposta.json()["detail"]

    asyncio.run(executar())
