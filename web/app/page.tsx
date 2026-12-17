import { getMatchdays, getStandings } from "@/lib/api";
import { HowItWorks } from "./how-it-works";
import { Results } from "./results";
import { StandingsTable } from "./standings-table";

// La página se guarda una hora. Si la API falla al renovarla, sigue la última versión buena.
export const revalidate = 3600;

const REPOSITORY = "https://github.com/TorricoFranco/estadisticas-serverless";

export default async function Page() {
  const standings = await getStandings();
  const matchdays = await getMatchdays();
  const matchCount = matchdays.flatMap((m) => m.days).reduce((n, d) => n + d.matches.length, 0);

  return (
    <>
      <header className="masthead">
        <div className="wrap">
          <h1>Apertura 2025</h1>
          <p className="lead">
            Los {matchCount} partidos de la fase regular del torneo argentino. Los datos salen de una API
            serverless que corre en AWS.
          </p>
          <nav aria-label="Secciones">
            <a href="#tabla">Tabla</a>
            <a href="#resultados">Resultados</a>
            <a href="#como-funciona">Cómo funciona</a>
            <a href={REPOSITORY}>Código en GitHub</a>
          </nav>
        </div>
      </header>
      <main className="wrap">
        <div className="board">
          <StandingsTable standings={standings} />
          <Results matchdays={matchdays} />
        </div>
        <HowItWorks repository={REPOSITORY} />
      </main>
      <footer className="wrap">
        <p>
          Resultados de{" "}
          <a href="https://github.com/openfootball/football.json">openfootball</a>, en dominio
          público.
        </p>
      </footer>
    </>
  );
}
