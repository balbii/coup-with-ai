import { BookOpen, X } from 'lucide-react'
import { useRef } from 'react'
import type { Acao, Personagem } from '../api/contratos'
import { detalhesAcoes, nomesAcoes, personagens } from '../partida/apresentacao'
import { iconesPersonagens } from './Carta'

export function ConsultaRegras() {
  const modal = useRef<HTMLDialogElement>(null)
  const gatilho = useRef<HTMLButtonElement>(null)

  return (
    <>
      <button className="botao botao-sutil botao-regras" type="button" ref={gatilho} aria-haspopup="dialog"
        onClick={() => modal.current?.showModal()}>
        <BookOpen aria-hidden="true" /> Regras e personagens
      </button>
      <dialog className="regras-dialog" aria-labelledby="titulo-regras" ref={modal} onClose={() => gatilho.current?.focus()}>
        <div className="regras-topo">
          <h2 id="titulo-regras">Regras e personagens</h2>
          <button className="botao botao-sutil botao-icone" type="button" aria-label="Fechar regras"
            onClick={() => modal.current?.close()}><X aria-hidden="true" /></button>
        </div>
        <div className="regras-corpo" tabIndex={0} role="region" aria-label="Conteúdo das regras">
          <section>
            <h3>Objetivo</h3>
            <p>Seja a última pessoa com uma influência ativa. Cada jogador começa com duas cartas ocultas e duas moedas.</p>
          </section>
          <section>
            <h3>Personagens</h3>
            <ul className="regras-personagens">
              {(Object.keys(personagens) as Personagem[]).map((id) => {
                const Icone = iconesPersonagens[id]
                return <li key={id}><Icone aria-hidden="true" /><div><strong>{personagens[id].nome}</strong><p>{personagens[id].habilidade}</p></div></li>
              })}
            </ul>
          </section>
          <section>
            <h3>Ações</h3>
            <p>Se começar seu turno com 10 moedas ou mais, você deve dar um Golpe.</p>
            <dl className="regras-acoes">
              {(Object.keys(detalhesAcoes) as Acao[]).map((acao) => {
                const { efeito, custo, influencia, bloqueios } = detalhesAcoes[acao]
                return <div key={acao}>
                  <dt>{nomesAcoes[acao]}{custo > 0 && <span className="custo-acao">{custo} moedas</span>}</dt>
                  <dd>{efeito} {influencia ? `Desafiável: declara ${personagens[influencia].nome}.` : 'Sem desafio na ação.'}
                    {' '}{bloqueios ? `Bloqueio: ${bloqueios.map((id) => personagens[id].nome).join(' ou ')}.` : 'Sem bloqueio.'}</dd>
                </div>
              })}
            </dl>
            <p>Qualquer adversário ativo pode bloquear Ajuda externa. Em Assassinato e Extorsão, apenas o alvo pode bloquear. Nesta versão, os custos são descontados quando a ação tem efeito.</p>
          </section>
          <section>
            <h3>Desafios e bloqueios</h3>
            <p>Uma ação de personagem ou um bloqueio declara uma influência. Quem tiver a opção de desafiar pode contestar essa declaração.</p>
            <ul className="regras-lista">
              <li>Se o desafiado não tiver a carta declarada, ele perde uma influência. A ação é cancelada ou o bloqueio cai.</li>
              <li>Se tiver, ele mostra a carta, devolve-a ao baralho e compra outra. Quem desafiou perde uma influência, e a declaração se sustenta.</li>
              <li>O primeiro desafio direto à ação encerra a janela de reações, mesmo se falhar. Se alguém bloquear primeiro, abre-se uma janela para desafiar esse bloqueio.</li>
            </ul>
          </section>
          <section>
            <h3>Perda de influência e vitória</h3>
            <p>Quando perde uma influência, o jogador escolhe uma carta para revelar e tirar de circulação. Sem cartas ativas, é eliminado. O último jogador ativo vence.</p>
          </section>
        </div>
      </dialog>
    </>
  )
}
