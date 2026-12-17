"use client";

import { useState } from "react";
import type { Match, Matchday } from "@/lib/api";

export function Results({ matchdays }: { matchdays: Matchday[] }) {
  const [index, setIndex] = useState(matchdays.length - 1);
  const matchday = matchdays[index];

  return (
    <section id="resultados" aria-labelledby="resultados-titulo">
      <h2 id="resultados-titulo">Resultados</h2>
      <div className="picker">
        <button type="button" onClick={() => setIndex(index - 1)} disabled={index === 0}>
          Anterior
        </button>
        <select
          aria-label="Elegir fecha"
          value={index}
          onChange={(event) => setIndex(Number(event.target.value))}
        >
          {matchdays.map((option, position) => (
            <option key={option.number} value={position}>
              Fecha {option.number}
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={() => setIndex(index + 1)}
          disabled={index === matchdays.length - 1}
        >
          Siguiente
        </button>
      </div>
      <div aria-live="polite">
        {matchday.days.map((day) => (
          <div key={day.label} className="day">
            <h3>{day.label}</h3>
            <ul>
              {day.matches.map((match) => (
                <Result key={match.id} match={match} />
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}

function Result({ match }: { match: Match }) {
  const { home, away, homeGoals, awayGoals, summary } = match;
  return (
    <li>
      <div className="score">
        <span className={homeGoals > awayGoals ? "winner" : undefined}>{home}</span>
        <b>
          {homeGoals}
          <i aria-hidden="true">–</i>
          {awayGoals}
        </b>
        <span className={awayGoals > homeGoals ? "winner" : undefined}>{away}</span>
      </div>
      <p>{summary ?? "El resumen se está generando."}</p>
    </li>
  );
}
