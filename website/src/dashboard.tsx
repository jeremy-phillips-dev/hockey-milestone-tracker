import { useState } from 'react'
import { CalendarDays, ChevronRight, Crosshair, Flag, Medal, Trophy } from 'lucide-react'
import { Achievements, Empty, Filters, Panel, Person, RankChanges, Watches } from './components'
import { date, labels, name, number, rank, record, statNames, useBook } from './model'

function Hero() {
  const { data, scope } = useBook()
  const season = data.periods.findLast(p => scope === 'combined' || p.scope === scope) ?? data.periods.at(-1)!
  const stats = season.teamStats
  const next = data.upcoming?.season === season.id ? data.upcoming : null
  return <section className="hero">
    <div className="banner">
      <div className="rink"/><img className="crest" src="./raiders.webp" alt="Raiders Viking crest"/>
      <div className="heroContent">
        <div className="kicker">CMHA <i/> {season.division} <i/> {season.label.replace(' / ', '/')}</div>
        <h1>Raiders <span>Hockey</span></h1>
        <div className="scores">{[['Record', record(stats)], ['Points', season.standing?.pts ?? '–'],
          ['Goals for', stats.goals ?? 0], ['Goals against', stats.against ?? 0]].map(([key, value]) =>
          <div key={key}><b>{value}</b><small>{key}</small></div>)}</div>
      </div>
    </div>
    <a className="fixture" href={`https://cmhahockey.com/team/19/schedule/?season=${season.id}`}>
      <span><CalendarDays size={17}/> Next game</span>
      {next ? <><b>{next.side === 'HOME' ? 'vs' : 'at'} {next.opponent}</b>
        <div>{date(next.day)} · {next.clock} MT · Rink: {next.rink}</div></> : <div>No further games listed</div>}
      <ChevronRight size={18}/>
    </a>
  </section>
}

function Leaders() {
  const { summary } = useBook()
  const [stat, set] = useState('points')
  const ids = Object.keys(summary.totals).sort((a, b) => summary.totals[b][stat] - summary.totals[a][stat])
  return <Panel title="Franchise leaders" icon={<Trophy/>} link={`players/${stat}`}>
    <div className="tabs mini">{['points', 'goals', 'assists', 'games'].map(key =>
      <button key={key} aria-pressed={stat === key} onClick={() => set(key)}>{statNames[key]}</button>)}</div>
    {ids.filter(id => summary.totals[id][stat]).slice(0, 5).map(id => <div className="leader" key={id}>
      <span>{rank(id, stat, summary.totals)}</span><Person id={id}/><b>{summary.totals[id][stat]}</b>
    </div>)}
  </Panel>
}

function Chases() {
  const { summary } = useBook()
  return <Panel title="Record chases" icon={<Flag/>}>
    {!summary.chases.length && <Empty>No active players within ten of a new top spot.</Empty>}
    {summary.chases.map(c => <div className="chase" key={`${c.id}:${c.stat}:${c.target}`}>
      <Person id={c.id}/><div>{c.need} more {c.need === 1 ? c.stat.replace(/s$/, '') : c.stat} to {c.action}</div>
    </div>)}
  </Panel>
}

export function Dashboard() {
  const { summary, data, scope } = useBook()
  const recent = summary.events.filter(e => e.id === 'team' || data.eligible.includes(e.id))
  return <><Hero/>
    <div className="grid">
      <div className="stack">
        <Panel title="Milestone watch" icon={<Crosshair/>} link="milestones">
          <Watches rows={summary.watch.slice(0, 6)}/>
        </Panel>
        <Chases/>
      </div>
      <div className="stack">
        <Panel title="Recently reached" icon={<Medal/>} link="milestones/reached"><Achievements rows={recent.slice(0, 3)}/></Panel>
        <Leaders/>
        <Panel title="Team milestones">
          <p className="inset">{labels[scope]} · {number(summary.team.games || 0)} games · {record(summary.team)}</p>
          <Watches rows={summary.watch.filter(w => w.id === 'team')}/>
        </Panel>
      </div>
    </div>
  </>
}

export function Milestones({ reached }: { reached: boolean }) {
  const { data, summary } = useBook()
  const [search, set] = useState('')
  const [stat, setStat] = useState('')
  const [priority, setPriority] = useState('')
  const match = (row: {id: string; stat: string}) => (!stat || row.stat === stat) &&
    name(data, row.id).toLowerCase().includes(search.trim().toLowerCase())
  const rows = summary.watch.filter(w => match(w) && (!priority || priority === w.priority))
  const events = summary.events.filter(e => match(e) && (e.id === 'team' || data.eligible.includes(e.id)))
  return <><h1>Milestones</h1><div className="tools">
    <div className="tabs"><a href="#milestones" aria-current={!reached}>Upcoming</a>
      <a href="#milestones/reached" aria-current={reached}>Reached</a></div>
    <Filters value={search} set={set}/>
    <select aria-label="Statistic" value={stat} onChange={e => setStat(e.target.value)}><option value="">All stats</option>
      {Object.entries(statNames).map(([key, text]) => <option key={key} value={key}>{text}</option>)}</select>
    {!reached && <select aria-label="Priority" value={priority} onChange={e => setPriority(e.target.value)}>
      <option value="">All priorities</option>{['Imminent','Approaching','On the radar','Tracking'].map(p => <option key={p}>{p}</option>)}
    </select>}
  </div><div className="grid"><Panel title={reached ? 'Dated achievements' : 'Milestone watch'}>
    {reached ? <Achievements rows={events}/> : <Watches rows={rows} details/>}</Panel>
    <div className="stack">{reached ? <RankChanges/> : <Chases/>}<p>Watch includes the team and eligible roster members. See individual profiles for former players.</p></div>
  </div></>
}
