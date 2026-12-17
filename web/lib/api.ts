// Lee la API desde el servidor. El navegador no la llama: recibe la página ya armada.

const TOURNAMENT = { competition: "liga-profesional-apertura", season: "2025" };

export type Standing = {
  position: number;
  team: string;
  team_id: string;
  played: number;
  won: number;
  drawn: number;
  lost: number;
  goals_for: number;
  goals_against: number;
  goal_difference: number;
  points: number;
};

type ApiMatch = {
  match_id: string;
  matchday: number;
  match_date: string;
  home_team: string;
  away_team: string;
  home_goals: number;
  away_goals: number;
  summary: string | null;
};

export type Match = {
  id: string;
  home: string;
  away: string;
  homeGoals: number;
  awayGoals: number;
  summary: string | null;
};

export type Matchday = {
  number: number;
  days: { label: string; matches: Match[] }[];
};

export async function getStandings(): Promise<Standing[]> {
  const table = await get<{ items: Standing[] }>("tabla", {});
  return table.items;
}

export async function getMatchdays(): Promise<Matchday[]> {
  const matches: ApiMatch[] = [];
  let cursor: string | null = null;
  do {
    const page: { items: ApiMatch[]; next_cursor: string | null } = await get("partidos", {
      limit: "50",
      ...(cursor && { cursor }),
    });
    matches.push(...page.items);
    cursor = page.next_cursor;
  } while (cursor);
  return groupByMatchday(matches);
}

async function get<T>(path: string, params: Record<string, string>): Promise<T> {
  const base = process.env.API_URL;
  if (!base) throw new Error("Falta la variable de entorno API_URL (ver .env.example).");
  const response = await fetch(`${base}/${path}?${new URLSearchParams({ ...TOURNAMENT, ...params })}`);
  if (!response.ok) throw new Error(`La API respondió ${response.status} en /${path}.`);
  return response.json();
}

const dayFormat = new Intl.DateTimeFormat("es-AR", {
  weekday: "long",
  day: "numeric",
  month: "long",
  timeZone: "UTC",
});

// Las fechas se escriben acá, en el servidor, para que el navegador no las formatee distinto.
function groupByMatchday(matches: ApiMatch[]): Matchday[] {
  const sorted = matches.toSorted(
    (a, b) =>
      a.matchday - b.matchday ||
      a.match_date.localeCompare(b.match_date) ||
      a.home_team.localeCompare(b.home_team, "es"),
  );
  const matchdays: Matchday[] = [];
  for (const match of sorted) {
    let matchday = matchdays.at(-1);
    if (matchday?.number !== match.matchday) {
      matchday = { number: match.matchday, days: [] };
      matchdays.push(matchday);
    }
    const label = dayFormat.format(new Date(match.match_date));
    let day = matchday.days.at(-1);
    if (day?.label !== label) {
      day = { label, matches: [] };
      matchday.days.push(day);
    }
    day.matches.push({
      id: match.match_id,
      home: match.home_team,
      away: match.away_team,
      homeGoals: match.home_goals,
      awayGoals: match.away_goals,
      summary: match.summary,
    });
  }
  return matchdays;
}
