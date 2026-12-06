import json
import time
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.app import app, partidas
from api.servico import FABRICAS_AGENTES, logger
from jogo import Acao, Agente, Carta, Personagem, Reacao, TipoReacao, jogar_turno


class AgenteFixo(Agente):
    def __init__(self, nome, acao=Acao.RENDA, reacao=None, pausa_acao=None,
                 visao_restrita=True):
        super().__init__(nome)
        self.acao = acao
        self.reacao = reacao
        self.pausa_acao = pausa_acao
        self.visao_restrita = visao_restrita

    def escolher_acao(self, estado):
        if self.pausa_acao is not None:
            assert self.pausa_acao.wait(5), "Agente de teste não foi liberado."
        if self.visao_restrita:
            assert not hasattr(estado, "baralho")
            assert all(j.cartas is None for j in estado.jogadores if j.nome != self.nome)
        return self.acao, None

    def reagir(self, estado):
        return self.reacao

    def escolher_carta_perdida(self, estado, jogador):
        return 0

    def escolher_troca(self, estado, opcoes):
        return tuple(range(len(estado.jogador_da_vez.cartas)))


def preparar():
    partidas.clear()
    FABRICAS_AGENTES["fixo"] = lambda nome, rng: AgenteFixo(nome)
    FABRICAS_AGENTES["troca"] = lambda nome, rng: AgenteFixo(nome, Acao.TROCAR)
    FABRICAS_AGENTES["imposto"] = lambda nome, rng: AgenteFixo(nome, Acao.IMPOSTO)


def criar(client, assentos, **campos):
    resposta = client.post("/partidas", json={"jogadores": assentos, **campos})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def humano(nome="Ana"):
    return {"nome": nome, "controlador": "humano"}


def agente(nome="Bia", tipo="fixo"):
    return {"nome": nome, "controlador": "agente", "agente_id": tipo}


def cabecalho(token):
    return {"Authorization": f"Bearer {token}"}


def esperar(client, partida_id, token, condicao, prazo=5):
    limite = time.monotonic() + prazo
    while time.monotonic() < limite:
        resposta = client.get(f"/partidas/{partida_id}", headers=cabecalho(token))
        assert resposta.status_code == 200
        estado = resposta.json()
        if condicao(estado):
            return estado
        time.sleep(0.01)
    raise AssertionError("A partida não alcançou a fase esperada.")


def decidir(client, partida_id, token, visao, tipo, **campos):
    resposta = client.post(f"/partidas/{partida_id}/decisoes", json={
        "decisao_id": visao["decisao_pendente"]["id"],
        "tipo": tipo, **campos,
    }, headers=cabecalho(token))
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def fixar_cartas(partida_id, maos, moedas=None):
    estado = partidas[partida_id].estado
    for jogador in estado.jogadores:
        jogador.cartas = [Carta(personagem) for personagem in maos[jogador.nome]]
        if moedas and jogador.nome in moedas:
            jogador.moedas = moedas[jogador.nome]
    return estado


def evento(visao, tipo):
    encontrados = [e for e in visao["eventos"] if e["tipo"] == tipo]
    assert encontrados, f"Evento {tipo} não encontrado."
    return encontrados[-1]


def test_criar_turno_humano_e_acesso_observador():
    preparar()
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente()])
        pid = criada["partida_id"]
        token = criada["token_jogador"]
        observador = criada["token_observador"]
        assert token and observador and token != observador
        assert len(criada["estado"]["minhas_cartas"]) == 2
        opcoes = criada["estado"]["decisao_pendente"]["opcoes"]
        assert opcoes["acoes_com_alvo"] == ["EXTORQUIR"]
        assert set(opcoes["acoes_com_alvo"]) <= set(opcoes["acoes"])
        assert opcoes["alvos"] == ["j2"]

        publica = client.get(f"/partidas/{pid}", headers=cabecalho(observador)).json()
        assert "minhas_cartas" not in publica
        assert "decisao_pendente" not in publica
        assert publica["fase"] == "acao"
        assert publica["jogadores"][0]["influencias"] == 2

        decisao_id = criada["estado"]["decisao_pendente"]["id"]
        dados = {"decisao_id": decisao_id, "tipo": "acao", "acao": "RENDA"}
        assert client.post(f"/partidas/{pid}/decisoes", json=dados,
                           headers=cabecalho(observador)).status_code == 403
        assert client.post(f"/partidas/{pid}/decisoes", json=dados,
                           headers=cabecalho(token)).status_code == 200
        assert client.post(f"/partidas/{pid}/decisoes", json=dados,
                           headers=cabecalho(token)).status_code == 409
        final = esperar(client, pid, token, lambda e: e["fase"] == "acao" and
                       e["aguardando"] == "j1" and e["ultima_sequencia"] >= 4)
        assert final["jogadores"][0]["moedas"] == 3
        assert any(e["tipo"] == "turno_finalizado" for e in final["eventos"])
        assert [e["sequencia"] for e in final["eventos"]] == list(
            range(1, final["ultima_sequencia"] + 1)
        )


def test_websocket_observador_e_eventos_recuperaveis():
    preparar()
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente()])
        pid = criada["partida_id"]
        token = criada["token_jogador"]
        with client.websocket_connect(f"/partidas/{pid}/eventos") as ws:
            ws.send_json({"token": criada["token_observador"]})
            inicial = ws.receive_json()
            assert inicial["versao"] == criada["estado"]["versao"]
            assert "minhas_cartas" not in inicial
            client.post(f"/partidas/{pid}/decisoes", json={
                "decisao_id": criada["estado"]["decisao_pendente"]["id"],
                "tipo": "acao", "acao": "RENDA",
            }, headers=cabecalho(token)).raise_for_status()
            atualizada = ws.receive_json()
            assert atualizada["versao"] > inicial["versao"]
            assert atualizada["eventos"][0]["tipo"] == "acao_declarada"
            assert "minhas_cartas" not in atualizada
            esperar(client, pid, token, lambda e: e["fase"] == "acao"
                   and e["aguardando"] == "j1" and e["ultima_sequencia"] >= 4)

        recuperada = client.get(f"/partidas/{pid}", headers=cabecalho(
            criada["token_observador"])).json()
        assert recuperada["ultima_sequencia"] >= atualizada["ultima_sequencia"]
        assert "minhas_cartas" not in json.dumps(recuperada)
        assert client.get(f"/partidas/{pid}?desde={atualizada['ultima_sequencia']}",
                          headers=cabecalho(criada["token_observador"])).json()[
                              "eventos"] == [e for e in recuperada["eventos"]
                                             if e["sequencia"] > atualizada["ultima_sequencia"]]


def test_partida_so_agentes_termina_sem_bloquear_criacao():
    preparar()
    with TestClient(app) as client:
        criada = criar(client, [agente("A", "aleatorio"), agente("B", "aleatorio")])
        assert criada["token_jogador"] is None
        pid = criada["partida_id"]
        final = esperar(client, pid, criada["token_observador"],
                       lambda e: e["status"] == "finalizada", prazo=10)
        assert final["vencedor"] in ("j1", "j2")
        assert final["eventos"][-1]["tipo"] == "partida_finalizada"
        assert "minhas_cartas" not in final


def test_troca_so_mostra_opcoes_ao_dono():
    preparar()
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente()])
        pid = criada["partida_id"]
        token = criada["token_jogador"]
        resposta = client.post(f"/partidas/{pid}/decisoes", json={
            "decisao_id": criada["estado"]["decisao_pendente"]["id"],
            "tipo": "acao", "acao": "TROCAR",
        }, headers=cabecalho(token))
        assert resposta.status_code == 200
        privada = esperar(client, pid, token, lambda e: e["fase"] == "troca")
        assert len(privada["decisao_pendente"]["opcoes"]["cartas"]) == 4
        publica = client.get(f"/partidas/{pid}", headers=cabecalho(
            criada["token_observador"])).json()
        assert "decisao_pendente" not in publica
        assert "minhas_cartas" not in publica
        assert all("cartas" not in evento["dados"] for evento in publica["eventos"])
        assert client.post(f"/partidas/{pid}/decisoes", json={
            "decisao_id": privada["decisao_pendente"]["id"],
            "tipo": "troca", "indices": [0, 1],
        }, headers=cabecalho(token)).status_code == 200


def test_reacao_humana_em_turno_de_agente():
    preparar()
    with TestClient(app) as client:
        criada = criar(client, [agente("A", "imposto"), humano()])
        pid = criada["partida_id"]
        token = criada["token_jogador"]
        fase = esperar(client, pid, token, lambda e: e["fase"] == "reacao" and
                      e["aguardando"] == "j2")
        assert {r["tipo"] for r in fase["decisao_pendente"]["opcoes"]["reacoes"]} == {
            "PASSAR", "DESAFIO"
        }
        resposta = client.post(f"/partidas/{pid}/decisoes", json={
            "decisao_id": fase["decisao_pendente"]["id"],
            "tipo": "reacao", "reacao": "DESAFIO",
        }, headers=cabecalho(token))
        assert resposta.status_code == 200
        assert any(e["tipo"] == "desafio_resultado" for e in resposta.json()["eventos"])
        proxima = resposta.json()
        if proxima["fase"] == "carta_perdida" and proxima["aguardando"] == "j2":
            assert client.post(f"/partidas/{pid}/decisoes", json={
                "decisao_id": proxima["decisao_pendente"]["id"],
                "tipo": "carta_perdida", "indice": 0,
            }, headers=cabecalho(token)).status_code == 200


def test_decisoes_simultaneas_e_entrada_invalida():
    preparar()
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente()])
        pid = criada["partida_id"]
        token = criada["token_jogador"]
        did = criada["estado"]["decisao_pendente"]["id"]
        assert client.post(f"/partidas/{pid}/decisoes", json={
            "decisao_id": did, "tipo": "acao", "acao": "GOLPE", "alvo_id": "j2",
        }, headers=cabecalho(token)).status_code == 422
        dados = {"decisao_id": did, "tipo": "acao", "acao": "RENDA"}
        with ThreadPoolExecutor(max_workers=2) as pool:
            respostas = list(pool.map(lambda _: client.post(
                f"/partidas/{pid}/decisoes", json=dados, headers=cabecalho(token)
            ), range(2)))
        assert sorted(r.status_code for r in respostas) == [200, 409]


def test_quantidade_de_assentos():
    preparar()
    for quantidade in range(2, 7):
        with TestClient(app) as client:
            criada = criar(client, [humano()] + [agente(f"Bot{i}") for i in range(quantidade - 1)])
            assert len(criada["estado"]["jogadores"]) == quantidade


def test_rejeita_dois_humanos_e_agente_nao_registrado():
    preparar()
    with TestClient(app) as client:
        assert client.post("/partidas", json={"jogadores": [humano(), humano("B")]}
                           ).status_code == 422
        assert client.post("/partidas", json={"jogadores": [humano(), agente(tipo="desconhecido")]}
                           ).status_code == 422


def test_assassinato_bloqueado_sem_desafio():
    preparar()
    FABRICAS_AGENTES["condessa"] = lambda nome, rng: AgenteFixo(
        nome, reacao=Reacao(TipoReacao.BLOQUEIO, Personagem.CONDESSA))
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente(tipo="condessa")])
        pid, token = criada["partida_id"], criada["token_jogador"]
        fixar_cartas(pid, {"Ana": [Personagem.ASSASSINO, Personagem.CAPITAO],
                           "Bia": [Personagem.CONDESSA, Personagem.DUQUE]}, {"Ana": 3})
        decidir(client, pid, token, criada["estado"], "acao",
                acao="ASSASSINAR", alvo_id="j2")
        fase = esperar(client, pid, token, lambda e: e["fase"] == "reacao"
                       and e["aguardando"] == "j1" and e["bloqueio"] == "j2")
        final = decidir(client, pid, token, fase, "reacao", reacao="PASSAR")
        assert evento(final, "bloqueio_declarado")["dados"]["influencia"] == "CONDESSA"
        assert evento(final, "acao_resolvida")["dados"]["teve_efeito"] is False
        assert [j["influencias"] for j in final["jogadores"]] == [2, 2]
        assert final["jogador_da_vez"] == "j2" and final["acao_pendente"] is None


def test_assassinato_bloqueio_valido_desafiado():
    preparar()
    FABRICAS_AGENTES["condessa"] = lambda nome, rng: AgenteFixo(
        nome, reacao=Reacao(TipoReacao.BLOQUEIO, Personagem.CONDESSA))
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente(tipo="condessa")])
        pid, token = criada["partida_id"], criada["token_jogador"]
        fixar_cartas(pid, {"Ana": [Personagem.ASSASSINO, Personagem.CAPITAO],
                           "Bia": [Personagem.CONDESSA, Personagem.DUQUE]}, {"Ana": 3})
        decidir(client, pid, token, criada["estado"], "acao",
                acao="ASSASSINAR", alvo_id="j2")
        fase = esperar(client, pid, token, lambda e: e["fase"] == "reacao"
                       and e["aguardando"] == "j1" and e["bloqueio"] == "j2")
        perda = decidir(client, pid, token, fase, "reacao", reacao="DESAFIO")
        assert evento(perda, "desafio_resultado")["dados"]["sucesso"] is False
        assert perda["decisao_pendente"]["tipo"] == "carta_perdida"
        final = decidir(client, pid, token, perda, "carta_perdida", indice=0)
        assert evento(final, "influencia_perdida")["dados"] == {
            "jogador": "j1", "influencia": "ASSASSINO"}
        assert evento(final, "acao_resolvida")["dados"]["teve_efeito"] is False
        assert [j["influencias"] for j in final["jogadores"]] == [1, 2]
        assert final["jogador_da_vez"] == "j2"


def test_assassinato_bloqueio_falso_desafiado():
    preparar()
    trava = Event()
    FABRICAS_AGENTES["condessa_falsa"] = lambda nome, rng: AgenteFixo(
        nome, reacao=Reacao(TipoReacao.BLOQUEIO, Personagem.CONDESSA))
    FABRICAS_AGENTES["proximo_pausado"] = lambda nome, rng: AgenteFixo(nome, pausa_acao=trava)
    try:
        with TestClient(app) as client:
            criada = criar(client, [humano(), agente("Bia", "condessa_falsa"),
                                   agente("Caio", "proximo_pausado")])
            pid, token = criada["partida_id"], criada["token_jogador"]
            fixar_cartas(pid, {"Ana": [Personagem.ASSASSINO, Personagem.CAPITAO],
                               "Bia": [Personagem.DUQUE, Personagem.EMBAIXADOR],
                               "Caio": [Personagem.CONDESSA, Personagem.CAPITAO]},
                         {"Ana": 3})
            decidir(client, pid, token, criada["estado"], "acao",
                    acao="ASSASSINAR", alvo_id="j2")
            fase = esperar(client, pid, token, lambda e: e["fase"] == "reacao"
                           and e["aguardando"] == "j1" and e["bloqueio"] == "j2")
            decidir(client, pid, token, fase, "reacao", reacao="DESAFIO")
            final = esperar(client, pid, token, lambda e: e["jogador_da_vez"] == "j3"
                           and any(x["tipo"] == "turno_finalizado" for x in e["eventos"]))
            assert evento(final, "desafio_resultado")["dados"]["sucesso"] is True
            assert evento(final, "acao_resolvida")["dados"]["teve_efeito"] is True
            perdas = [e["dados"] for e in final["eventos"] if e["tipo"] == "influencia_perdida"]
            assert perdas == [{"jogador": "j2", "influencia": "DUQUE"},
                             {"jogador": "j2", "influencia": "EMBAIXADOR"}]
            assert [j["influencias"] for j in final["jogadores"]] == [2, 0, 2]
            assert final["jogador_da_vez"] == "j3"
    finally:
        trava.set()


def test_desafio_de_acao_bem_sucedido_e_equivalencia():
    preparar()
    desafio = Reacao(TipoReacao.DESAFIO)
    FABRICAS_AGENTES["desafiador"] = lambda nome, rng: AgenteFixo(nome, reacao=desafio)
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente(tipo="desafiador")])
        pid, token = criada["partida_id"], criada["token_jogador"]
        estado = fixar_cartas(pid, {
            "Ana": [Personagem.ASSASSINO, Personagem.CAPITAO],
            "Bia": [Personagem.DUQUE, Personagem.EMBAIXADOR],
        })
        referencia = deepcopy(estado)
        jogar_turno(referencia, {
            "Ana": AgenteFixo("Ana", Acao.IMPOSTO, visao_restrita=False),
            "Bia": AgenteFixo("Bia", reacao=desafio, visao_restrita=False),
        })
        decidir(client, pid, token, criada["estado"], "acao", acao="IMPOSTO")
        perda = esperar(client, pid, token, lambda e: e["fase"] == "carta_perdida"
                        and e["aguardando"] == "j1")
        assert evento(perda, "desafio_resultado")["dados"]["sucesso"] is True
        final = decidir(client, pid, token, perda, "carta_perdida", indice=0)
        assert evento(final, "influencia_perdida")["dados"] == {
            "jogador": "j1", "influencia": "ASSASSINO"}
        assert evento(final, "acao_resolvida")["dados"]["teve_efeito"] is False
        assert [j["moedas"] for j in final["jogadores"]] == [2, 2]
        assert [j["influencias"] for j in final["jogadores"]] == [1, 2]
        assert final["jogador_da_vez"] == "j2" and final["acao_pendente"] is None
        assert [j["moedas"] for j in final["jogadores"]] == [j.moedas for j in referencia.jogadores]
        assert [j["influencias"] for j in final["jogadores"]] == [
            len(j.cartas) for j in referencia.jogadores]
        assert [j["vivo"] for j in final["jogadores"]] == [
            j.esta_vivo for j in referencia.jogadores]
        assert final["jogador_da_vez"] == f"j{referencia.turno_atual + 1}"
        assert referencia.acao_pendente is None


def test_desafio_de_acao_malsucedido():
    preparar()
    trava = Event()
    FABRICAS_AGENTES["desafiador_pausado"] = lambda nome, rng: AgenteFixo(
        nome, reacao=Reacao(TipoReacao.DESAFIO), pausa_acao=trava)
    try:
        with TestClient(app) as client:
            criada = criar(client, [humano(), agente(tipo="desafiador_pausado")])
            pid, token = criada["partida_id"], criada["token_jogador"]
            fixar_cartas(pid, {"Ana": [Personagem.DUQUE, Personagem.CONDESSA],
                               "Bia": [Personagem.ASSASSINO, Personagem.CAPITAO]})
            decidir(client, pid, token, criada["estado"], "acao", acao="IMPOSTO")
            final = esperar(client, pid, token, lambda e: e["jogador_da_vez"] == "j2"
                           and any(x["tipo"] == "turno_finalizado" for x in e["eventos"]))
            assert evento(final, "desafio_resultado")["dados"]["sucesso"] is False
            assert evento(final, "influencia_perdida")["dados"] == {
                "jogador": "j2", "influencia": "ASSASSINO"}
            assert evento(final, "acao_resolvida")["dados"]["teve_efeito"] is True
            assert [j["moedas"] for j in final["jogadores"]] == [5, 2]
            assert [j["influencias"] for j in final["jogadores"]] == [2, 1]
            assert final["jogador_da_vez"] == "j2" and final["acao_pendente"] is None
    finally:
        trava.set()


def test_reconexao_websocket():
    preparar()
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente()])
        pid, token = criada["partida_id"], criada["token_jogador"]
        observador = criada["token_observador"]
        with client.websocket_connect(f"/partidas/{pid}/eventos") as primeira:
            primeira.send_json({"token": observador})
            inicial = primeira.receive_json()
            assert inicial["eventos"] == [] and "minhas_cartas" not in inicial
            decidir(client, pid, token, criada["estado"], "acao", acao="RENDA")
            atualizacao = primeira.receive_json()
            assert atualizacao["versao"] > inicial["versao"]
            assert atualizacao["eventos"]
            esperar(client, pid, token, lambda e: e["fase"] == "acao"
                   and e["aguardando"] == "j1" and e["ultima_sequencia"] >= 4)
        with client.websocket_connect(f"/partidas/{pid}/eventos") as segunda:
            segunda.send_json({"token": observador})
            recuperado = segunda.receive_json()
            assert recuperado["versao"] >= atualizacao["versao"]
            assert recuperado["ultima_sequencia"] >= atualizacao["ultima_sequencia"]
            assert [e["sequencia"] for e in recuperado["eventos"]] == list(
                range(1, recuperado["ultima_sequencia"] + 1))
            assert any(e["tipo"] == "acao_declarada" for e in recuperado["eventos"])
            assert "minhas_cartas" not in recuperado
            assert "decisao_pendente" not in recuperado


def test_visao_agente_durante_reacoes():
    preparar()
    visoes = []

    class AgenteObservaReacao(AgenteFixo):
        def reagir(self, estado):
            visoes.append((self.nome, estado))
            return self.reacao

    FABRICAS_AGENTES["capitao"] = lambda nome, rng: AgenteObservaReacao(
        nome, reacao=Reacao(TipoReacao.BLOQUEIO, Personagem.CAPITAO))
    FABRICAS_AGENTES["observa_reacao"] = lambda nome, rng: AgenteObservaReacao(nome)
    with TestClient(app) as client:
        criada = criar(client, [humano(), agente(tipo="capitao"),
                               agente("Caio", "observa_reacao")])
        pid, token = criada["partida_id"], criada["token_jogador"]
        decidir(client, pid, token, criada["estado"], "acao", acao="EXTORQUIR", alvo_id="j2")
        janela = esperar(client, pid, token, lambda e: e["bloqueio"] == "j2"
                         and e["aguardando"] == "j1")
        decidir(client, pid, token, janela, "reacao", reacao="PASSAR")
        final = esperar(client, pid, token, lambda e: e["fase"] == "acao"
                        and e["aguardando"] == "j1" and e["ultima_sequencia"] > 0)
        resolucao = next(e for e in final["eventos"] if e["tipo"] == "acao_resolvida")
        assert resolucao["dados"]["teve_efeito"] is False

    assert [nome for nome, _ in visoes] == ["Bia", "Caio"]
    for nome, visao in visoes:
        assert visao.acao_pendente is Acao.EXTORQUIR
        assert visao.autor_acao.nome == "Ana" and visao.alvo_acao.nome == "Bia"
        assert visao.autor_acao.cartas is None
        assert all((j.cartas is not None) == (j.nome == nome) for j in visao.jogadores)
        assert not hasattr(visao, "baralho") and not hasattr(visao, "rng")
        assert visao.desafio is None and visao.sucesso_desafio is None
    antes, depois = [visao for _, visao in visoes]
    assert antes.bloqueio is None and antes.influencia_declarada_bloqueio is None
    assert depois.bloqueio is depois.alvo_acao and depois.bloqueio.cartas is None
    assert depois.influencia_declarada_bloqueio is Personagem.CAPITAO


def test_seed_reproduz_partida_automatica():
    preparar()
    assentos = [agente(nome, "aleatorio") for nome in ("Ana", "Bia", "Caio")]
    with TestClient(app) as client:
        criadas = [criar(client, assentos, seed=seed) for seed in (0, 1, 0)]
        finais = [esperar(client, p["partida_id"], p["token_observador"],
                          lambda e: e["status"] != "em_andamento") for p in criadas]

    assert all(visao["status"] == "finalizada" for visao in finais)
    assert finais[0]["eventos"] == finais[2]["eventos"]
    assert finais[0]["jogadores"] == finais[2]["jogadores"]
    assert finais[0]["vencedor"] == finais[2]["vencedor"]
    assert finais[0]["eventos"] != finais[1]["eventos"]
    assert finais[0]["partida_id"] != finais[2]["partida_id"]
    assert criadas[0]["token_observador"] != criadas[2]["token_observador"]
    assert all("seed" not in p and "seed" not in p["estado"] for p in criadas)


def test_falha_de_agente_registra_traceback():
    preparar()

    class AgenteComFalha(AgenteFixo):
        def escolher_acao(self, estado):
            raise RuntimeError("detalhe interno da falha")

    FABRICAS_AGENTES["falha"] = lambda nome, rng: AgenteComFalha(nome)
    with patch.object(logger, "handle") as registrar, TestClient(app) as client:
        criada = criar(client, [agente("A", "falha"), humano()])
        final = esperar(client, criada["partida_id"], criada["token_jogador"],
                        lambda e: e["status"] == "erro")

    registrar.assert_called_once()
    registro = registrar.call_args.args[0]
    assert registro.exc_info[0] is RuntimeError and registro.exc_info[2] is not None
    assert evento(final, "partida_interrompida")["dados"] == {}
    assert final["decisao_pendente"] is None
    assert "detalhe interno da falha" not in json.dumps(final)


def test_intervalo_de_observacao_separa_turnos():
    preparar()
    with TestClient(app) as client:
        inicio = time.monotonic()
        criada = criar(client, [agente("Ana"), agente("Bia")], intervalo_turno=1)
        pid, token = criada["partida_id"], criada["token_observador"]
        assert criada["token_jogador"] is None
        assert criada["estado"]["intervalo_turno"] == 1 and not criada["estado"]["eventos"]
        assert "minhas_cartas" not in criada["estado"] and "decisao_pendente" not in criada["estado"]
        assert client.post(f"/partidas/{pid}/decisoes", headers=cabecalho(token), json={
            "decisao_id": "d1", "tipo": "acao", "acao": "RENDA",
        }).status_code == 403

        def dois_turnos(visao):
            return sum(e["tipo"] == "turno_finalizado" for e in visao["eventos"]) >= 2

        visao = esperar(client, pid, token, dois_turnos)
        assert time.monotonic() - inicio >= 2
        turnos = [e for e in visao["eventos"] if e["tipo"] == "turno_finalizado"]
        assert [e["dados"]["jogador"] for e in turnos[:2]] == ["j1", "j2"]


def test_rejeita_intervalo_invalido_ou_partida_com_humano():
    preparar()
    with TestClient(app) as client:
        for intervalo in (-1, 61, 1.5):
            assert client.post("/partidas", json={
                "jogadores": [agente("Ana"), agente("Bia")], "intervalo_turno": intervalo,
            }).status_code == 422
        assert client.post("/partidas", json={
            "jogadores": [humano(), agente()], "intervalo_turno": 1,
        }).status_code == 422


if __name__ == "__main__":
    casos = [
        ("criação, turno humano e observador", test_criar_turno_humano_e_acesso_observador),
        ("WebSocket e recuperação de eventos", test_websocket_observador_e_eventos_recuperaveis),
        ("partida exclusiva entre agentes", test_partida_so_agentes_termina_sem_bloquear_criacao),
        ("privacidade na troca", test_troca_so_mostra_opcoes_ao_dono),
        ("reação humana", test_reacao_humana_em_turno_de_agente),
        ("decisões simultâneas e inválidas", test_decisoes_simultaneas_e_entrada_invalida),
        ("quantidade de assentos", test_quantidade_de_assentos),
        ("configurações recusadas", test_rejeita_dois_humanos_e_agente_nao_registrado),
        ("assassinato bloqueado", test_assassinato_bloqueado_sem_desafio),
        ("bloqueio verdadeiro desafiado", test_assassinato_bloqueio_valido_desafiado),
        ("bloqueio falso desafiado", test_assassinato_bloqueio_falso_desafiado),
        ("desafio bem-sucedido e equivalência", test_desafio_de_acao_bem_sucedido_e_equivalencia),
        ("desafio malsucedido", test_desafio_de_acao_malsucedido),
        ("reconexão WebSocket", test_reconexao_websocket),
        ("visão do agente durante reações", test_visao_agente_durante_reacoes),
        ("seed reproduz partida automática", test_seed_reproduz_partida_automatica),
        ("falha de agente registra traceback", test_falha_de_agente_registra_traceback),
        ("intervalo separa os turnos observados", test_intervalo_de_observacao_separa_turnos),
        ("intervalos inválidos são recusados", test_rejeita_intervalo_invalido_ou_partida_com_humano),
    ]
    for numero, (descricao, caso) in enumerate(casos, 1):
        caso()
        print(f"Teste API {numero}: {descricao} OK")
    print("\nTODOS OS TESTES DA API PASSARAM!")
