import data from "../../fixtures/ooty.json";

export default function Archive() {
  const night = data.hours.slice(0, 12);
  return <main className="min-h-screen bg-sky-50 text-slate-900 p-8">
    <article className="mx-auto max-w-xl space-y-6">
      <h1 className="text-3xl font-bold">PaniKaaval</h1>
      <h2 className="text-xl">Ooty · 19–20 January 2023</h2>
      <p>{data.note}</p>
      <table className="w-full text-left tabular-nums">
        <thead><tr><th>IST</th><th>Air °C</th><th>Cloud %</th><th>Wind m/s</th></tr></thead>
        <tbody>{night.map(h => <tr key={h.time} className="border-t border-sky-200">
          <td className="py-2">{h.time.slice(11)}</td><td>{h.temperature_2m}</td>
          <td>{h.cloud_cover}</td><td>{h.wind_speed_10m}</td>
        </tr>)}</tbody>
      </table>
      <a className="underline" href={data.source}>{data.credit}</a>
    </article>
  </main>;
}
