import AccountCreateForm from "../components/AccountCreateForm";

export default function CreateAdminPage() {
  return (
    <main>
      <header className="page-header">
        <div><p className="eyebrow">ADMIN</p><h1>Create admin</h1><p>Add another administrator with login credentials.</p></div>
      </header>
      <AccountCreateForm role="admin"/>
    </main>
  );
}
