import { useRef, useState, type FormEvent } from 'react'
import type { PartidaCriada } from '../api/contratos'
import { criarPartida, ErroApi } from '../api/http'

const tiposAgente = [
  { id: 'aleatorio', nome: 'Aleatório' },
  { id: 'heuristico', nome: 'Heurístico' },
  { id: 'logico', nome: 'Lógico' },
] as const
const maximoAgentes = 5
type TipoAgente = typeof tiposAgente[number]['id']

export function CriarPartida({ entrar }: { entrar: (partida: PartidaCriada) => void }) {
  const [nome, setNome] = useState('')
  const [quantidades, setQuantidades] = useState<Record<TipoAgente, number>>({ aleatorio: 1, heuristico: 0, logico: 0 })
  const [erro, setErro] = useState<string | null>(null)
  const [criando, setCriando] = useState(false)
  const ocupada = useRef(false)
  const total = tiposAgente.reduce((soma, { id }) => soma + quantidades[id], 0)
  const composicaoValida = total >= 1 && total <= maximoAgentes

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (ocupada.current || !composicaoValida) return
    const nomeHumano = nome.trim()
    if (!nomeHumano) {
      setErro('Informe seu nome para jogar.')
      return
    }
    ocupada.current = true
    setCriando(true)
    setErro(null)
    try {
      const adversarios = tiposAgente.flatMap(({ id, nome }) => {
        const quantidade = quantidades[id]
        return Array.from({ length: quantidade + 1 }, (_, i) => `Agente ${nome} ${i + 1}`)
          .filter((nomeAgente) => nomeAgente !== nomeHumano)
          .slice(0, quantidade)
          .map((nomeAgente) => ({ nome: nomeAgente, controlador: 'agente' as const, agente_id: id }))
      })
      const criada = await criarPartida([
        { nome: nomeHumano, controlador: 'humano' },
        ...adversarios,
      ])
      if (!criada.token_jogador) throw new Error('Credencial de jogador ausente')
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
          <label htmlFor="nome">Seu nome</label>
          <input id="nome" autoComplete="off" placeholder="Nome do jogador" value={nome}
            onChange={(evento) => setNome(evento.target.value)} required disabled={criando} />
        </div>
        <fieldset className="campo composicao" aria-describedby="total-agentes" disabled={criando}>
          <legend>Adversários</legend>
          {tiposAgente.map(({ id, nome }) => (
            <div className="composicao-linha" key={id}>
              <label htmlFor={`quantidade-${id}`}>{nome}</label>
              <select id={`quantidade-${id}`} value={quantidades[id]}
                onChange={(evento) => {
                  const quantidade = Number(evento.target.value)
                  setQuantidades((atuais) => ({ ...atuais, [id]: quantidade }))
                }}>
                {Array.from({ length: maximoAgentes + 1 }, (_, n) => (
                  <option key={n} value={n} disabled={total - quantidades[id] + n > maximoAgentes}>{n}</option>
                ))}
              </select>
            </div>
          ))}
          <p id="total-agentes" className="composicao-status" aria-live="polite">{total} de {maximoAgentes} vagas preenchidas</p>
          {total === 0 && <p className="composicao-aviso" role="status">Escolha ao menos um adversário.</p>}
        </fieldset>
        {erro && <p className="mensagem-erro" role="alert">{erro}</p>}
        <button className="botao botao-primario" type="submit" disabled={criando || !composicaoValida}>{criando ? 'Criando partida…' : 'Jogar partida'}</button>
      </form>
    </main>
  )
}
