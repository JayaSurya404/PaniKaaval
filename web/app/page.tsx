"use client";
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import {
  Snowflake,
  LayoutGrid,
  History,
  Play,
  ArrowLeft,
  MapPin,
  ArrowUpRight,
  ChevronRight,
  Clock3,
  Sprout,
  Leaf,
  Carrot,
  Flower2,
  CloudSun,
  ThermometerSnowflake,
  TriangleAlert,
  Wind,
  Cloud,
  CalendarDays,
  ScanEye,
  Send,
  Check,
  Languages,
  CirclePlay,
  ChartNoAxesCombined,
  RotateCcw,
  Radio,
  LoaderCircle,
} from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
  ReferenceArea,
  ReferenceLine,
} from "recharts";
import {
  Farm,
  Detail,
  Hour,
  Level,
  Report,
  Archive,
  Result,
  api,
  stage,
  title,
  colors,
  windowText,
  stamp,
  stale,
  shortDate,
} from "./types";
import Mountain from "./mountain";
const MapView = dynamic(() => import("./farm-map"), {
  ssr: false,
  loading: () => <Loading />,
});
function Loading() {
  return (
    <div className="empty">
      <LoaderCircle className="spin" /> Loading…
    </div>
  );
}
function ErrorBox() {
  return (
    <div className="empty">
      Couldn’t reach the frost service.{" "}
      <button className="link" onClick={() => location.reload()}>
        Retry
      </button>
    </div>
  );
}
function Badge({ level }: { level: Level }) {
  return (
    <span className={"badge " + level}>
      <i />
      {title(level)}
    </span>
  );
}
function Crop({ crop }: { crop: string }) {
  const Icon =
    crop === "carrot"
      ? Carrot
      : crop === "tea"
        ? Leaf
        : crop === "tomato"
          ? Flower2
          : Sprout;
  return (
    <span className={"crop " + crop}>
      <Icon size={21} />
    </span>
  );
}
function Heading({ name, sub }: { name: string; sub: string }) {
  return (
    <div className="heading">
      <h2>{name}</h2>
      <small>{sub}</small>
    </div>
  );
}
function Overview({ farms }: { farms: Farm[] }) {
  const current = farms.filter(
    (f) => f.last_risk && f.last_risk.usable && !stale(f),
  );
  const elevated = current.filter((f) =>
    ["HIGH", "SEVERE"].includes(f.last_risk!.level),
  ).length;
  const low = current.length
    ? Math.min(...current.map((f) => f.last_risk!.minimum))
    : null;
  const cold = current.find((f) => f.last_risk?.minimum === low);
  const asof = current
    .map((f) => f.last_checked_at!)
    .sort()
    .at(-1);
  return (
    <>
      <section className="hero">
        <Mountain />
        <div className="intro">
          <div className="eyebrow">
            <MapPin /> Nilgiris, Tamil Nadu
          </div>
          <h1>Frost watch</h1>
          <p>
            {!current.length
              ? "Waiting for fresh forecasts"
              : elevated
                ? elevated +
                  (elevated === 1 ? " farm" : " farms") +
                  " at high or severe risk tonight."
                : current.length === farms.length
                  ? "No high-risk farms tonight."
                  : "Some forecasts need an update."}{" "}
            <span>Checks every 3 hours.</span>
          </p>
        </div>
      </section>
      <div className="stats">
        {[
          [
            Sprout,
            "Farms monitored",
            String(farms.length),
            farms.filter((f) => f.demo).length + " demo farms",
          ],
          [
            TriangleAlert,
            "High or severe",
            String(elevated),
            current.length + " current forecasts",
          ],
          [
            ThermometerSnowflake,
            "Coldest forecast",
            low === null ? "—" : low + "°C",
            cold?.name || "Tonight",
          ],
          [
            Clock3,
            "Last check",
            asof ? stamp(asof).slice(-5) : "—",
            asof ? stamp(asof).split(",")[0] + " · IST" : "Waiting",
          ],
        ].map(([I, label, v, caption]) => {
          const Icon = I as typeof Sprout;
          return (
            <article key={String(label)}>
              <div className="symbol">
                <Icon />
              </div>
              <div>
                <small>{String(label)}</small>
                <strong>{String(v)}</strong>
                <em>{String(caption)}</em>
              </div>
            </article>
          );
        })}
      </div>
      {!farms.length ? (
        <div className="empty">
          No active farms. Register with /start on Telegram.
        </div>
      ) : (
        <div className="grid">
          <section className="card mapcard">
            <Heading name="Risk map" sub="Approximate locations" />
            <MapView farms={farms} />
            <div className="legend">
              {Object.entries(colors).map(([k, c]) => (
                <span key={k}>
                  <i style={{ background: c }} />
                  {title(k)}
                </span>
              ))}
            </div>
          </section>
          <section className="card">
            <Heading name="Farms" sub="Night minimum" />
            <div className="farms">
              {farms.map((f) => (
                <a className="farm" key={f.id} href={"#farm/" + f.id}>
                  <Crop crop={f.crop} />
                  <div>
                    <b>{f.name}</b>
                    <small>
                      {title(f.crop)} · {stage(f.stage)}
                    </small>
                  </div>
                  <strong>
                    {f.last_risk ? f.last_risk.minimum + "°C" : "—"}
                  </strong>
                  {!f.last_risk || !f.last_risk.usable || stale(f) ? (
                    <small>Pending</small>
                  ) : (
                    <Badge level={f.last_risk.level} />
                  )}
                  <ChevronRight />
                </a>
              ))}
            </div>
            <a className="replay-note" href="#replay">
              <CirclePlay />
              <div>
                <b>Replay a frost night</b>
                <small>Ooty · 19–20 Jan 2023</small>
              </div>
              <ArrowUpRight />
            </a>
          </section>
        </div>
      )}
    </>
  );
}
function Chart({ hours, r }: { hours: Hour[]; r: Report }) {
  const data = hours.map((h, x) => ({ ...h, x }));
  const win = r.window?.map((t) => hours.findIndex((h) => h.time === t));
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%" minWidth={1}>
        <AreaChart
          data={data}
          margin={{ left: -15, right: 20, top: 14, bottom: 0 }}
        >
          <defs>
            <linearGradient id="temp" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#2488ed" stopOpacity=".27" />
              <stop offset="1" stopColor="#2488ed" stopOpacity=".01" />
            </linearGradient>
          </defs>
          <CartesianGrid vertical={false} strokeDasharray="4 5" />
          <XAxis
            dataKey="x"
            type="number"
            domain={[0, "dataMax"]}
            tickFormatter={(n) => hours[n]?.time.slice(11) || ""}
            ticks={hours
              .map((_, i) => i)
              .filter((n) => n % (hours.length > 18 ? 6 : 2) === 0)}
            minTickGap={16}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            domain={[
              (min: number) => Math.floor(Math.min(r.threshold, min) - 1),
              "dataMax+2",
            ]}
            tickLine={false}
            axisLine={false}
            unit="°"
          />
          <Tooltip
            content={({ active, payload }) => {
              const d = payload?.[0]?.payload as Hour;
              return active && d ? (
                <div className="tip">
                  {shortDate(d.time)} · {d.time.slice(11)} IST
                  <br />
                  <b>{d.temperature_2m}°C</b> · {d.wind_speed_10m} m/s wind
                </div>
              ) : null;
            }}
          />
          {win && win[0] >= 0 && (
            <ReferenceArea
              x1={win[0]}
              x2={win[1] < 0 ? hours.length - 1 : win[1]}
              fill="#ffb14b"
              fillOpacity={0.25}
            />
          )}
          <ReferenceLine
            y={r.threshold}
            stroke="#b04f11"
            strokeDasharray="5 5"
          />
          <Area
            type="monotone"
            dataKey="temperature_2m"
            stroke="#1473cb"
            strokeWidth={2.5}
            fill="url(#temp)"
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
const factorNames: Record<string, string> = {
  temperature: "Minimum temperature",
  cloud: "Cloud cover",
  wind: "Wind speed",
  dew_point: "Dew point gap",
  humidity: "Humidity",
  duration: "Time below threshold",
};
function Factors({ r }: { r: Report }) {
  return (
    <div className="factors">
      {Object.entries(r.factors).map(([k, v]) => (
        <div key={k}>
          <span>{factorNames[k]}</span>
          <b>
            {v > 0 ? "+" : ""}
            {v}
          </b>
        </div>
      ))}
      <small>
        Score capped at 0–100. Confidence describes data quality and lead time.
      </small>
    </div>
  );
}
function HistoryList({ details }: { details: Detail[] }) {
  const entries = details
    .flatMap((f) => f.alerts.map((a) => ({ ...a, f })))
    .sort((a, b) => (b.sent_at || "").localeCompare(a.sent_at || ""));
  return (
    <section className="card history">
      <Heading name="Alert history" sub={entries.length + " records"} />
      {!entries.length ? (
        <div className="empty">
          No alerts recorded yet. <a href="#replay">Run a replay</a>
        </div>
      ) : (
        entries.map((a) => (
          <details key={a.f.id + a.night_key}>
            <summary>
              <Badge level={a.level} />
              <b>{a.f.name}</b>
              <small>
                {a.sent_at ? stamp(a.sent_at) + " IST" : "Delivery unconfirmed"}
              </small>
              <span>{title(a.delivery_status)}</span>
              <ChevronRight />
            </summary>
            <p className="pre">{a.message_local}</p>
            {a.message_en !== a.message_local && (
              <p className="pre">{a.message_en}</p>
            )}
          </details>
        ))
      )}
    </section>
  );
}
function DetailPage({ farm }: { farm: Detail }) {
  const [n, setN] = useState(0);
  const r = farm.reports[n];
  const h = farm.forecast.find((h) => h.time === r?.coldest_at);
  return (
    <>
      <a href="#" className="back">
        <ArrowLeft />
        All farms
      </a>
      <div className="title">
        <div>
          <div className="eyebrow">
            <Sprout />
            {farm.demo ? "Demo farm" : "Registered farm"}
          </div>
          <h1>{farm.name}</h1>
          <p>
            {title(farm.crop)} · {stage(farm.stage)}
          </p>
        </div>
        <select
          aria-label="Select night"
          value={n}
          onChange={(e) => setN(+e.target.value)}
        >
          {farm.reports.map((x, i) => (
            <option key={x.night_date} value={i}>
              Night of {shortDate(x.night_date)}
            </option>
          ))}
        </select>
      </div>
      {stale(farm) && (
        <p className="warn">
          Forecast unavailable or older than four hours. Check the latest
          conditions before acting.
        </p>
      )}
      {r ? (
        <div className="grid detail">
          <section className="card">
            <Heading name="48-hour temperature" sub="Local time · IST" />
            <div className="reading">
              <b>
                <ThermometerSnowflake />
                {r.minimum}°C low
              </b>
              <span>
                <Cloud />
                {h?.cloud_cover ?? "—"}% cloud
              </span>
              <span>
                <Wind />
                {h?.wind_speed_10m ?? "—"} m/s
              </span>
            </div>
            <Chart hours={farm.forecast} r={r} />
            <div className="legend">
              <span>– – {r.threshold}°C crop threshold</span>
              <span>
                <i style={{ background: "#f8ba5f" }} />
                {windowText(r)}
              </span>
            </div>
          </section>
          <section className="card">
            <Heading
              name="Risk breakdown"
              sub={
                stale(farm)
                  ? "Stale forecast"
                  : title(r.confidence) + " confidence"
              }
            />
            <div className="score">
              <strong>
                {r.score}
                <small>/100</small>
              </strong>
              <Badge level={r.level} />
            </div>
            <Factors r={r} />
          </section>
        </div>
      ) : (
        <p className="empty">Waiting for forecast data.</p>
      )}
      <HistoryList details={[farm]} />
    </>
  );
}
function Replay({ paired }: { paired: boolean }) {
  const [lang, setLang] = useState("ta"),
    [archive, setArchive] = useState<Archive>(),
    [result, setResult] = useState<Result>(),
    [step, setStep] = useState(-1),
    [err, setErr] = useState(""),
    [busy, setBusy] = useState(false),
    [showEn, setShowEn] = useState(false);
  useEffect(() => {
    api<Archive>("/replay")
      .then(setArchive)
      .catch(() => setErr("Archive unavailable"));
  }, []);
  const run = async (send = false) => {
    setBusy(true);
    setErr("");
    setShowEn(false);
    if (!send) {
      setResult(undefined);
      setStep(0);
    }
    try {
      const res = await api<Result>("/replay/run", {
        language: lang,
        simulate: !send,
        send_to_telegram: send,
      });
      setResult(res);
      if (!send) {
        for (let i = 1; i <= 5; i++) {
          await new Promise((r) =>
            setTimeout(
              r,
              window.matchMedia("(prefers-reduced-motion: reduce)").matches
                ? 0
                : 570,
            ),
          );
          setStep(i);
        }
      }
    } catch {
      setErr(
        "Could not complete replay. Check the local service and try again.",
      );
    } finally {
      setBusy(false);
    }
  };
  const r = result?.report;
  if (!archive) return err ? <ErrorBox /> : <Loading />;
  const night = archive.hours.slice(0, 13);
  const steps = [
    [CloudSun, "Historical weather", "Open-Meteo · 12 overnight hours"],
    [
      ChartNoAxesCombined,
      "Crop risk",
      r
        ? r.score + "/100 · " + r.level + " · tomato seedling"
        : "Tomato · seedling",
    ],
    [
      ScanEye,
      "Alert check",
      result?.eligible
        ? "Eligible · first warning of this night"
        : "Check threshold and previous alerts",
    ],
    [
      Languages,
      "Crop advice",
      result
        ? result.sources.agent + " · " + result.sources.translation
        : "Three actions in your language",
    ],
    [
      Send,
      "Message",
      result?.delivery === "sent"
        ? "Sent to paired Telegram chat"
        : result?.delivery === "simulated"
          ? "Simulated delivery · recorded in history"
          : result && result.delivery !== "preview"
            ? "Telegram delivery · " + result.delivery
            : "Preview only · no message sent",
    ],
  ] as const;
  return (
    <>
      <a href="#" className="back">
        <ArrowLeft />
        Overview
      </a>
      <div className="title">
        <div>
          <div className="eyebrow">
            <CalendarDays />
            19–20 January 2023 · Ooty
          </div>
          <h1>Replay a frost night</h1>
          <p>Historical weather · field frost unconfirmed</p>
        </div>
        <div className="controls">
          <select
            aria-label="Alert language"
            disabled={busy}
            value={lang}
            onChange={(e) => {
              setLang(e.target.value);
              setStep(-1);
              setResult(undefined);
              setErr("");
            }}
          >
            <option value="ta">தமிழ் · Tamil</option>
            <option value="hi">हिन्दी · Hindi</option>
            <option value="en">English</option>
          </select>
          <button className="primary" disabled={busy} onClick={() => run()}>
            {busy ? (
              <LoaderCircle className="spin" />
            ) : result ? (
              <RotateCcw />
            ) : (
              <Play />
            )}
            {busy ? "Running…" : result ? "Replay again" : "Run replay"}
          </button>
        </div>
      </div>
      {err && (
        <p role="alert" className="warn">
          {err}
        </p>
      )}
      <div className="grid replay">
        <section className="card">
          <Heading name="From forecast to alert" sub="Simulated clock · IST" />
          <ol>
            {steps.map(([Icon, name, value], i) => (
              <li
                key={name}
                className={step > i ? "done" : step === i ? "active" : ""}
              >
                <div>
                  <Icon />
                </div>
                <div>
                  <b>{name}</b>
                  <small>
                    {step >= i
                      ? value
                      : [
                          "Ooty · Open-Meteo archive",
                          "Tomato · seedling",
                          "Check previous warnings",
                          "Three actions for this crop",
                          "Preview in Telegram format",
                        ][i]}
                  </small>
                </div>
                {step > i ? (
                  <Check />
                ) : step === i ? (
                  <LoaderCircle className="spin" />
                ) : null}
              </li>
            ))}
          </ol>
          {r && step >= 2 && (
            <details className="more">
              <summary>
                Why {r.score}/100? <ChevronRight />
              </summary>
              <Factors r={r} />
            </details>
          )}
        </section>
        <section className="card phone">
          <div className="telegram">
            <div>
              <Send />
            </div>
            <div>
              <b>PaniKaaval</b>
              <small>
                Telegram preview ·{" "}
                {result?.delivery === "sent" ? "delivered" : result?.delivery || "simulated"}
              </small>
            </div>
          </div>
          <div className="chat" aria-live="polite">
            {r && step >= 5 ? (
              <div className="bubble">
                <div className="row">
                  <Badge level={r.level} />
                  <b>{r.score}/100</b>
                </div>
                <p className="pre" lang={showEn ? "en" : lang}>
                  {showEn ? result.message_en : result.message_local}
                </p>
                <small>Replay · {title(r.confidence)} confidence</small>
              </div>
            ) : (
              <div className="placeholder">
                <Snowflake />
                <b>Ooty · Tomato seedlings</b>
                <p>
                  {busy
                    ? "Preparing your warning…"
                    : "Run the replay to see the translated alert."}
                </p>
              </div>
            )}
          </div>
          {result && step === 5 && (
            <div className="controls actions">
              {lang !== "en" && (
                <button className="link" onClick={() => setShowEn(!showEn)}>
                  {showEn ? "Show local language" : "Show English"}
                </button>
              )}
              {paired && (
                <button
                  className="primary"
                  disabled={busy || result.delivery === "sent"}
                  onClick={() => run(true)}
                >
                  <Send />
                  {result.delivery === "sent"
                    ? "Sent to Telegram"
                    : "Send to my Telegram"}
                </button>
              )}
              {!paired && (
                <small>Pair a test chat to enable real delivery.</small>
              )}
            </div>
          )}
          {result &&
            ["unknown", "duplicate", "failed"].includes(result.delivery) && (
              <p role="alert" className="warn">
                Telegram delivery · {result.delivery}
              </p>
            )}
        </section>
      </div>
      <section className="card archive">
        <Heading
          name="Overnight temperature"
          sub="Open-Meteo · 2 m air temperature"
        />
        {r && step >= 2 ? (
          <>
            <Chart hours={night} r={r} />
            <div className="legend">
              <span>
                <i style={{ background: "#f8ba5f" }} />
                Risk window · {windowText(r)}
              </span>
              <span>Minimum {r.minimum}°C</span>
            </div>
          </>
        ) : (
          <div className="hourly">
            {night.map((h) => (
              <div key={h.time}>
                <small>{h.time.slice(11)}</small>
                <b>{h.temperature_2m}°</b>
              </div>
            ))}
          </div>
        )}
        <a className="source" href={archive.source}>
          View archive source <ArrowUpRight />
        </a>
      </section>
    </>
  );
}
export default function Home() {
  const [route, setRoute] = useState(""),
    [farms, setFarms] = useState<Farm[]>(),
    [details, setDetails] = useState<Detail[]>(),
    [failed, setFailed] = useState(false),
    [health, setHealth] = useState<{ mode?: string; paired?: boolean }>();
  useEffect(() => {
    function change() {
      setRoute(location.hash.slice(1));
      window.scrollTo(0, 0);
    }
    change();
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const [f, h] = await Promise.all([
          api<Farm[]>("/farms"),
          api<{ mode?: string; paired?: boolean }>("/health"),
        ]);
        const ds =
          route === "history"
            ? await Promise.all(f.map((a) => api<Detail>("/farms/" + a.id)))
            : route.startsWith("farm/")
              ? [
                  await api<Detail>(
                    "/farms/" + encodeURIComponent(route.slice(5)),
                  ),
                ]
              : [];
        if (active) {
          setFarms(
            f.sort(
              (a, b) =>
                (b.last_risk?.score || 0) - (a.last_risk?.score || 0) ||
                a.name.localeCompare(b.name),
            ),
          );
          setHealth(h);
          setDetails(ds);
          setFailed(false);
        }
      } catch {
        if (active) setFailed(true);
      }
    };
    setDetails(undefined);
    setFailed(false);
    load();
    const timer = setInterval(load, 60000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [route]);
  return (
    <>
      <header>
        <div className="shell nav">
          <a className="brand" href="#">
            <div>
              <Snowflake />
            </div>
            PaniKaaval
          </a>
          <nav>
            <a
              href="#"
              className={
                !["history", "replay"].includes(route) ? "selected" : ""
              }
            >
              <LayoutGrid />
              Overview
            </a>
            <a
              href="#history"
              className={route === "history" ? "selected" : ""}
            >
              <History />
              Alert history
            </a>
            <a href="#replay" className={route === "replay" ? "selected" : ""}>
              <Play />
              Frost replay
            </a>
          </nav>
          <span className="online">
            <i style={failed ? { background: "#c34419" } : {}} />
            {failed
              ? "Offline"
              : health?.mode === "local"
                ? "Local system"
                : health
                  ? "Connected"
                  : "Connecting"}
          </span>
        </div>
      </header>
      <main className="shell">
        {failed ? (
          <ErrorBox />
        ) : !farms || !details ? (
          <Loading />
        ) : route === "replay" ? (
          <Replay paired={!!health?.paired} />
        ) : route === "history" ? (
          <>
            <div className="title">
              <div>
                <div className="eyebrow">
                  <Radio />
                  Delivery log
                </div>
                <h1>Farm alerts</h1>
                <p>Recent warnings and simulated replays · IST</p>
              </div>
            </div>
            <HistoryList details={details} />
          </>
        ) : route.startsWith("farm/") && details[0] ? (
          <DetailPage key={details[0].id} farm={details[0]} />
        ) : (
          <Overview farms={farms} />
        )}
      </main>
      <footer className="shell">
        <span>
          Weather by <a href="https://open-meteo.com/">Open-Meteo</a> ·{" "}
          <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> ·{" "}
          <a href="https://www.openstreetmap.org/copyright">
            © OpenStreetMap contributors
          </a>
        </span>
        <span>Trial risk index · confirm actions with a local agronomist</span>
      </footer>
    </>
  );
}
