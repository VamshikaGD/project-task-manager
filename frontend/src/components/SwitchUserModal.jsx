import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import PasswordInput from "./PasswordInput";

export default function SwitchUserModal({ onClose }) {
  const { changeUser } = useAuth();
  const [confirmed, setConfirmed] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      const user = await changeUser({ email, password, remember_me: remember });
      window.location.hash = user.role === "admin" ? "#/dashboard" : "#/employee/dashboard";
      onClose();
    } catch (requestError) { setError(requestError.message); }
    finally { setBusy(false); }
  }

  return <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><section className="switch-modal"><button type="button" className="modal-close" onClick={onClose}>×</button>{!confirmed ? <><p className="eyebrow">SWITCH ACCOUNT</p><h2>Continue as another user?</h2><p>Your current session will end and its account data will be cleared from this view. Enter another email address and password to continue.</p><div className="modal-actions"><button className="button-quiet" onClick={onClose}>Cancel</button><button onClick={() => setConfirmed(true)}>Continue</button></div></> : <><p className="eyebrow">SIGN IN TO A DIFFERENT ACCOUNT</p><h2>Enter account details</h2><form className="login-form switch-form" onSubmit={submit}><label>Email address<input type="text" autoComplete="off" value={email} onChange={(event) => setEmail(event.target.value)} required autoFocus /></label><label>Password<PasswordInput autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label><label className="remember-option"><input type="checkbox" checked={remember} onChange={(event) => setRemember(event.target.checked)} />Remember this session</label>{error && <p className="login-error" role="alert">{error}</p>}<div className="modal-actions"><button type="button" className="button-quiet" onClick={() => setConfirmed(false)}>Back</button><button disabled={busy}>{busy ? "Switching…" : "Switch account"}</button></div></form></>}</section></div>;
}
