import AccountCreateForm from "../components/AccountCreateForm";

export default function CreateEmployeePage() {
  return (
    <main>
      <header className="page-header">
        <div><p className="eyebrow">ADMIN</p><h1>Create employee</h1><p>Add an employee account with login credentials.</p></div>
      </header>
      <AccountCreateForm role="employee"/>
    </main>
  );
}
