// ---------------------------------------------------------------------------
// Visitor counter configuration
// After "sam deploy", copy the "VisitorApiUrl" output and paste it below.
// Example: const API_URL = "https://abc123xyz.execute-api.us-east-1.amazonaws.com";
// ---------------------------------------------------------------------------
const API_URL = "YOUR_VISITOR_API_URL";

const badge = document.getElementById("visitor-badge");
const badgeText = document.getElementById("visitor-text");
const footerCount = document.getElementById("visitor-footer");

function isConfigured(url) {
  return typeof url === "string" && /^https:\/\//.test(url) && !url.includes("YOUR_VISITOR_API_URL");
}

function showCount(count) {
  const formatted = Number(count).toLocaleString();
  badgeText.textContent = `👀 ${formatted} visitor${Number(count) === 1 ? "" : "s"}`;
  footerCount.textContent = `Visitors: ${formatted}`;
  badge.classList.remove("offline");
}

function showFallback(message) {
  badgeText.textContent = message;
  footerCount.textContent = "Visitors: —";
  badge.classList.add("offline");
}

async function updateVisitorCount() {
  if (!isConfigured(API_URL)) {
    showFallback("Visitor counter not connected yet (set API_URL in app.js)");
    return;
  }

  // Count each browser session once: later page views in the same tab only read the count
  const alreadyCounted = sessionStorage.getItem("visitorCounted") === "true";
  const method = alreadyCounted ? "GET" : "POST";

  try {
    const response = await fetch(`${API_URL.replace(/\/$/, "")}/visitors`, {
      method,
      headers: { "Content-Type": "application/json" },
    });
    if (!response.ok) throw new Error(`API responded with ${response.status}`);

    const data = await response.json();
    if (typeof data.count !== "number") throw new Error("Unexpected API response");

    sessionStorage.setItem("visitorCounted", "true");
    showCount(data.count);
  } catch (error) {
    console.error("Visitor counter error:", error);
    showFallback("Visitor counter is unavailable right now");
  }
}

// ---------------------------------------------------------------------------
// Dark / light mode toggle (remembers the choice in localStorage)
// ---------------------------------------------------------------------------
const themeToggle = document.getElementById("theme-toggle");
const savedTheme = localStorage.getItem("theme");
if (savedTheme) document.documentElement.setAttribute("data-theme", savedTheme);

themeToggle.addEventListener("click", () => {
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const current = document.documentElement.getAttribute("data-theme") || (prefersDark ? "dark" : "light");
  const next = current === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("theme", next);
});

// Footer year
document.getElementById("year").textContent = new Date().getFullYear();

updateVisitorCount();
