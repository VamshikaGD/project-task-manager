// "value" is saved in the database, "label" is shown on the page.
export const TASK_STATUSES = [
  { value: "Todo", label: "To Do" },
  { value: "In Progress", label: "In Progress" },
  { value: "Review", label: "Review" },
  { value: "Completed", label: "Completed" },
];

export function statusLabel(value) {
  return TASK_STATUSES.find((status) => status.value === value)?.label || value;
}

// "In Progress" becomes "in-progress", for CSS class names.
export function statusClass(value) {
  return value.toLowerCase().replace(" ", "-");
}
