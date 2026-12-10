import { initialState } from "../core/session.mjs";

// Stage A has no transport. Only the core's initial phase can be presented.
document.getElementById("state").textContent =
  initialState.phase === "IDLE" ? "Без з’єднання" : "Стан недоступний";
