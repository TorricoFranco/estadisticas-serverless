import type { Standing } from "@/lib/api";

const COLUMNS: { key: keyof Standing; short: string; name: string; secondary?: boolean }[] = [
  { key: "points", short: "Pts", name: "Puntos" },
  { key: "played", short: "PJ", name: "Partidos jugados" },
  { key: "won", short: "G", name: "Ganados", secondary: true },
  { key: "drawn", short: "E", name: "Empatados", secondary: true },
  { key: "lost", short: "P", name: "Perdidos", secondary: true },
  { key: "goals_for", short: "GF", name: "Goles a favor", secondary: true },
  { key: "goals_against", short: "GC", name: "Goles en contra", secondary: true },
  { key: "goal_difference", short: "DG", name: "Diferencia de goles" },
];

export function StandingsTable({ standings }: { standings: Standing[] }) {
  return (
    <section id="tabla" aria-labelledby="tabla-titulo">
      <h2 id="tabla-titulo">Tabla general</h2>
      <p className="note">
        Junta a los {standings.length} equipos. En el torneo real jugaron en dos zonas.
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">
              <abbr title="Posición">#</abbr>
            </th>
            <th scope="col" className="team">
              Equipo
            </th>
            {COLUMNS.map((column) => (
              <th key={column.key} scope="col" className={column.secondary ? "secondary" : undefined}>
                <abbr title={column.name}>{column.short}</abbr>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {standings.map((row) => (
            <tr key={row.team_id}>
              <td className="position">{row.position}</td>
              <th scope="row" className="team">
                {row.team}
              </th>
              {COLUMNS.map((column) => (
                <td
                  key={column.key}
                  className={
                    column.key === "points" ? "points" : column.secondary ? "secondary" : undefined
                  }
                >
                  {column.key === "goal_difference"
                    ? signed(row.goal_difference)
                    : row[column.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function signed(value: number): string {
  if (value === 0) return "0";
  return value > 0 ? `+${value}` : `−${-value}`;
}
