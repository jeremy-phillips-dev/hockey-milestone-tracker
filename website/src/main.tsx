import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ClipboardList, Menu, X } from 'lucide-react'
import '@fontsource-variable/inter'
import '@fontsource/barlow-condensed/latin-700.css'
import '@fontsource/barlow-condensed/latin-800-italic.css'
import './style.css'
import { Context, labels, type Book, type Scope } from './model'
import { Dashboard, Milestones } from './dashboard'
import { History, Players, Profile, Records } from './history'
import { Reports } from './components'

const pages = { dashboard: 'Dashboard', milestones: 'Milestones', players: 'Players',
  leaders: 'Leaderboards', records: 'Records', history: 'Team history' }

function App({ data }: { data: Book }) {
  const [route, setRoute] = useState(location.hash.slice(1))
  const [scope, setScope] = useState<Scope>('combined')
  const [report, setReport] = useState(false)
  const [menu, setMenu] = useState(false)
  const [page, id] = (route || 'dashboard').split('/')
  useEffect(() => {
    function navigate() {
      setRoute(location.hash.slice(1)); setMenu(false); setReport(false); window.scrollTo(0,0)
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])
  const finals = data.games.filter(g => g.gf !== null)
  const boxes = finals.filter(g => g.box)
  const updated = new Date(data.updated).toLocaleString('en-CA', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'America/Edmonton' })
  return <Context.Provider value={{ data, scope, summary: data.scopes[scope] }}>
    <header><div className="shell head">
      <a className="brand" href="#dashboard"><img src="./raiders.webp" alt=""/>Raiders <span>Record Book</span></a>
      <button className="icon mobile" aria-label="Navigation" aria-expanded={menu} onClick={() => setMenu(!menu)}>{menu ? <X/> : <Menu/>}</button>
      <nav className={menu ? 'open' : ''}>{Object.entries(pages).map(([key, title]) =>
        <a key={key} aria-current={page === key || (key === 'players' && page === 'player')} href={'#'+key} onClick={() => setMenu(false)}>{title}</a>)}</nav>
    </div></header>
    <main className="shell">
      <div className="toolbar spread">
        <div className="tabs" aria-label="Stat scope">{(Object.keys(labels) as Scope[]).map(key =>
          <button key={key} aria-pressed={scope === key} onClick={() => setScope(key)}>{labels[key]}</button>)}</div>
        <button className="button" onClick={() => setReport(true)}><ClipboardList size={17}/><span>Team report</span></button>
      </div>
      {page === 'milestones' ? <Milestones reached={id === 'reached'}/> :
        page === 'players' || page === 'leaders' ? <Players key={page} leaders={page === 'leaders'}/> :
        page === 'player' ? <Profile key={id + scope} id={id}/> : page === 'records' ? <Records/> :
        page === 'history' ? <History id={id}/> : <Dashboard/>}
    </main>
    <footer className="shell">
      <div className="spread"><a href="https://cmhahockey.com/team/19/home">Source: CMHA Raiders ↗</a><span>Season stats checked {updated} MT</span></div>
      <p>Raiders only since {data.periods[0].label}. {boxes.length} of {finals.length} finals have game lines. Player totals are provisional where CMHA records are incomplete, including the 2014–16 playoffs. <a href="#history">Review coverage</a></p>
    </footer>
    {report && <Reports close={() => setReport(false)}/>}
  </Context.Provider>
}

const root = createRoot(document.getElementById('root')!)
fetch('./book.json').then(response => {
  if (!response.ok) throw Error(response.statusText)
  return response.json()
}).then(data => root.render(<App data={data}/>)).catch(() => root.render(
  <main className="shell"><h1>Record book unavailable</h1><p>We couldn’t load the latest stats. <a href="">Try again</a></p></main>
))
