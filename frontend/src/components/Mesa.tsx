import { CircleDot, CircleMinus, Coins, Eye, Flag, History, Repeat2, Shield, Swords } from 'lucide-react'
import type { Assento, EstadoPublico, Evento } from '../api/contratos'
import { bloqueioAtual, descreverDeclaracao, nomeAssento, nomesAcoes, personagens } from '../partida/apresentacao'
import { formatarHistorico, type CategoriaEvento } from '../partida/historico'
import { Carta } from './Carta'

export function Moedas({ valor }: { valor: number }) {
  return <span className="moedas" aria-label={`${valor} ${valor === 1 ? 'moeda' : 'moedas'}`}><span aria-hidden="true">◉</span> {valor}</span>
}

function Adversario({ jogador, naVez }: { jogador: Assento; naVez: boolean }) {
  return (
    <section className={`assento${naVez ? ' assento-atual' : ''}`} aria-label={`Adversário ${jogador.nome}`}>
      <div className="assento-topo">
        <h3>{jogador.nome}</h3>
        <Moedas valor={jogador.moedas} />
      </div>
      <p className="assento-status">{!jogador.vivo ? 'Eliminado' : naVez ? 'Jogando agora' : `${jogador.influencias} ${jogador.influencias === 1 ? 'influência' : 'influências'}`}</p>
      <div className="assento-cartas">
        {Array.from({ length: jogador.influencias }, (_, i) => <Carta key={`oculta-${i}`} />)}
        {jogador.cartas_reveladas.map((carta, i) => <Carta key={`revelada-${i}`} personagem={carta} revelada />)}
      </div>
    </section>
  )
}

export function Mesa({ estado, eventos, meuAssento }: {
  estado: EstadoPublico; eventos: Evento[]; meuAssento?: string
}) {
  const nome = (id: string | null) => nomeAssento(estado.jogadores, id)
  const influenciaBloqueio = bloqueioAtual(estado, eventos)
  const suaAcao = estado.fase === 'acao' && estado.jogador_da_vez === meuAssento
  const suaReacao = estado.fase === 'reacao' && estado.aguardando === meuAssento
  const ultimaAcao = meuAssento === undefined && estado.fase === 'acao'
    ? eventos.findLast((evento) => evento.tipo === 'acao_resolvida') : undefined

  return (
    <section className="mesa" aria-label="Mesa de jogo">
      <div className="mesa-assentos">
        {estado.jogadores.filter((jogador) => jogador.id !== meuAssento).map((jogador) => (
          <Adversario key={jogador.id} jogador={jogador} naVez={estado.status === 'em_andamento'
            && jogador.id === estado.jogador_da_vez} />
        ))}
      </div>
      <div className="mesa-centro" aria-live="polite">
        {estado.status === 'em_andamento' ? (
          <>
            {!suaAcao && <p className="rotulo">{estado.jogador_da_vez === meuAssento ? 'Seu turno' : `Turno de ${nome(estado.jogador_da_vez)}`}</p>}
            {estado.acao_pendente ? (
              <>
                <h2>{nomesAcoes[estado.acao_pendente]}</h2>
                {!suaReacao && <p>{descreverDeclaracao(estado.acao_pendente, nome(estado.jogador_da_vez), estado.alvo ? nome(estado.alvo) : undefined)}</p>}
                {estado.bloqueio && !suaReacao && <p className="mesa-reacao">Bloqueio de {nome(estado.bloqueio)}{influenciaBloqueio && ` com ${personagens[influenciaBloqueio].nome} declarado`}</p>}
                {estado.desafio && <p className="mesa-reacao">Desafio de {nome(estado.desafio)}</p>}
              </>
            ) : ultimaAcao?.tipo === 'acao_resolvida' ? <>
              <h2>{nomesAcoes[ultimaAcao.dados.acao]}</h2>
              <p>Última jogada de {nome(ultimaAcao.dados.jogador)}{ultimaAcao.dados.teve_efeito ? '.' : ' ficou sem efeito.'}</p>
            </> : <h2>{suaAcao ? 'Seu turno' : estado.fase === 'troca' ? 'Troca de cartas' : 'Escolha de ação'}</h2>}
            {estado.aguardando && estado.aguardando !== meuAssento && <p>Aguardando {nome(estado.aguardando)}.</p>}
          </>
        ) : <h2>{estado.status === 'erro' ? 'Partida interrompida' : 'Fim da partida'}</h2>}
      </div>
    </section>
  )
}

const iconesHistorico = {
  acao: CircleDot, moedas: Coins, desafio: Swords, bloqueio: Shield, revelacao: Eye,
  eliminacao: CircleMinus, troca: Repeat2, resultado: Flag, andamento: History,
} satisfies Record<CategoriaEvento, typeof CircleDot>

export function Historico({ eventos, jogadores, ultimaSequencia }: {
  eventos: Evento[]; jogadores: Assento[]; ultimaSequencia: number
}) {
  const linhas = formatarHistorico(eventos, jogadores, ultimaSequencia).reverse()
  return (
    <aside className="historico" aria-labelledby="titulo-historico">
      <h2 id="titulo-historico">Histórico</h2>
      {linhas.length === 0 ? <p>As jogadas aparecem aqui.</p> : (
        <ol aria-label="Eventos da partida" tabIndex={0}>
          {linhas.map(({ sequencia, texto, categoria }) => {
            const Icone = iconesHistorico[categoria]
            return <li className={`evento-${categoria}`} key={sequencia} data-sequencia={sequencia}>
              <span className="evento-icone"><Icone aria-hidden="true" /></span><p>{texto}</p>
            </li>
          })}
        </ol>
      )}
    </aside>
  )
}
