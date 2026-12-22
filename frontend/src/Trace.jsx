const LABELS = {
  query_sales_db: "Queried the sales database",
  search_playbooks: "Searched the playbooks",
  create_ticket: "Opened a ticket",
};

function Rows({ output }) {
  const { columns, rows } = output;
  if (!columns || !rows) return null;
  return (
    <div className="table-wrap">
      <table>
        <thead><tr>{columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
        <tbody>
          {rows.slice(0, 8).map((r, i) => (
            <tr key={i}>{r.map((v, j) => <td key={j}>{String(v)}</td>)}</tr>
          ))}
        </tbody>
      </table>
      {rows.length > 8 && <p className="more">+ {rows.length - 8} more rows</p>}
    </div>
  );
}

export default function Trace({ calls }) {
  if (calls.length === 0) return null;
  return (
    <details className="trace">
      <summary>
        <span>How I found this</span>
        <span className="count">{calls.length} step{calls.length > 1 ? "s" : ""}</span>
      </summary>
      <ol className="steps">
        {calls.map((c, i) => (
          <li className={`step ${c.tool}`} key={i}>
            <p className="step-title">{LABELS[c.tool]}</p>
            {c.tool === "query_sales_db" && <pre>{c.input.sql}</pre>}
            {c.tool === "search_playbooks" && (
              <ul className="hits">
                {(c.output.results ?? []).map((h, k) => (
                  <li key={k}><span className="source">{h.source}</span>{h.text}</li>
                ))}
              </ul>
            )}
            {c.tool === "create_ticket" && !c.output.error && (
              <div className="ticket">
                <span className="ticket-id">{c.output.id}</span>
                <span>{c.output.team}</span>
                <span className={`prio ${c.output.priority}`}>{c.output.priority} priority</span>
              </div>
            )}
            {c.output.error && <p className="err">{c.output.error}</p>}
            {c.tool === "query_sales_db" && <Rows output={c.output} />}
          </li>
        ))}
      </ol>
    </details>
  );
}