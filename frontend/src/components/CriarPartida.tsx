import { useRef, useState, type FormEvent } from 'react'
import type { PartidaCriada } from '../api/contratos'
import { criarPartida, ErroApi } from '../api/http'
import { ConfigurarHeuristico, type ConfiguracoesHeuristicas } from './ConfigurarHeuristico'

const tiposAgente = [
  { id: 'aleatorio', nome: 'Aleatório' },
  { id: 'heuristico', nome: 'Heurístico' },
  { id: 'logico', nome: 'Lógico' },
  { id: 'probabilistico', nome: 'Probabilístico' },
] as const
type TipoAgente = typeof tiposAgente[number]['id']

export function CriarPartida({ entrar }: { entrar: (partida: PartidaCriada) => void }) {
  const [nome, setNome] = useState('')
  const [somenteAgentes, setSomenteAgentes] = useState(false)
  const [intervalo, setIntervalo] = useState('10')
  const [quantidades, setQuantidades] = useState<Record<TipoAgente, number>>({
    aleatorio: 1, heuristico: 0, logico: 0, probabilistico: 0,
  })
  const [heuristica, setHeuristica] = useState<ConfiguracoesHeuristicas>({ modo: 'conjunto', individuais: {} })
  const [erro, setErro] = useState<string | null>(null)
  const [criando, setCriando] = useState(false)
  const ocupada = useRef(false)
  const total = tiposAgente.reduce((soma, { id }) => soma + quantidades[id], 0)
  const minimoAgentes = somenteAgentes ? 2 : 1
  const maximoAgentes = somenteAgentes ? 6 : 5
  const composicaoValida = total >= minimoAgentes && total <= maximoAgentes
  const nomeHumano = somenteAgentes ? '' : nome.trim()
  const segundos = Number(intervalo)
  const intervaloValido = !somenteAgentes || (Number.isInteger(segundos) && segundos >= 1 && segundos <= 60)
  const adversarios = tiposAgente.flatMap(({ id, nome: tipo }) => {
    const quantidade = quantidades[id]
    return Array.from({ length: quantidade + 1 }, (_, i) => `Agente ${tipo} ${i + 1}`)
      .filter((nomeAgente) => nomeAgente !== nomeHumano)
      .slice(0, quantidade)
      .map((nomeAgente, indice) => ({
        nome: nomeAgente, controlador: 'agente' as const, agente_id: id,
        config_heuristica: id === 'heuristico'
          ? (heuristica.modo === 'individual' ? heuristica.individuais[indice] : undefined) ?? heuristica.conjunta
          : undefined,
      }))
  })

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (ocupada.current || !composicaoValida || !intervaloValido) return
    if (!somenteAgentes && !nomeHumano) {
      setErro('Informe seu nome para jogar.')
      return
    }
    ocupada.current = true
    setCriando(true)
    setErro(null)
    try {
      const criada = await criarPartida(somenteAgentes ? adversarios : [
        { nome: nomeHumano, controlador: 'humano' },
        ...adversarios,
      ], somenteAgentes ? segundos : undefined)
      entrar(criada)
    } catch (falha) {
      setErro(falha instanceof ErroApi ? falha.message : 'Não foi possível criar a partida. Confira se o servidor está disponível.')
    } finally {
      ocupada.current = false
      setCriando(false)
    }
  }

  return (
    <main className="lobby">
      <header className="lobby-identidade">
        <h1>Coup com IA</h1>
      </header>
      <form className="lobby-form" aria-labelledby="titulo-formulario" onSubmit={(evento) => { void enviar(evento) }}>
        <h2 id="titulo-formulario">Nova partida</h2>
        <div className="campo">
          <label htmlFor="modo-partida">Modo da partida</label>
          <select id="modo-partida" value={somenteAgentes ? 'agentes' : 'humano'} disabled={criando}
            onChange={(evento) => { setSomenteAgentes(evento.target.value === 'agentes'); setErro(null) }}>
            <option value="humano">Jogar contra agentes</option>
            <option value="agentes">Observar agentes</option>
          </select>
        </div>
        {somenteAgentes ? <div className="campo">
          <label htmlFor="intervalo-turno">Intervalo entre turnos (segundos)</label>
          <input id="intervalo-turno" type="number" min={1} max={60} step={1} value={intervalo} required
            onChange={(evento) => setIntervalo(evento.target.value)} disabled={criando} />
        </div> : <div className="campo">
          <label htmlFor="nome">Seu nome</label>
          <input id="nome" autoComplete="off" placeholder="Nome do jogador" value={nome}
            onChange={(evento) => setNome(evento.target.value)} required disabled={criando} />
        </div>}
        <fieldset className="campo composicao" aria-describedby="total-agentes" disabled={criando}>
          <legend>{somenteAgentes ? 'Agentes' : 'Adversários'}</legend>
          {tiposAgente.map(({ id, nome }) => (
            <div className="composicao-linha" key={id}>
              <label htmlFor={`quantidade-${id}`}>{nome}</label>
              <select id={`quantidade-${id}`} value={quantidades[id]}
                onChange={(evento) => {
                  const quantidade = Number(evento.target.value)
                  setQuantidades((atuais) => ({ ...atuais, [id]: quantidade }))
                }}>
                {Array.from({ length: Math.max(maximoAgentes, quantidades[id]) + 1 }, (_, n) => (
                  <option key={n} value={n} disabled={n > quantidades[id] && total - quantidades[id] + n > maximoAgentes}>{n}</option>
                ))}
              </select>
            </div>
          ))}
          <p id="total-agentes" className="composicao-status" aria-live="polite">{total} de {maximoAgentes} vagas preenchidas</p>
          {total < minimoAgentes && <p className="composicao-aviso" role="status">
            {somenteAgentes ? 'Escolha pelo menos dois agentes.' : 'Escolha ao menos um adversário.'}
          </p>}
          {total > maximoAgentes && <p className="composicao-aviso" role="status">Reduza para até {maximoAgentes} agentes.</p>}
        </fieldset>
        {quantidades.heuristico > 0 && <ConfigurarHeuristico
          agentes={adversarios.filter((agente) => agente.agente_id === 'heuristico').map((agente) => agente.nome)}
          configuracoes={heuristica} onChange={setHeuristica} desabilitado={criando} />}
        {erro && <p className="mensagem-erro" role="alert">{erro}</p>}
        <button className="botao botao-primario" type="submit" disabled={criando || !composicaoValida || !intervaloValido}>
          {criando ? 'Criando partida…' : somenteAgentes ? 'Observar partida' : 'Jogar partida'}
        </button>
      </form>
    </main>
  )
}
