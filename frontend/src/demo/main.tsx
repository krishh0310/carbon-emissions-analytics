import { useState } from "react";
import { createRoot } from "react-dom/client";
import snapshot from "./ev_snapshot.json";
import "../index.css";

const DEFAULT_SHARE = 30;
const number = (n: number, digits = 2) => n.toLocaleString("en-IN", {
  minimumFractionDigits: digits, maximumFractionDigits: digits,
});
const signed = (n: number) => `${n < 0 ? "−" : n > 0 ? "+" : ""}${number(Math.abs(n))}`;
const mt = "MtCO₂e";

export function Walkthrough() {
  const [share, setShare] = useState(DEFAULT_SHARE);
  const road = snapshot.transport_per_pp * share;
  const power = snapshot.power_per_pp * share;
  const net = road + power;
  const offset = share > 0 && road < 0 ? -100 * power / road : null;
  const low = net - power * snapshot.sensitivity;
  const high = net + power * snapshot.sensitivity;
  const chart = [
    { label: "Road reduction", value: road, color: "bg-teal-700" },
    { label: "Added power", value: power, color: "bg-amber-600" },
    { label: "Net change", value: net, color: "bg-slate-700" },
  ];
  const max = 60 * Math.max(Math.abs(snapshot.transport_per_pp), snapshot.power_per_pp,
    Math.abs(snapshot.power_per_pp + snapshot.transport_per_pp));

  return <div className="min-h-screen bg-[#f1f6f6] text-[#102d37]">
    <header className="border-b border-[#cadae0] bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-5 py-4">
        <a href="../" className="font-semibold">CarbonScope India</a>
        <a href="#method" className="text-sm font-medium text-teal-800 underline underline-offset-4">Sources and method</a>
      </div>
    </header>
    <main className="mx-auto grid max-w-6xl gap-7 px-5 py-8 sm:py-12">
      <section aria-labelledby="question" className="max-w-4xl">
        <p className="mb-3 text-sm font-semibold text-teal-800">Maharashtra / {snapshot.year} EV scenario</p>
        <h1 id="question" className="text-3xl font-semibold leading-tight tracking-tight sm:text-5xl">How much of the road emissions saved by EVs comes back as power emissions?</h1>
        <p className="mt-4 max-w-2xl text-base text-slate-700">Compare electric road travel with a business-as-usual emissions forecast for {snapshot.year}, using data through {snapshot.cutoff}.</p>
      </section>
      <section aria-labelledby="assumption" className="grid gap-6 border-y border-[#cadae0] py-6 md:grid-cols-[1fr_1.6fr]">
        <div className="rounded-xl bg-[#173842] p-5 text-white sm:p-6">
          <label id="assumption" htmlFor="ev-share" className="text-lg font-semibold">Road activity shifted to EVs</label>
          <div className="my-3 tabular-nums text-5xl font-semibold" aria-hidden="true">{share}%</div>
          <input id="ev-share" className="w-full accent-amber-300" type="range" min={0} max={60} step={1}
            value={share} aria-valuetext={`${share} percent`} aria-describedby="assumption-help"
            onChange={(event) => setShare(event.currentTarget.valueAsNumber)} />
          <div className="flex justify-between text-sm text-teal-100"><span>0%</span><span>60%</span></div>
          <p id="assumption-help" className="my-4 text-sm leading-relaxed text-teal-50">The share of modeled road activity electrified by {snapshot.year}. Other scenario levers are set to zero.</p>
          <button type="button" onClick={() => setShare(DEFAULT_SHARE)}
            className="rounded-md border border-teal-100 px-3 py-2 text-sm hover:bg-white/10">Reset to {DEFAULT_SHARE}%</button>
        </div>
        <div className="grid content-start gap-3 rounded-xl border border-[#cadae0] bg-white p-5 sm:p-6">
          <h2 className="font-semibold">Power offset in {snapshot.year}</h2>
          <p role="status" className="text-xl font-medium text-slate-800">
            {offset === null ? "No road reduction at this setting." : <><strong className="font-semibold text-teal-800">{number(offset, 1)}%</strong> of modeled road savings returned as power emissions.</>}
          </p>
          <div aria-hidden="true" className="grid gap-2">
            {chart.map(({ label, value, color }) => <div key={label} className="grid grid-cols-[6.8rem_1fr_4.6rem] items-center gap-1 text-xs sm:text-sm">
              <span>{label}</span>
              <div className="relative h-5 bg-[#eff4f5]">
                <div className="absolute left-1/2 h-full border-l border-slate-400" />
                <div className={`absolute top-1 h-3 ${color}`} style={{
                  width: `${50 * Math.abs(value) / max}%`, left: `${value < 0 ? 50 - 50 * Math.abs(value) / max : 50}%`,
                }} />
              </div>
              <span className="text-right tabular-nums">{signed(value)}</span>
            </div>)}
          </div>
          <p className="text-xs text-slate-600">Changes in {mt} relative to the baseline.</p>
          <p className="border-t border-[#cadae0] pt-3 text-sm text-slate-700">Net change ranges from <strong>{signed(low)} to {signed(high)} {mt}</strong> when the grid factor varies by ±20%. This is an assumed sensitivity range.</p>
        </div>
      </section>
      <section aria-labelledby="comparison" className="grid gap-3">
        <h2 id="comparison" className="text-xl font-semibold">{snapshot.year} baseline and scenario</h2>
        <table className="w-full border-y border-[#cadae0] bg-white text-sm tabular-nums">
          <caption className="sr-only">Modeled emissions in {mt}</caption>
          <thead className="text-slate-700"><tr>
            <th className="p-2 text-left sm:p-3" scope="col">{mt}</th>
            <th className="p-2 text-right sm:p-3" scope="col">Baseline</th>
            <th className="p-2 text-right sm:p-3" scope="col">Scenario</th>
            <th className="p-2 text-right sm:p-3" scope="col">Change</th>
          </tr></thead>
          <tbody>{[
            { label: "Transport", baseline: snapshot.transport_baseline, delta: road },
            { label: "Power", baseline: snapshot.power_baseline, delta: power },
            { label: "Combined", baseline: snapshot.transport_baseline + snapshot.power_baseline, delta: net },
          ].map(({ label, baseline, delta }) => <tr key={label} className="border-t border-[#cadae0]">
            <th className="p-2 text-left font-medium sm:p-3" scope="row">{label}</th>
            <td className="p-2 text-right sm:p-3">{number(baseline)}</td>
            <td className="p-2 text-right sm:p-3">{number(baseline + delta)}</td>
            <td className="p-2 text-right font-semibold sm:p-3">{signed(delta)}</td>
          </tr>)}</tbody>
        </table>
      </section>
      <section id="method" aria-labelledby="sources" className="grid gap-3 border-t border-[#cadae0] pt-5 text-sm leading-relaxed text-slate-700">
        <h2 id="sources" className="text-xl font-semibold text-[#102d37]">Sources and method</h2>
        <p>Road savings equal the transport forecast × the road share ({number(snapshot.road_share * 100, 1)}%) × the EV activity share. The road share uses 2024 road CO₂ divided by transport CO₂.</p>
        <p>Added power emissions equal the road savings × {number(snapshot.grid_factor, 3)} tCO₂/MWh ÷ ({number(snapshot.fuel_factor)} tCO₂/MWh of fuel × {snapshot.ev_efficiency_ratio} EV efficiency multiplier). The CEA factor describes Maharashtra’s covered generation in FY {snapshot.cea_fiscal_year_start}–{String(snapshot.cea_fiscal_year_start + 1).slice(-2)}. Marginal generation, charging times and upstream vehicle emissions fall outside this calculation.</p>
        <p>The baseline uses reconciled statistical forecasts built on EDGAR 2025 state estimates from area-weighted grid cells. City views in the full app use buffer proxies with confidence tiers. The EV response uses the assumptions above.</p>
        <p className="flex flex-wrap gap-4 text-teal-800">
          <a className="underline" href="https://edgar.jrc.ec.europa.eu/report_2025">EDGAR 2025</a>
          <a className="underline" href="https://www.cea.nic.in/cdm-co2-baseline-view?lang=en&mappingId=234">CEA Baseline Database</a>
        </p>
        <details>
          <summary className="cursor-pointer font-medium">Snapshot {snapshot.id}</summary>
          <p className="mt-2">{snapshot.model} run {snapshot.training_run}. Historical cutoff {snapshot.cutoff}.</p>
          <dl className="mt-2 space-y-2">{Object.entries(snapshot.sha256).map(([file, digest]) => <div key={file}>
            <dt className="font-medium">{file}</dt><dd className="break-all font-mono text-xs">{digest}</dd>
          </div>)}</dl>
        </details>
      </section>
    </main>
  </div>;
}

createRoot(document.getElementById("root")!).render(<Walkthrough />);
