import { statusClass, statusLabel } from "../taskStatus";

// Each slice is a circle with one visible dash. pathLength makes the whole
// circle as long as the total, so a slice's length is simply its count.
export default function DonutChart({ rows }) {
  const total = rows.reduce((sum, row) => sum + row.count, 0);
  const visible = rows.filter((row) => row.count > 0);
  const gap = visible.length > 1 ? total * 0.008 : 0;
  let start = 0;
  const slices = visible.map((row) => {
    const slice = { ...row, start };
    start += row.count;
    return slice;
  });
  const percent = (count) => Math.round((count / total) * 100);

  return (
    <div className="donut">
      <svg viewBox="0 0 120 120" role="img" aria-label={`Tasks by status: ${rows.map((row) => `${statusLabel(row.status)} ${row.count}`).join(", ")}`}>
        <g transform="rotate(-90 60 60)">
          {slices.map((slice) => {
            const length = Math.max(slice.count - gap, slice.count / 2);
            return (
              <circle key={slice.status} className={`slice-${statusClass(slice.status)}`} cx="60" cy="60" r="48" pathLength={total} strokeDasharray={`${length} ${total - length}`} strokeDashoffset={-slice.start}>
                <title>{`${statusLabel(slice.status)}: ${slice.count} (${percent(slice.count)}%)`}</title>
              </circle>
            );
          })}
        </g>
        <text x="60" y="62" className="donut-total">{total}</text>
        <text x="60" y="77" className="donut-label">{total === 1 ? "task" : "tasks"}</text>
      </svg>
      <ul className="donut-legend">
        {rows.map((row) => (
          <li key={row.status}>
            <i className={`slice-${statusClass(row.status)}`} />
            <span>{statusLabel(row.status)}</span>
            <strong>{row.count}</strong>
            <small>{percent(row.count)}%</small>
          </li>
        ))}
      </ul>
    </div>
  );
}
