import { initFeedback } from "./feedback.js";

/** A manual dismissal lasts two hours, including across tabs and reloads.
 * Restoring a disclosure must never renew its expiry.
 */
const stateKey = "infinitydb-accuracy-notice-collapsed-until";
const dismissalDuration = 2 * 60 * 60 * 1000;
let collapsedUntil = 0;
let notice = null;
let expiryTimer;

function readExpiry() {
  try {
    collapsedUntil = Number(window.localStorage.getItem(stateKey)) || 0;
  } catch {
    // Keep the in-memory expiry when storage is unavailable.
  }
}

function saveExpiry() {
  try {
    if (collapsedUntil) {
      window.localStorage.setItem(stateKey, String(collapsedUntil));
    } else {
      window.localStorage.removeItem(stateKey);
    }
  } catch {
    // Native disclosure remains usable without saved state.
  }
}

function syncNotice() {
  window.clearTimeout(expiryTimer);
  readExpiry();
  const remaining = collapsedUntil - Date.now();
  const dismissed = Number.isFinite(remaining) && remaining > 0
    && remaining <= dismissalDuration;
  if (notice?.isConnected) notice.open = !dismissed;
  if (dismissed) expiryTimer = window.setTimeout(syncNotice, remaining);
}

function initAccuracyNotice() {
  const current = document.querySelector("main#main .page-footer-notice");
  if (current !== notice) {
    notice = current;
    // A summary activation is the manual action. Do not persist native
    // toggle events caused by restoration, expiry or another tab.
    notice?.querySelector("summary")?.addEventListener("click", (event) => {
      if (!event.isTrusted || event.defaultPrevented) return;
      collapsedUntil = current.open ? Date.now() + dismissalDuration : 0;
      saveExpiry();
      // The native summary default action toggles the disclosure after click.
      window.setTimeout(syncNotice, 0);
    });
  }
  syncNotice();
}

function initPageFooter() {
  initAccuracyNotice();
  initFeedback();
}

initPageFooter();
document.addEventListener("infinity:navigation", initPageFooter);
window.addEventListener("storage", (event) => {
  if (event.key === stateKey || event.key === null) syncNotice();
});
window.addEventListener("pageshow", syncNotice);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) syncNotice();
});
