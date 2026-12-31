import Icon from "./Icon";

// color is one of the "stat-..." classes in dashboardStyles.css.
export default function StatCard({ label, value, icon, color, href }) {
  return (
    <a className={`stat-card stat-${color}`} href={href}>
      <span className="stat-icon"><Icon name={icon} size={22} /></span>
      <span>
        <strong>{value}</strong>
        <span>{label}</span>
      </span>
    </a>
  );
}
