import { createContext, useContext } from 'react'

export const labels = { combined: 'Combined', regular: 'Regular season', playoffs: 'Playoffs' }
export type Scope = keyof typeof labels
export type Player = { id: string; name: string; active: number; jersey: string | null; role: string | null }
export type Stats = Record<string, number>
export type Period = {
  id: string; label: string; team: string; division: string; scope: Scope; start_year: number
  teamStats: Stats; boxes: number; hasStats: boolean; standing: Stats | null
}
export type Game = {
  id: string; day: string; clock: string; rink: string; season: string; side: string; opponent: string
  gf: number | null; ga: number | null; result: string; box: boolean; defaulted: boolean; status: string
}
export type Target = { id: string; stat: string; value: number; target: number; need: number }
export type Watch = Target & { priority: string; eta: number | null }
export type Achievement = { id: string; stat: string; target: number; day: string; game: string }
export type Summary = {
  totals: Record<string, Stats>; team: Stats; events: Achievement[]; watch: Watch[]
  movements: (Achievement & {action: string})[]
  chases: (Target & { action: string })[]; reports: Record<'pregame' | 'postgame' | 'full', string>
  records: Record<string, { value: number; holders: { id: string; detail: string }[] }>
  personal: Record<string, Stats>; opponents: Record<string, Stats>
}
export type Book = {
  periods: Period[]; players: Record<string, Player>; games: Game[]; updated: string
  reviews: Record<string, string>; eligible: string[]; scopes: Record<Scope, Summary>
  splits: Record<string, Record<string, Stats>>; latest: Game | null; upcoming: Game | null
}
export const Context = createContext<{ data: Book; scope: Scope; summary: Summary } | null>(null)
export const useBook = () => useContext(Context)!
export const name = (data: Book, id: string) => data.players[id]?.name ?? 'Raiders'
export const number = (n: number) => n.toLocaleString('en-CA')
export const date = (day: string) => new Date(day + 'T12:00:00').toLocaleDateString('en-CA', {
  month: 'short', day: 'numeric', year: 'numeric'
})
export const record = (s: Stats) => `${s.wins ?? 0}–${s.losses ?? 0}–${s.ties ?? 0}`
export const statNames: Record<string, string> = {
  games: 'Games', points: 'Points', goals: 'Goals', assists: 'Assists', pim: 'Penalty minutes',
  hats: 'Recorded hat tricks', seasons: 'Seasons', goalie_gp: 'Goalie games', wins: 'Wins', shutouts: 'Shutouts'
}
export const columns: Record<string, string> = {
  games: 'GP', goals: 'G', assists: 'A', points: 'PTS', ppg: 'P/GP', pim: 'PIM', seasons: 'Seasons',
  goalie_gp: 'GP', wins: 'W', shutouts: 'SO', hats: 'HT'
}
export function periodsFor(data: Book, scope: Scope) {
  return data.periods.filter(p => scope === 'combined' || p.scope === scope).reverse()
}
export function rank(id: string, stat: string, totals: Summary['totals']) {
  return 1 + Object.values(totals).filter(row => row[stat] > totals[id][stat]).length
}
