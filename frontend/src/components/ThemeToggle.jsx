import { useState } from "react";

import { getTheme, saveTheme } from "../theme";

export default function ThemeToggle() {
  const [theme, setTheme] = useState(getTheme);
  const nextTheme = theme === "dark" ? "light" : "dark";
  const label = `Switch to ${nextTheme} mode`;

  function toggle() {
    saveTheme(nextTheme);
    setTheme(nextTheme);
  }

  return (
    <button type="button" className="theme-toggle" onClick={toggle} aria-label={label} title={label}>
      {theme === "dark" ? "☀" : "☾"}
    </button>
  );
}
