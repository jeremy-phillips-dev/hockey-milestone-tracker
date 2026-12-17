import { useEffect, useRef, useState, type ReactNode } from 'react'
import { ArrowRight, Check, Clipboard, Medal, Search, X } from 'lucide-react'
import { date, labels, name, number, statNames, useBook, type Watch, type Achievement } from './model'

export function Panel({ title, icon, link, children }: {
  title: string; icon?: ReactNode; link?: string; children: ReactNode
}) {
  return <section className="panel"><div className="panelHeading">
    <h2>{icon}{title}</h2>{link && <a className="more" href={'#' + link}>View all <ArrowRight size={15}/></a>}
  </div>{children}</section>
}

export function Person({ id, badge = false }: { id: string; badge?: boolean }) {
  const { data } = useBook()
  const player = data.players[id]
  if (id === 'team') return <span className="person">{badge && <img src="./raiders.webp" alt=""/>}Raiders</span>
  return <a className="person" href={'#player/' + id}>
    {badge && <span className="jersey">{player?.jersey ?? '—'}</span>}{name(data, id)}
  </a>
}

export function Filters({ value, set, placeholder = 'Search players' }: {
  value: string; set: (s: string) => void; placeholder?: string
}) {
  return <label className="search"><Search size={17}/><input type="search" value={value}
    placeholder={placeholder} aria-label={placeholder} onChange={e => set(e.target.value)}/></label>
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="empty">{children}</p>
}

export function Watches({ rows, details = false }: { rows: Watch[]; details?: boolean }) {
  if (!rows.length) return <Empty>No targets match this selection.</Empty>
  return <div>{rows.map(item => <div className="watch" key={`${item.id}:${item.stat}`}>
    <div className="watchTitle"><Person id={item.id} badge/>
      <span className={'pill' + (item.priority === 'Imminent' ? ' gold' : '')}>{item.need} away</span>
    </div>
    <div className="track">
      <div className="spread"><span>{statNames[item.stat]}</span><span><b>{number(item.value)}</b> / {number(item.target)}</span></div>
      <progress value={item.value} max={item.target} aria-label={statNames[item.stat]}/>
      {details && <small>{item.priority}{item.eta ? ` · ${item.eta} games at current career pace` : ''}</small>}
    </div>
  </div>)}</div>
}

export function Achievements({ rows }: { rows: Achievement[] }) {
  if (!rows.length) return <Empty>No dated achievements in this selection.</Empty>
  return <div>{rows.map(event => <div className="event" key={`${event.game}:${event.id}:${event.stat}:${event.target}`}>
    <span className="medal"><Medal size={21}/></span>
    <div><Person id={event.id}/><div>{number(event.target)} {statNames[event.stat].toLowerCase()}</div></div>
    <time dateTime={event.day}>{date(event.day)}</time>
  </div>)}</div>
}

export function RankChanges({ id }: { id?: string }) {
  const { data, summary } = useBook()
  const rows = summary.movements.filter(m => id ? id === m.id : data.eligible.includes(m.id))
  if (!rows.length) return null
  return <Panel title="Franchise record achievements">{rows.slice(0,id ? undefined : 6).map(m =>
    <div className="recordEvent" key={`${m.id}:${m.game}:${m.stat}`}>
      <Person id={m.id}/> {m.action} for {m.stat} ({m.target})
      <div>{date(m.day)}</div>
    </div>)}
  </Panel>
}

export function Reports({ close }: { close: () => void }) {
  const { summary, scope } = useBook()
  const [mode, setMode] = useState<keyof typeof summary.reports>('pregame')
  const [message, setMessage] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const text = useRef<HTMLTextAreaElement>(null)
  useEffect(() => { dialog.current?.showModal() }, [])
  async function copy() {
    try {
      await navigator.clipboard.writeText(summary.reports[mode])
      setMessage('Copied to clipboard')
    } catch {
      text.current?.focus()
      text.current?.select()
      setMessage('Text selected. Use your device’s Copy command.')
    }
  }
  return <dialog ref={dialog} aria-labelledby="report-title" onClose={close}>
    <div className="spread"><h2 id="report-title">Team chat report</h2>
      <button className="icon" aria-label="Close" onClick={close}><X/></button></div>
    <p>{labels[scope]} · Raiders only</p>
    <div className="tabs">{(['pregame', 'postgame', 'full'] as const).map(id =>
      <button key={id} aria-pressed={mode === id} onClick={() => { setMode(id); setMessage('') }}>{id}</button>)}</div>
    <textarea ref={text} readOnly aria-label="Report preview" value={summary.reports[mode]}/>
    <button className="button" onClick={copy}>{message.startsWith('Copied') ? <Check/> : <Clipboard/>}Copy report</button>
    <p role="status">{message}</p>
  </dialog>
}
