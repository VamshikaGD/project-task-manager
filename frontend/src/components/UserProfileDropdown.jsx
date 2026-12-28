import { useEffect, useRef, useState } from "react";
import { useAuth } from "../context/AuthContext";
import SwitchUserModal from "./SwitchUserModal";

export default function UserProfileDropdown() {
  const { user, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const [switching, setSwitching] = useState(false);
  const ref = useRef(null);
  useEffect(() => {
    const close = (event) => { if (!ref.current?.contains(event.target)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);
  if (!user) return null;
  const initials = user.name.split(/\s+/).map((part) => part[0]).join("").slice(0, 2).toUpperCase();
  return <div className="user-menu-wrap" ref={ref}><button type="button" className="user-menu-trigger" onClick={() => setOpen((value) => !value)} aria-expanded={open}><span className="topbar-avatar">{initials}</span><span className="user-menu-name">{user.name}</span><span className="user-menu-chevron">⌄</span></button>{open && <div className="user-dropdown"><div className="dropdown-person"><span className="topbar-avatar">{initials}</span><span><strong>{user.name}</strong><small>{user.email}</small></span></div><div className="dropdown-divider"/><a href="#/profile" onClick={() => setOpen(false)}>My Profile</a><button type="button" onClick={() => { setOpen(false); setSwitching(true); }}>Switch User</button><div className="dropdown-divider"/><button type="button" className="logout-option" onClick={() => { setOpen(false); signOut(); }}>Log out</button></div>}{switching && <SwitchUserModal onClose={() => setSwitching(false)}/>}</div>;
}
