import { formatDistanceExtra } from "./distance.js";
import { distanceUnit } from "./preferences.js";

let tooltipSequence = 0;
let activeReference = null;
let activeTouchReference = null;
let pendingTouchReference = null;

function referenceTooltip(link) {
  return link.closest(".maintained-reference-wrap")
    ?.querySelector(".maintained-reference-tooltip") || null;
}

function popoverSupported(tooltip) {
  return typeof tooltip.showPopover === "function" && typeof tooltip.hidePopover === "function";
}

function showReferenceTooltip(tooltip) {
  if (popoverSupported(tooltip)) {
    if (!tooltip.matches(":popover-open")) tooltip.showPopover();
    return;
  }
  tooltip.dataset.tooltipOpen = "true";
}

function hideReferenceTooltip(tooltip) {
  if (popoverSupported(tooltip)) {
    if (tooltip.matches(":popover-open")) tooltip.hidePopover();
    return;
  }
  tooltip.removeAttribute("data-tooltip-open");
}

function forceCloseReferencePreview(link) {
  const tooltip = referenceTooltip(link);
  if (tooltip) hideReferenceTooltip(tooltip);
  if (activeReference === link) activeReference = null;
}

function referencePreviewShouldStayOpen(link) {
  return activeTouchReference === link
    || document.activeElement === link
    || link.matches(":hover");
}

function closeReferencePreview(link) {
  if (referencePreviewShouldStayOpen(link)) return;
  forceCloseReferencePreview(link);
}

function closeTouchPreview() {
  if (!activeTouchReference) return;
  const link = activeTouchReference;
  activeTouchReference = null;
  if (document.activeElement === link) link.blur();
  forceCloseReferencePreview(link);
}

function positionReferenceTooltip(link) {
  const tooltip = referenceTooltip(link);
  if (!link.isConnected || !tooltip?.isConnected) {
    if (activeReference === link) activeReference = null;
    return;
  }

  if (activeReference && activeReference !== link) forceCloseReferencePreview(activeReference);
  activeReference = link;
  showReferenceTooltip(tooltip);

  const viewportGutter = 12;
  const tooltipGap = 8;
  tooltip.style.left = "0px";
  tooltip.style.top = "0px";

  const linkRect = link.getBoundingClientRect();
  const tooltipRect = tooltip.getBoundingClientRect();
  const spaceAbove = linkRect.top - viewportGutter;
  const spaceBelow = window.innerHeight - linkRect.bottom - viewportGutter;

  let left = linkRect.left + (linkRect.width - tooltipRect.width) / 2;
  const maxLeft = Math.max(
    viewportGutter,
    window.innerWidth - viewportGutter - tooltipRect.width,
  );
  left = Math.min(Math.max(left, viewportGutter), maxLeft);

  let top = linkRect.top - tooltipRect.height - tooltipGap;
  if (spaceAbove < tooltipRect.height + tooltipGap && spaceBelow > spaceAbove) {
    top = linkRect.bottom + tooltipGap;
  }
  const maxTop = Math.max(
    viewportGutter,
    window.innerHeight - viewportGutter - tooltipRect.height,
  );
  top = Math.min(Math.max(top, viewportGutter), maxTop);

  tooltip.style.left = `${Math.round(left)}px`;
  tooltip.style.top = `${Math.round(top)}px`;
}

function openReferencePreview(link) {
  positionReferenceTooltip(link);
}

function openTouchPreview(link) {
  if (activeTouchReference && activeTouchReference !== link) closeTouchPreview();
  activeTouchReference = link;
  openReferencePreview(link);
}

function prepareTouchReference(link) {
  link.addEventListener("pointerdown", (event) => {
    if (event.pointerType !== "touch") {
      pendingTouchReference = null;
      return;
    }
    pendingTouchReference = {
      link,
      follow: activeTouchReference === link,
    };
  });
  link.addEventListener("pointerup", (event) => {
    if (event.pointerType !== "touch" || pendingTouchReference?.link !== link) return;
    if (!pendingTouchReference.follow) openTouchPreview(link);
  });
  link.addEventListener("pointercancel", () => {
    if (pendingTouchReference?.link === link) pendingTouchReference = null;
  });
  link.addEventListener("click", (event) => {
    if (event.detail === 0) {
      pendingTouchReference = null;
      return;
    }
    if (pendingTouchReference?.link !== link) return;
    const { follow } = pendingTouchReference;
    pendingTouchReference = null;
    if (!referenceTooltip(link)) return;
    if (follow) {
      closeTouchPreview();
      return;
    }
    event.preventDefault();
    openTouchPreview(link);
  });
}

export function attachReferencePreview(link, tooltip) {
  link.setAttribute("aria-describedby", tooltip.id);
  link.addEventListener("pointerenter", (event) => {
    if (event.pointerType !== "touch") openReferencePreview(link);
  });
  link.addEventListener("pointerleave", (event) => {
    if (event.pointerType !== "touch") closeReferencePreview(link);
  });
  link.addEventListener("focus", () => openReferencePreview(link));
  link.addEventListener("blur", () => closeReferencePreview(link));
  prepareTouchReference(link);
}

function referenceHref(token) {
  const reference = token.public_reference;
  if (reference?.href) return reference.href;
  if (!reference?.catalog || !reference?.id) return null;
  return `/${reference.catalog}/${encodeURIComponent(reference.id)}`;
}

function updateDistanceNode(node) {
  const centimeters = node.dataset.distanceCentimeters;
  if (centimeters == null) return;
  if (node.dataset.physicalInches != null) {
    node.textContent = distanceUnit() === "in"
      ? `${node.dataset.physicalInches}"`
      : `${centimeters} cm`;
    return;
  }
  node.textContent = formatDistanceExtra(centimeters, {
    showPositiveSign: false,
    forcePositiveSign: node.dataset.positiveSign === "true",
  });
}

function distanceNode(token) {
  const node = document.createElement("span");
  node.className = "maintained-distance";
  node.dataset.distanceCentimeters = String(token.centimeters);
  node.dataset.positiveSign = String(Boolean(token.positive_sign));
  if (token.physical_inches != null) node.dataset.physicalInches = String(token.physical_inches);
  updateDistanceNode(node);
  return node;
}

// Share the maintained-reference popover lifecycle with semantic badges.
export function tagPreview(badge, type, tokens, fallback) {
  const wrapper = document.createElement("span");
  wrapper.className = "maintained-reference-wrap rule-tag-wrap";
  if (!badge.href) badge.tabIndex = 0;
  const tooltip = document.createElement("span");
  tooltip.id = `maintained-reference-tooltip-${++tooltipSequence}`;
  tooltip.className = "surface surface--raised maintained-reference-tooltip";
  tooltip.role = "tooltip";
  tooltip.setAttribute("popover", "manual");
  const prefix = document.createElement("strong");
  prefix.textContent = `${type}:`;
  tooltip.append(prefix, " ", maintainedTextFragment(
    tokens?.length ? tokens : null, fallback, { interactive: false },
  ));
  wrapper.append(badge, tooltip);
  attachReferencePreview(badge, tooltip);
  return wrapper;
}

export function ruleTag(label, kind, {
  href = null, tokens = null, description = "", variant = null,
} = {}) {
  const types = {
    label: "Label",
    trait: "Trait",
    "weapon-property": "Weapon Property",
    availability: "Availability",
    division: "Division",
    provenance: "Source status",
    "objective-points": "Objective Points",
    "objective-timing": "Scoring timing",
  };
  const badge = document.createElement(href ? "a" : "span");
  badge.className = `rule-tag rule-tag--${kind}`;
  if (variant) badge.classList.add(`rule-tag--${kind}-${variant}`);
  badge.textContent = label;
  if (href) {
    badge.href = href;
    badge.classList.add("maintained-reference");
  }
  return tagPreview(badge, types[kind], tokens, description ||
    `${label} is listed in the source; no separate definition is available.`);
}

function referenceNode(token, { interactive = true } = {}) {
  const href = referenceHref(token);
  if (!interactive || !href || !token.label) {
    return document.createTextNode(token.label || token.target || "");
  }

  const wrapper = document.createElement("span");
  wrapper.className = "maintained-reference-wrap";
  const link = document.createElement("a");
  link.className = "maintained-reference";
  link.href = href;
  link.textContent = token.label;
  wrapper.append(link);

  if (Array.isArray(token.preview_tokens) && token.preview_tokens.length) {
    const tooltip = document.createElement("span");
    tooltipSequence += 1;
    tooltip.id = `maintained-reference-tooltip-${tooltipSequence}`;
    tooltip.className = "surface surface--raised maintained-reference-tooltip";
    tooltip.role = "tooltip";
    tooltip.setAttribute("popover", "manual");
    tooltip.append(maintainedTextFragment(token.preview_tokens, "", { interactive: false }));
    wrapper.append(tooltip);
    attachReferencePreview(link, tooltip);
  }
  return wrapper;
}

function reviewNeededReason(reason) {
  const labels = {
    "ambiguous-target": "the intended rules reference is ambiguous",
    "unclear-source-meaning": "the rules meaning is unclear",
    "source-conflict": "the available rules information conflicts",
    "scope-unclear": "the scope of this rule is unclear",
  };
  return labels[reason] || String(reason || "the reason is not specified").replaceAll("-", " ");
}

function reviewNeededNode(token, { interactive = true } = {}) {
  const wrapper = document.createElement("span");
  wrapper.className = "maintained-reference-wrap maintained-review-needed-wrap";

  const marker = document.createElement("span");
  marker.className = "maintained-review-needed";
  if (interactive) marker.tabIndex = 0;

  const text = document.createElement("span");
  text.className = "maintained-review-needed-text";
  text.textContent = token.text || "Needs verification";
  marker.append(text);

  const badge = document.createElement("span");
  badge.className = "maintained-review-needed-badge";
  badge.textContent = "uncertain";
  marker.append(badge);
  wrapper.append(marker);
  if (!interactive) return wrapper;

  const tooltip = document.createElement("span");
  tooltipSequence += 1;
  tooltip.id = `maintained-reference-tooltip-${tooltipSequence}`;
  tooltip.className = "surface surface--raised maintained-reference-tooltip";
  tooltip.role = "tooltip";
  tooltip.setAttribute("popover", "manual");
  tooltip.textContent = `Needs verification: ${reviewNeededReason(token.reason)}.`;
  wrapper.append(tooltip);
  attachReferencePreview(marker, tooltip);
  return wrapper;
}

export function maintainedTextFragment(tokens, fallback = "", { interactive = true } = {}) {
  const fragment = document.createDocumentFragment();
  const items = Array.isArray(tokens) ? tokens : [{ type: "text", text: fallback || "" }];
  let bold = null;
  for (const token of items) {
    if (token?.type === "text") {
      for (const part of (token.text || "").split(/(\[\*\*\]|\*\*)/)) {
        if (part === "**") {
          if (bold) {
            bold = null;
          } else {
            bold = document.createElement("strong");
            fragment.append(bold);
          }
        } else if (part) {
          (bold || fragment).append(document.createTextNode(part));
        }
      }
      continue;
    }
    let node = null;
    if (token?.type === "distance" && Number.isFinite(Number(token.centimeters))) {
      node = distanceNode(token);
    } else if (token?.type === "reference") {
      node = referenceNode(token, { interactive });
    } else if (token?.type === "review-needed") {
      node = reviewNeededNode(token, { interactive });
    }
    if (node) (bold || fragment).append(node);
  }
  return fragment;
}

export function appendMaintainedText(container, tokens, fallback = "") {
  container.append(maintainedTextFragment(tokens, fallback));
  return container;
}

function refreshDistances() {
  for (const node of document.querySelectorAll(".maintained-distance[data-distance-centimeters]")) {
    updateDistanceNode(node);
  }
}

document.addEventListener("click", (event) => {
  if (!activeTouchReference) return;
  const wrapper = activeTouchReference.closest(".maintained-reference-wrap");
  if (wrapper?.contains(event.target)) return;
  closeTouchPreview();
});

document.addEventListener("infinity:beforenavigation", () => {
  closeTouchPreview();
  if (activeReference) forceCloseReferencePreview(activeReference);
});
window.addEventListener("resize", () => {
  if (activeReference) positionReferenceTooltip(activeReference);
});
window.addEventListener("scroll", () => {
  if (activeReference) positionReferenceTooltip(activeReference);
}, { passive: true });
window.addEventListener("distanceunitchange", refreshDistances);
