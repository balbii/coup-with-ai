from fastapi.testclient import TestClient
from api.app import app, partidas


def test_torneio():
    with TestClient(app) as client:
        antes = set(partidas)
        payload = {"agentes": ["aleatorio", "aleatorio"], "partidas": 20, "seed": 42}
        r = client.post("/torneios", json=payload)
        assert r.status_code == 200, r.text
        dados = r.json()
        assert sum(a["vitorias"] for a in dados["resultados"]) + dados["sem_vencedor"] == 20
        assert len(dados["resultados"]) == 2
        assert set(partidas) == antes
        assert client.post("/torneios", json=payload).json()["resultados"] == dados["resultados"]
        assert "aleatorio" in client.get("/torneios/agentes").json()["agentes"]
        assert client.post("/torneios", json={"partidas": 0}).status_code == 422
        assert client.post("/torneios", json={"agentes": ["aleatorio", "inexistente"]}).status_code == 422


def test_torneio_logico_e_limite():
    with TestClient(app) as client:
        assert {'aleatorio', 'logico'} <= set(client.get('/torneios/agentes').json()['agentes'])
        r = client.post('/torneios', json={'agentes':['logico','aleatorio'], 'partidas':10,'seed':42})
        assert r.status_code == 200, r.text
        d = r.json()
        assert sum(a['vitorias'] for a in d['resultados']) + d['sem_vencedor'] == 10
        r = client.post('/torneios', json={'partidas':10,'max_turnos':1})
        assert r.status_code == 200, r.text
        assert r.json()['sem_vencedor'] == 10
