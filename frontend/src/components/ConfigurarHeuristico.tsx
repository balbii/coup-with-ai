import { useEffect, useId, useState } from 'react'
import type { ConfiguracaoHeuristica, PerfilPredefinido, PerfisHeuristicos, PesosHeuristicos } from '../api/contratos'
import { consultarPerfisHeuristicos } from '../api/http'

const perfis: { id: PerfilPredefinido; nome: string }[] = [
  { id: 'ofensivo', nome: 'Ofensivo' },
  { id: 'equilibrado', nome: 'Equilibrado' },
  { id: 'defensivo', nome: 'Defensivo' },
]

const parametros: { id: keyof PesosHeuristicos; nome: string; descricao: string }[] = [
  { id: 'agressividade', nome: 'Agressividade', descricao: 'Dê mais importância a dano e eliminações.' },
  { id: 'economia', nome: 'Economia', descricao: 'Valorize ganhar moedas e evitar gastos.' },
  { id: 'sobrevivencia', nome: 'Sobrevivência', descricao: 'Priorize proteger influências e manter cartas úteis na defesa.' },
  { id: 'tolerancia_risco', nome: 'Tolerância ao risco', descricao: 'Aceite mais riscos ao blefar ou desafiar.' },
]

export interface ConfiguracoesHeuristicas {
  modo: 'conjunto' | 'individual'
  conjunta?: ConfiguracaoHeuristica
  individuais: Partial<Record<number, ConfiguracaoHeuristica>>
}

interface PropriedadesEditor {
  titulo: string
  atual: ConfiguracaoHeuristica
  predefinidos: PerfisHeuristicos
  onChange: (configuracao: ConfiguracaoHeuristica) => void
}

function EditorPerfil({ titulo, atual, predefinidos, onChange }: PropriedadesEditor) {
  const prefixo = useId()
  const perfilId = `${prefixo}-perfil`
  const ajudaPerfilId = `${prefixo}-ajuda-perfil`
  return (
    <fieldset className="pesos-heuristicos">
      <legend>{titulo}</legend>
      <div className="campo">
        <label htmlFor={perfilId}>Perfil</label>
        <select id={perfilId} value={atual.perfil}
          aria-describedby={atual.perfil === 'personalizado' ? ajudaPerfilId : undefined}
          onChange={(evento) => {
            const perfil = evento.target.value as ConfiguracaoHeuristica['perfil']
            onChange({ perfil, pesos: perfil === 'personalizado' ? atual.pesos : predefinidos[perfil] })
          }}>
          {perfis.map(({ id, nome }) => <option key={id} value={id}>{nome}</option>)}
          <option value="personalizado">Personalizado</option>
        </select>
        {atual.perfil === 'personalizado' &&
          <p id={ajudaPerfilId} className="composicao-status">Selecione um perfil predefinido para restaurar os pesos.</p>}
      </div>
      {parametros.map(({ id, nome, descricao }) => {
        const campoId = `${prefixo}-${id}`
        const ajudaId = `${campoId}-ajuda`
        return (
          <div className="peso-heuristico" key={id}>
            <label htmlFor={campoId}>{nome}</label>
            <output htmlFor={campoId} aria-hidden="true">{atual.pesos[id]}</output>
            <input id={campoId} type="range" min={0} max={100} value={atual.pesos[id]} aria-describedby={ajudaId}
              onChange={(evento) => onChange({
                perfil: 'personalizado', pesos: { ...atual.pesos, [id]: evento.target.valueAsNumber },
              })} />
            <p id={ajudaId} className="composicao-status">{descricao}</p>
          </div>
        )
      })}
    </fieldset>
  )
}

interface Propriedades {
  agentes: string[]
  configuracoes: ConfiguracoesHeuristicas
  onChange: (configuracoes: ConfiguracoesHeuristicas) => void
  desabilitado: boolean
}

export function ConfigurarHeuristico({ agentes, configuracoes, onChange, desabilitado }: Propriedades) {
  const [predefinidos, setPredefinidos] = useState<PerfisHeuristicos | null>(null)
  const [falhou, setFalhou] = useState(false)
  const [tentativa, setTentativa] = useState(0)

  useEffect(() => {
    const controle = new AbortController()
    void consultarPerfisHeuristicos(controle.signal)
      .then((resposta) => { if (!controle.signal.aborted) setPredefinidos(resposta) })
      .catch(() => { if (!controle.signal.aborted) setFalhou(true) })
    return () => controle.abort()
  }, [tentativa])

  const conjunta = configuracoes.conjunta ?? (predefinidos && { perfil: 'equilibrado', pesos: predefinidos.equilibrado } as const)

  return (
    <fieldset className="pesos-heuristicos" disabled={desabilitado}>
      <legend>Agentes heurísticos</legend>
      {predefinidos && conjunta ? (
        <>
          {agentes.length > 1 && <div className="campo">
            <label htmlFor="modo-heuristico">Configuração dos perfis</label>
            <select id="modo-heuristico" value={configuracoes.modo}
              onChange={(evento) => onChange({
                ...configuracoes, modo: evento.target.value === 'individual' ? 'individual' : 'conjunto',
              })}>
              <option value="conjunto">Todos de uma vez</option>
              <option value="individual">Um por um</option>
            </select>
          </div>}
          {configuracoes.modo === 'conjunto'
            ? <EditorPerfil titulo={agentes.length > 1 ? 'Perfil compartilhado' : agentes[0]}
              atual={conjunta} predefinidos={predefinidos}
              onChange={(perfil) => onChange({ ...configuracoes, conjunta: perfil })} />
            : agentes.map((agente, indice) => <EditorPerfil key={indice} titulo={agente}
              atual={configuracoes.individuais[indice] ?? conjunta} predefinidos={predefinidos}
              onChange={(perfil) => onChange({
                ...configuracoes, individuais: { ...configuracoes.individuais, [indice]: perfil },
              })} />)}
        </>
      ) : falhou ? (
        <div>
          <p role="status" className="composicao-status">Não foi possível carregar os perfis.</p>
          <button type="button" className="botao" onClick={() => { setFalhou(false); setTentativa(tentativa + 1) }}>
            Tentar novamente
          </button>
        </div>
      ) : <p role="status" className="composicao-status">Carregando perfis…</p>}
    </fieldset>
  )
}
