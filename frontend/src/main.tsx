import { StrictMode, useState } from 'react'
import { createRoot } from 'react-dom/client'
import type { Atualizacao, PartidaCriada } from './api/contratos'
import { Carta } from './components/Carta'
import { ConsultaRegras } from './components/ConsultaRegras'
import { CriarPartida } from './components/CriarPartida'
import { Historico, Mesa, Moedas } from './components/Mesa'
import { PainelDecisao } from './components/PainelDecisao'
import { bloqueioAtual, descreverDeclaracao, nomeAssento, personagens } from './partida/apresentacao'
import { usePartida } from './partida/usePartida'
import './estilos.css'

function Jogo({ inicial, token, sair }: { inicial: Atualizacao; token: string; sair: () => void }) {
  const { estado, eventos, conexao, erro, habilitada, enviando, perdida, decidir, tentarNovamente } =
    usePartida(inicial, token)
  const privado = 'meu_assento' in estado ? estado : null
  const pedido = privado?.decisao_pendente
  const jogador = estado.jogadores.find((item) => item.id === privado?.meu_assento)
  const terminou = estado.status !== 'em_andamento'
  const conexaoInstavel = conexao === 'reconectando' || conexao === 'desconectado'
  const nome = (id: string | null) => nomeAssento(estado.jogadores, id)
  const declaracao = pedido?.tipo === 'reacao' && estado.acao_pendente
    ? descreverDeclaracao(estado.acao_pendente, nome(estado.jogador_da_vez), estado.alvo ? nome(estado.alvo) : undefined)
    : undefined
  const influenciaBloqueio = bloqueioAtual(estado, eventos)
  const bloqueio = declaracao && estado.bloqueio
    ? `${nome(estado.bloqueio)} declarou um bloqueio${influenciaBloqueio ? `, alegando ter ${personagens[influenciaBloqueio].nome}` : ''}.`
    : undefined
  const resultado = estado.status === 'erro' ? 'Partida interrompida'
    : !estado.vencedor ? 'Partida encerrada sem vencedor'
    : estado.vencedor === privado?.meu_assento ? 'Você venceu!' : `${nomeAssento(estado.jogadores, estado.vencedor)} venceu.`

  return (
    <main className="jogo">
      <header className="jogo-topo">
        <h1>Coup <span>com IA</span></h1>
        <ConsultaRegras />
      </header>
      <div className="jogo-grade">
        <div className="jogo-principal">
          <Mesa estado={estado} eventos={eventos} meuAssento={privado?.meu_assento} />
          <div className={privado ? 'jogo-controles' : undefined}>
            {privado && <section className="mao" aria-label="Suas cartas e moedas">
              <div className="mao-topo"><h2>Sua mão</h2><Moedas valor={jogador?.moedas ?? 0} /></div>
              <div className="lista-cartas">
                {privado.minhas_cartas.map((carta, i) => <Carta key={`mao-${i}`} personagem={carta} />)}
                {jogador?.cartas_reveladas.map((carta, i) => <Carta key={`perda-${i}`} personagem={carta} revelada />)}
              </div>
            </section>}
            <div className="jogo-decisao">
              {erro && <p className="mensagem-erro" role="alert">{erro}</p>}
              {!terminou && !perdida && conexaoInstavel && <div className="aviso-conexao">
                <p role="status">{conexao === 'desconectado' ? 'Sem conexão.' : 'Reconectando…'} {privado ? 'As decisões voltam após a conexão.' : 'As jogadas serão recuperadas após a conexão.'}</p>
                <button className="botao botao-sutil" onClick={tentarNovamente}>Tentar reconectar</button>
              </div>}
              {terminou || perdida ? (
                <section className="resultado" aria-live="polite">
                  <h2>{perdida ? 'Sessão indisponível' : resultado}</h2>
                  <button className="botao botao-primario" onClick={sair}>Nova partida</button>
                </section>
              ) : pedido ? (
                <PainelDecisao key={pedido.id} pedido={pedido}
                  jogadores={estado.jogadores} declaracao={declaracao} bloqueio={bloqueio} habilitada={habilitada} enviando={enviando}
                  decidir={(decisao) => { void decidir(decisao) }} />
              ) : privado ? <p className="espera">{jogador?.vivo ? 'Aguardando a próxima decisão.' : 'Você foi eliminado. Acompanhe o restante da partida.'}</p>
                : <div className="observacao-controles">
                  <p className="espera">Observação ao vivo{estado.intervalo_turno && ` · ${estado.intervalo_turno} s entre turnos`}</p>
                  <button className="botao botao-sutil" onClick={sair}>Sair da observação</button>
                </div>}
            </div>
          </div>
        </div>
        <Historico eventos={eventos} jogadores={estado.jogadores} ultimaSequencia={estado.ultima_sequencia} />
      </div>
    </main>
  )
}

function App() {
  const [partida, setPartida] = useState<{ inicial: Atualizacao; token: string } | null>(null)

  function entrar({ estado, token_jogador, token_observador }: PartidaCriada) {
    setPartida({ inicial: estado, token: token_jogador ?? token_observador })
  }

  return partida ? <Jogo key={partida.inicial.partida_id} {...partida} sair={() => setPartida(null)} />
    : <CriarPartida entrar={entrar} />
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
