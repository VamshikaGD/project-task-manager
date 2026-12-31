// The local date as "YYYY-MM-DD", the format used by the API and date inputs.
export function iso(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}
