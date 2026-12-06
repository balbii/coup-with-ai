import { Check, Minus, Shield, Swords } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { Acao, Assento, Pedido, Personagem, RespostaDecisao } from '../api/contratos'
import { nomeAssento, nomesAcoes, personagens } from '../partida/apresentacao'
import { Carta } from './Carta'

const titulos: Record<Pedido['tipo'], string> = {
  acao: 'Escolha uma ação', reacao: 'Reagir à ação',
  carta_perdida: 'Influência para perder', troca: 'Cartas para manter',
}

export function PainelDecisao({ pedido, habilitada, enviando, jogadores, declaracao, bloqueio, decidir }: {
  pedido: Pedido; habilitada: boolean; enviando: boolean; jogadores: Assento[]
  declaracao?: string; bloqueio?: string
  decidir: (resposta: RespostaDecisao) => void
}) {
  const titulo = useRef<HTMLHeadingElement>(null)
  const [acao, escolherAcao] = useState<Acao | null>(null)
  const [indices, selecionar] = useState<number[]>([])
  const cartas = pedido.tipo === 'troca' || pedido.tipo === 'carta_perdida' ? pedido.opcoes.cartas : null
  const quantidade = pedido.tipo === 'troca' ? pedido.opcoes.quantidade : 1

  useEffect(() => { titulo.current?.focus({ preventScroll: true }) }, [pedido.id, acao])

  function marcar(indice: number) {
    selecionar((atual) => atual.includes(indice) ? atual.filter((i) => i !== indice)
      : quantidade === 1 ? [indice] : atual.length < quantidade ? [...atual, indice] : atual)
  }

  function botaoCarta(personagem: Personagem, i: number) {
    const marcada = indices.includes(i)
    return (
      <button key={i} type="button" className={`escolha-carta${marcada ? ' escolhida' : ''}`}
        aria-label={`${personagens[personagem].nome}, carta ${i + 1}`} aria-pressed={marcada}
        disabled={!habilitada || (quantidade > 1 && !marcada && indices.length === quantidade)}
        onClick={() => marcar(i)}>
        <Carta personagem={personagem} />
        {marcada && <span className="carta-check"><Check aria-hidden="true" /></span>}
      </button>
    )
  }

  return (
    <section className="painel-decisao" aria-labelledby="titulo-decisao" data-decisao={pedido.tipo}>
      <h2 id="titulo-decisao" ref={titulo} tabIndex={-1}>{acao ? `Alvo de ${nomesAcoes[acao]}` : bloqueio ? 'Reagir ao bloqueio' : titulos[pedido.tipo]}</h2>
      {declaracao && <div className="reacao-contexto">
        <p>{declaracao}</p>
        {bloqueio && <p>{bloqueio}</p>}
      </div>}
      {pedido.tipo === 'acao' && (acao ? (
        <div className="opcoes">
          {pedido.opcoes.alvos.map((alvo) => <button type="button" key={alvo} className="botao botao-opcao"
            data-alvo={alvo} disabled={!habilitada} onClick={() => decidir({ tipo: 'acao', acao, alvo_id: alvo })}>
            {nomeAssento(jogadores, alvo)}
          </button>)}
          <button className="botao botao-sutil" type="button" onClick={() => escolherAcao(null)} disabled={!habilitada}>Voltar às ações</button>
        </div>
      ) : (
        <div className="opcoes">
          {pedido.opcoes.acoes.map((opcao) => <button type="button" key={opcao} className="botao botao-opcao"
            data-acao={opcao} disabled={!habilitada} onClick={() => {
              if (pedido.opcoes.acoes_com_alvo.includes(opcao)) escolherAcao(opcao)
              else decidir({ tipo: 'acao', acao: opcao })
            }}>{nomesAcoes[opcao]}</button>)}
        </div>
      ))}
      {pedido.tipo === 'reacao' && <>
        <div className="opcoes">
          {pedido.opcoes.reacoes.map((opcao) => {
            const Icone = opcao.tipo === 'PASSAR' ? Minus : opcao.tipo === 'DESAFIO' ? Swords : Shield
            return <button type="button" key={`${opcao.tipo}-${opcao.influencia}`} className={`botao botao-reacao ${opcao.tipo === 'PASSAR' ? 'botao-sutil' : 'botao-opcao'}`}
              disabled={!habilitada} onClick={() => decidir(opcao.tipo === 'BLOQUEIO'
                ? { tipo: 'reacao', reacao: opcao.tipo, influencia: opcao.influencia }
                : { tipo: 'reacao', reacao: opcao.tipo })}>
              <Icone aria-hidden="true" />
              {opcao.tipo === 'PASSAR' ? 'Passar' : opcao.tipo === 'DESAFIO'
                ? bloqueio ? 'Desafiar bloqueio' : 'Desafiar' : `Bloquear com ${personagens[opcao.influencia].nome}`}
            </button>
          })}
        </div>
        {pedido.opcoes.reacoes.some(({ tipo }) => tipo === 'DESAFIO') && (
          <p className="reacao-aviso">Se a pessoa desafiada tiver a carta que declarou, você perde uma influência.</p>
        )}
      </>}
      {cartas && (
        <>
          {pedido.tipo === 'troca' && <p className="contador" aria-live="polite">{indices.length} de {quantidade} selecionadas</p>}
          <div className="lista-cartas">{cartas.map(botaoCarta)}</div>
          <button type="button" className="botao botao-primario" disabled={!habilitada || indices.length !== quantidade}
            onClick={() => decidir(pedido.tipo === 'troca' ? { tipo: 'troca', indices: [...indices].sort((a, b) => a - b) }
              : { tipo: 'carta_perdida', indice: indices[0] })}>
            {pedido.tipo === 'troca' ? 'Confirmar troca' : 'Confirmar perda'}
          </button>
        </>
      )}
      {enviando && <p role="status" className="contador">Enviando decisão…</p>}
    </section>
  )
}
