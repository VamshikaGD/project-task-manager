// Active employees and admins, as "Name (Designation)". The current assignee
// stays in the list even if their account was deactivated.
export default function AssigneeOptions({ employees, currentId }) {
  return employees
    .filter((employee) => employee.is_active || employee.id === currentId)
    .map(({ id, name, designation }) => (
      <option key={id} value={id}>{designation ? `${name} (${designation})` : name}</option>
    ));
}
