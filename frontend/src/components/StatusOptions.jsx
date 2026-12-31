import { TASK_STATUSES } from "../taskStatus";

export default function StatusOptions() {
  return TASK_STATUSES.map(({ value, label }) => <option key={value} value={value}>{label}</option>);
}
