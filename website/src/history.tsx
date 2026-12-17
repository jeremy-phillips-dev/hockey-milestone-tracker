import { useState } from 'react'
import { ArrowDown, ArrowUp, ExternalLink } from 'lucide-react'
import { Achievements, Empty, Filters, Panel, Person, RankChanges, Watches } from './components'
import { columns, date, name, periodsFor, rank, record, statNames, useBook, type Stats } from './model'

export function Players({ franchiseStat }: { franchiseStat?: string }) {
  const { data, summary } = useBook()
  const initial = franchiseStat && ['points','goals','assists','games'].includes(franchiseStat) ? franchiseStat : null
  const [search, setSearch] = useState('')
  const [active, setActive] = useState(!initial)
  const [goalies, setGoalies] = useState(false)
  const [sort, setSort] = useState(initial ?? 'points')
  const [desc, setDesc] = useState(true)
  const keys = goalies ? ['goalie_gp', 'wins', 'shutouts', 'seasons'] : ['games','goals','assists','points','ppg','pim','hats','seasons']
  const totals = summary.totals
  const played = (id: string) => !!totals[id]?.[keys[0]]
  function value(id: string, key: string) {
    const row = totals[id]
    return key === 'ppg' ? row.points / row.games : row[key]
  }
  const roster = Object.keys(data.players).filter(id => {
    const p = data.players[id]
    return (!active || p.active) && (played(id) || (p.active && (!goalies || p.role === 'Goalie')))
  }).sort((a, b) => {
    const byName = name(data, a).localeCompare(name(data, b))
    if (sort === 'name') return desc ? -byName : byName
    if (!played(a) || !played(b)) return Number(played(b)) - Number(played(a)) || byName
    return (desc ? -1 : 1) * (value(a, sort) - value(b, sort)) || byName
  })
  // Search narrows the list without changing a player's rank within the roster.
  const ranks = new Map<number, number>()
  if (sort !== 'name') roster.forEach((id, i) => {
    if (!played(id)) return
    const score = value(id, sort)
    if (!ranks.has(score)) ranks.set(score, i + 1)
  })
  const ids = roster.filter(id => `${name(data,id)} #${data.players[id].jersey ?? ''}`
    .toLowerCase().includes(search.toLowerCase().trim()))
  function by(key: string) {
    setDesc(sort === key ? !desc : key !== 'name')
    setSort(key)
  }
  return <><h1>Players</h1>
    <div className="tools"><Filters value={search} set={setSearch} placeholder="Player name or number"/>
      <div className="tabs">
        <button aria-pressed={active} onClick={() => setActive(true)}>Active roster</button>
        <button aria-pressed={!active} onClick={() => setActive(false)}>All players</button>
      </div>
      <div className="tabs">{['Scoring','Goalies'].map((label, i) =>
        <button key={label} aria-pressed={!!i === goalies} onClick={() => {
          setGoalies(!!i); setSort(i ? 'wins' : 'points'); setDesc(true)
        }}>{label}</button>)}</div>
    </div>
    <Panel title={`${ids.length} ${goalies ? 'goalies' : 'players'}`}>
      <div className="scroll"><table><thead><tr>
        {['name', ...keys].map(key => <th key={key} aria-sort={sort === key ? (desc ? 'descending' : 'ascending') : 'none'}>
          {key === 'name' && <small>Rank</small>}
          <button onClick={() => by(key)} title={key === 'ppg' ? 'Points per game' : statNames[key]}>{columns[key] || 'Player'}
            {sort === key && (desc ? <ArrowDown size={14}/> : <ArrowUp size={14}/>)}</button></th>)}
      </tr></thead><tbody>{ids.map(id => <tr key={id}>
        <td><small>{played(id) && sort !== 'name' ? ranks.get(value(id, sort)) : '–'}</small>
          {data.players[id].jersey != null && <span className="shirt">#{data.players[id].jersey}</span>}
          <Person id={id}/>{!!data.players[id].active && <span className="dot" title="Current roster"/>}</td>
        {keys.map(key => <td className={key === sort ? 'selected' : ''} key={key}>
          {!played(id) ? (key === keys[0] ? 0 : '–') : key === 'ppg' ? value(id,key).toFixed(2) : value(id,key)}
        </td>)}
      </tr>)}</tbody></table></div>
      {!ids.length && <Empty>No matching players.</Empty>}
    </Panel>
    <p><span className="dot"/> Current roster · GP = games played · {goalies ? 'SO = shutouts' : 'P/GP = points per game · PIM = penalty minutes · HT = recorded hat tricks'} · Select a player to see career details.</p>
  </>
}

export function Profile({ id }: { id: string }) {
  const { data, summary, scope } = useBook()
  const player = data.players[id]
  const [metric, set] = useState('points')
  if (!player) return <Empty>Player not found. <a href="#players">Back to players</a></Empty>
  const stats = summary.totals[id] || {}
  const periods = periodsFor(data, scope).filter(p => data.splits[p.id]?.[id]?.games)
  const keys = ['games','goals','assists','points','pim', ...(stats.goalie_gp ? ['wins','shutouts'] : [])]
  const max = Math.max(1, ...periods.map(p => data.splits[p.id][id][metric] || 0))
  return <>
    <div className="kicker">{player.active ? `#${player.jersey} · ${player.role}` : 'Former Raider'}</div>
    <h1>{player.name}</h1>
    {data.reviews[id] && <p className="notice">Under review: {data.reviews[id]} Alerts paused.</p>}
    <div className="numbers">{keys.map(key => <div key={key}><small>{statNames[key]}</small>
      <b>{stats[key] ?? '–'}</b>{stats[key] > 0 && <span>#{rank(id, key, summary.totals)} Raiders</span>}</div>)}</div>
    <div className="grid"><div className="stack">
      <Panel title="Season by season">
        <div className="inset"><select aria-label="Chart statistic" value={metric} onChange={e => set(e.target.value)}>
          {keys.map(key => <option key={key} value={key}>{statNames[key]}</option>)}</select></div>
        {periods.map(p => <div className="bar" key={p.id}><a href={`#history/${p.id}`}>{p.label}</a>
          <progress max={max} value={data.splits[p.id][id][metric] || 0} aria-label={p.label}/>
          <strong>{data.splits[p.id][id][metric] || 0}</strong></div>)}
        {!periods.length && <Empty>No recorded appearances in this scope.</Empty>}
      </Panel>
      <Panel title="Dated achievements"><Achievements rows={summary.events.filter(e => e.id === id)}/></Panel>
    </div><div className="stack">
      {data.eligible.includes(id) && <Panel title="Next milestones"><Watches rows={summary.watch.filter(w => w.id === id).slice(0,4)}/></Panel>}
      <Panel title="Personal bests">{Object.entries(summary.personal[id] || {}).map(([k,v]) =>
        <div className="pair" key={k}>{k}<b>{v}</b></div>)}{!summary.personal[id] && <Empty>No verified highs available.</Empty>}</Panel>
      <RankChanges id={id}/>
      <a className="more" href={`https://cmhahockey.com/player/${id}/home/?team=19`}>CMHA profile <ExternalLink size={15}/></a>
    </div></div>
  </>
}

function Results({ rows }: { rows: [string, Stats][] }) {
  return <div className="scroll"><table><thead><tr><th>Opponent</th><th>GP</th><th>W–L–T</th><th>GF</th><th>GA</th></tr></thead>
    <tbody>{rows.map(([key, s]) => <tr key={key}><td>{key}</td><td>{s.games}</td><td>{record(s)}</td><td>{s.goals}</td><td>{s.against}</td></tr>)}</tbody></table></div>
}

export function Records() {
  const { summary } = useBook()
  const [search, set] = useState('')
  return <><h1>Record book</h1>
    <p>Game highs and streaks cover available box scores. Missing lineups end player streaks. Season labels use the starting year.</p>
    <div className="recordGrid">{Object.entries(summary.records).map(([label,r]) =>
      <section className="panel result" key={label}><div className="spread"><h2>{label}</h2><b>{r.value}</b></div>
        <details open={r.holders.length <= 2}><summary>{r.holders.length} {r.holders.length === 1 ? 'result' : 'tied results'}</summary>
          {r.holders.map((h,i) => <div key={i}><Person id={h.id}/> · {h.detail}</div>)}</details>
      </section>)}</div>
    <div className="tools"><Filters value={search} set={set} placeholder="Search opponents"/></div>
    <Panel title="Head to head"><Results rows={Object.entries(summary.opponents).filter(([key]) => key.toLowerCase().includes(search.toLowerCase())).sort((a,b) => b[1].games-a[1].games)}/></Panel>
  </>
}

export function History({ id }: { id?: string }) {
  const { data, scope } = useBook()
  const periods = periodsFor(data, scope)
  const selected = periods.find(p => p.id === id) || periods[0]
  if (!selected) return <Empty>No season history in this scope.</Empty>
  const games = data.games.filter(g => g.season === selected.id)
  return <><h1>Team history</h1>
    <div className="tools"><select aria-label="Season" value={selected.id} onChange={e => location.hash = `history/${e.target.value}`}>
      {periods.map(p => <option key={p.id} value={p.id}>{p.label}</option>)}</select>
      <b>{selected.team} · {selected.division}</b>
      <a className="more" href={`https://cmhahockey.com/team/19/stats/?season=${selected.id}`}>CMHA stats <ExternalLink size={15}/></a></div>
    <div className="grid"><Panel title={`Schedule · ${selected.label}`}>
      <p className="inset">{selected.boxes} boxes for {selected.teamStats.games || 0} finals · {selected.hasStats ? 'Player totals available' : 'No player appearances recorded'}</p>
      {!games.length && <Empty>No games listed.</Empty>}
      {games.map(g => <div className="game" key={g.id}><time>{date(g.day)}</time>
        <b>{g.side === 'HOME' ? 'vs' : 'at'} {g.opponent}{g.defaulted ? ' (default)' : ''}</b>
        {g.gf === null ? <span>{g.status} · {g.clock}</span> : <strong className={g.result.endsWith('W') ? 'selected' : ''}>
          {g.result} {g.gf}–{g.ga}</strong>}
        {g.box || g.defaulted ? <a aria-label="View box score" href={`https://cmhahockey.com/game/${g.id}/team-stats`}><ExternalLink size={15}/></a> : <span/>}
      </div>)}
    </Panel><div className="stack"><Panel title="Season comparison">
      <div className="scroll"><table><thead><tr><th>Season</th><th>W–L–T</th><th>PTS</th><th>GF</th><th>GA</th></tr></thead>
        <tbody>{periods.map(p => <tr key={p.id}><td><a className={p === selected ? 'selected' : ''} href={`#history/${p.id}`}>{p.label}</a></td>
          <td>{record(p.teamStats)}</td><td>{p.standing?.pts ?? '–'}</td><td>{p.teamStats.goals ?? '–'}</td><td>{p.teamStats.against ?? '–'}</td></tr>)}</tbody>
      </table></div></Panel><p>Results count overtime losses as losses. PTS comes from league standings. Playoff standings may classify results differently.</p></div></div></>
}
