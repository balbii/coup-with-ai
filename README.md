# coup-with-ai

Implementação do jogo de cartas Coup com agentes de IA. O motor é Python puro; a API web usa FastAPI.

As regras seguidas são as de [chickencoup.com](https://chickencoup.com), com uma decisão da casa: desafio e bloqueio são respostas mutuamente exclusivas a uma ação. Se alguém desafia, a janela de bloqueio fecha, mesmo quando o desafio falha.

## Estrutura

```
jogo/
  componentes.py   personagens, ações, cartas, jogadores e as tabelas de regra
  estado.py        EstadoDoJogo: toda a regra do jogo vive aqui
  agentes.py       interface Agente e o AgenteAleatorio
  partida.py       o ciclo de jogo: turnos, reações e fim de partida
main.py            roda uma partida automática do início ao fim
tests/test.py      suíte de testes do motor
api/               API HTTP/WebSocket e coordenação das partidas
tests/test_api.py  testes de integração da API
frontend/          interface web em React
```

A regra fica inteira dentro de `estado.py`. O loop em `partida.py` não conhece regra nenhuma: ele pergunta ao estado o que é legal, pergunta ao agente o que fazer, e devolve a escolha ao estado. O agente só lê o estado, nunca o modifica. É essa separação que vai permitir trocar o `AgenteAleatorio` por um agente de IA sem tocar no loop.

## Como rodar

```bash
python -m tests.test      # a suíte de testes do motor
python main.py            # uma partida inteira, do começo ao fim

python -m tests.test_api
```

## API do backend

Instale as dependências e inicie o servidor com um único processo:

```bash
python -m pip install -r requirements.txt
python -m uvicorn api.app:app --reload
```

A documentação interativa fica em `http://127.0.0.1:8000/docs`. Para criar uma partida com um humano e um agente aleatório:

```bash
curl -X POST http://127.0.0.1:8000/partidas \
  -H "Content-Type: application/json" \
  -d '{"jogadores":[{"nome":"Ana","controlador":"humano"},{"nome":"Bia","controlador":"agente","agente_id":"aleatorio"}]}'
```

A resposta traz `partida_id`, `token_jogador`, `token_observador` e `estado`. No estado do jogador, `decisao_pendente.id` identifica a escolha atual. Substitua os valores abaixo pelos recebidos na criação:

```bash
curl -X POST http://127.0.0.1:8000/partidas/PARTIDA_ID/decisoes \
  -H "Authorization: Bearer TOKEN_JOGADOR" \
  -H "Content-Type: application/json" \
  -d '{"decisao_id":"d1","tipo":"acao","acao":"RENDA"}'

curl http://127.0.0.1:8000/partidas/PARTIDA_ID \
  -H "Authorization: Bearer TOKEN_OBSERVADOR"
```

As decisões aceitas são `acao` (`acao`, `alvo_id` quando necessário), `reacao` (`PASSAR`, `DESAFIO` ou `BLOQUEIO` com `influencia`), `carta_perdida` (`indice`) e `troca` (`indices`). Use sempre o `decisao_pendente.id` mais recente. O observador só consulta o estado público; seu token não autoriza decisões. Para uma partida apenas entre agentes, crie de dois a seis assentos com `controlador: "agente"`, sem assento humano.

O `POST /partidas` também aceita `seed` como inteiro opcional no mesmo nível de `jogadores`. Com a mesma versão do código, a mesma seed, os mesmos assentos na mesma ordem e as mesmas decisões humanas (se houver), o motor e o agente `aleatorio` reproduzem a partida. Cada agente usa um gerador próprio derivado da seed. IDs e tokens continuam independentes da seed. Use esse campo para testes e simulações controladas, pois quem conhece a seed pode reconstruir a distribuição inicial de cartas. O estado e os eventos da API omitem a seed.

### Atualizações pelo WebSocket

1. Abra `ws://127.0.0.1:8000/partidas/PARTIDA_ID/eventos` e envie `{"token":"TOKEN"}` assim que a conexão abrir. Use o token de jogador para receber suas opções privadas e o de observador para acompanhar o estado público. Envie decisões humanas pelo `POST`, como no exemplo acima.
2. A primeira mensagem contém o estado atual e o histórico acumulado. Cada mensagem seguinte contém o estado atual e os eventos posteriores ao último envio dessa conexão. Use `versao` para saber qual estado é mais recente e `eventos[].sequencia` para processar os eventos em ordem. Guarde a última sequência processada por partida.
3. Ao reconectar, autentique novamente e ignore os eventos cuja `sequencia` já foi processada, pois a primeira mensagem traz o histórico desde o início. Para buscar somente os eventos que faltam via HTTP, use `GET /partidas/PARTIDA_ID?desde=N` com o token e a última sequência processada em `N`. O campo `ultima_sequencia` indica até onde vai o histórico daquele estado.
4. Partidas entre agentes começam assim que são criadas e podem terminar antes da conexão. Use `token_observador` e leia todos os eventos de cada mensagem, pois várias jogadas podem chegar juntas em um único estado. Confira `status` para identificar quando a partida terminou ou foi interrompida.

As partidas e eventos ficam em memória e exigem um único processo do servidor. Não há persistência nem retomada após reinício. O registro aceita `aleatorio`, `logico` e `heuristico`. A interface `Agente` ainda não tipa uma visão observável, recebe objetos mutáveis e o histórico do motor é texto livre. A API usa cópias observáveis e eventos estruturados sem alterar essa interface.

## Jogar no navegador

Inicie a API conforme a seção anterior. Em outro terminal, com Node.js 20.19+ ou 22.12+, execute na raiz do projeto:

```bash
cd frontend
npm i
npm run dev
```

Abra o jogo em `http://127.0.0.1:5173`. Ao adicionar adversários heurísticos, você pode escolher um perfil ou ajustar os quatro pesos. Com mais de um heurístico, configure todos de uma vez ou escolha um perfil e pesos por adversário.

Para acompanhar uma partida automática, selecione `Observar agentes`, escolha de 2 a 6 agentes e ajuste o intervalo entre turnos.

## tests/test.py

A suíte é um script de asserts executados no nível do módulo, sem framework. Rodar o arquivo é rodar os testes.

Cada caso imprime uma linha quando passa, e o script termina em `TODOS OS TESTES PASSARAM!`. Como são asserts diretos, **a primeira falha derruba o script ali mesmo**: você vê o traceback apontando a linha exata, e o último `OK` impresso te diz em que ponto a suíte parou. Os casos não são isolados entre si e não dá para rodar um só.

Os blocos, na ordem do arquivo:

| Casos | O que cobrem |
|---|---|
| 1 a 11 | cada ação altera o estado corretamente e ações inválidas são recusadas |
| 12 a 18 | jogador, descarte, avanço de turno e identificação do vencedor |
| 19 a 26 | desafios e bloqueios, inclusive desafio de bloqueio |
| 27 a 30 | estados travados que já foram bugs, e isolamento do gerador aleatório |
| 31 a 36 | consultas de legalidade do estado |
| 38 e 39 | o agente aleatório só escolhe opções legais |
| 40 a 46 | o ciclo de um turno conduzido pelo loop |
| 47 a 49 | partidas completas de 2 a 6 jogadores |

Dois casos merecem atenção porque protegem contra erros difíceis de notar. O **32** declara toda ação possível em várias situações de moedas e exige que `acoes_disponiveis()` e `declarar_acao()` concordem sempre, o que impede as duas camadas de divergirem com o tempo. O **30** joga uma partida inteira de interferência no meio de outra e exige que o histórico saia idêntico, o que garante que uma partida não mexe no acaso da outra.

Ao adicionar um caso novo, siga o padrão do arquivo: um comentário numerado explicando o cenário, o setup, os asserts, e um `print` de confirmação no final. Para testar que algo é recusado, use o helper `verificar_erro`, que exige um `ValueError`.

## A seed no main.py

No topo do `main.py` existem duas constantes:

```python
SEED = 42

NOMES = [
    "Gabriel",
    "Ana",
    "Pedro",
    "Marina"
]
```

`NOMES` aceita de 2 a 6 jogadores. `SEED` controla **todo** o acaso da partida: o embaralhamento inicial, as cartas compradas em desafios e trocas, e cada decisão dos agentes aleatórios.

Cada partida tem o seu próprio gerador, um `random.Random(seed)` guardado em `estado.rng`. Isso tem duas consequências práticas:

- **A mesma seed reproduz a partida inteira, jogada por jogada.** Se você vir um comportamento estranho, anote a seed e a cena volta exatamente igual quantas vezes você quiser. É a principal ferramenta de depuração do projeto.
- **Uma partida não interfere na outra.** Criar ou jogar outra partida no meio não desloca o acaso da primeira, o que importa quando o backend estiver servindo várias partidas ao mesmo tempo.

`SEED = None` dá uma partida diferente a cada execução, sem reprodutibilidade.

Para partidas mais movimentadas, aumente a disposição dos agentes de reagir:

```python
agentes = agentes_aleatorios(jogo, chance_de_reagir=0.6)
```

O padrão é `0.25`. Com `0.6` aparecem desafios e bloqueios em quase todo turno, o que é útil para exercitar esses caminhos do motor.
