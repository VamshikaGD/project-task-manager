import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import App from "./App";
import { applyTheme, getTheme } from "./theme";
import "./theme.css";
import "./styles.css";
import "./featureStyles.css";
import "./authStyles.css";
import "./toastStyles.css";
import "./dashboardStyles.css";

// Set the saved theme before the first render, so the page does not flash.
applyTheme(getTheme());

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
