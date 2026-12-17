const STEPS = [
  {
    service: "S3",
    title: "Se sube un CSV por fecha",
    text: "Va directo al bucket, con una URL firmada que vence a los 5 minutos y limita el tamaño a 1 MB.",
  },
  {
    service: "Lambda",
    title: "Se valida el archivo completo",
    text: "Si una fila está mal, no se guarda ningún partido y queda un reporte con la línea y el motivo.",
  },
  {
    service: "DynamoDB y SQS",
    title: "Se guardan los partidos",
    text: "Cada partido nuevo deja un mensaje en una cola. Subir dos veces el mismo archivo no duplica nada.",
  },
  {
    service: "Lambda",
    title: "Se escribe el resumen",
    text: "Otra función toma cada mensaje. Si falla tres veces, el mensaje va a una cola de errores y avisa una alarma.",
  },
  {
    service: "EventBridge",
    title: "Se calcula la tabla",
    text: "Corre una vez por día y también se puede lanzar a mano después de una carga.",
  },
  {
    service: "API Gateway",
    title: "Esta página lee la API",
    text: "Pide los partidos y la tabla desde el servidor y guarda la respuesta una hora.",
  },
];

export function HowItWorks({ repository }: { repository: string }) {
  return (
    <section id="como-funciona" aria-labelledby="como-funciona-titulo">
      <h2 id="como-funciona-titulo">Cómo funciona</h2>
      <p className="lead">
        Cada resultado de arriba entró en un archivo CSV y pasó por este recorrido. No hay
        servidores prendidos esperando: cada pieza corre solo cuando la llaman.
      </p>
      <ol className="steps">
        {STEPS.map((step) => (
          <li key={step.title}>
            <span className="service">{step.service}</span>
            <h3>{step.title}</h3>
            <p>{step.text}</p>
          </li>
        ))}
      </ol>
      <p className="more">
        La infraestructura está escrita en Python con AWS CDK. GitHub Actions corre las pruebas y
        despliega sin guardar claves de AWS. Podés ver{" "}
        <a href={repository}>el código</a>,{" "}
        <a href={`${repository}/blob/main/docs/openapi.yaml`}>el contrato de la API</a> y{" "}
        <a href={`${repository}/blob/main/ERS.md`}>los requisitos y decisiones</a>.
      </p>
    </section>
  );
}
