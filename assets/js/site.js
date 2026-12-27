import { siteContent } from "./site-data.js?v=public-node-1";

const iconPaths = {
  shield: "M12 2.4 4 5.6v5.7c0 5.2 3.4 9.9 8 11.3 4.6-1.4 8-6.1 8-11.3V5.6l-8-3.2Zm0 3.3 4.7 1.9v3.8c0 3.3-1.9 6.4-4.7 7.6-2.8-1.2-4.7-4.3-4.7-7.6V7.6L12 5.7Z",
  hash: "M10 2 4.8 22h2.4L12.4 2H10Zm6.4 0L11.2 22h2.4L18.8 2h-2.4ZM2 8.2v2.2h20V8.2H2Zm-1 5.4v2.2h20v-2.2H1Z",
  grid: "M3 3h7v7H3V3Zm11 0h7v7h-7V3ZM3 14h7v7H3v-7Zm11 0h7v7h-7v-7Z",
  layers: "M12 3 2 8l10 5 10-5-10-5Zm-8.6 8.5L12 16l8.6-4.5L22 13l-10 5-10-5 1.4-1.5Zm0 4.6L12 20l8.6-3.9L22 17.6l-10 5-10-5 1.4-1.5Z",
  pickaxe: "M20.8 5.1c-2.4-2-6.1-2.3-8.8-.7l2.6 2.6-2.1 2.1-3-3-6.7 6.7 1.4 1.4 2.6-2.6 2.9 2.9-4.6 4.6 1.5 1.5 4.6-4.6 2.9 2.9-2.6 2.6 1.4 1.4 6.7-6.7-3-3 2.1-2.1 2.6 2.6c1.6-2.7 1.3-6.4-.7-8.8ZM10.3 12.2l-1.8-1.8 1.5-1.5 1.8 1.8-1.5 1.5Z",
  bolt: "M13 2 4 13h5l-1 9 9-11h-5l1-9Z",
  server: "M4 4h16a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm0 9h16a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2Zm3-6a1.2 1.2 0 1 0 0 2.4A1.2 1.2 0 0 0 7 7Zm0 9a1.2 1.2 0 1 0 0 2.4A1.2 1.2 0 0 0 7 16Z",
  globe: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm6.9 9h-3.1a15.4 15.4 0 0 0-1.6-5A8.1 8.1 0 0 1 18.9 11ZM12 4.1c.9 1.1 2.1 3.2 2.6 6H9.4c.5-2.8 1.7-4.9 2.6-6ZM5.8 6A15.4 15.4 0 0 0 4.2 11H1.1A8.1 8.1 0 0 1 5.8 6Zm0 12A8.1 8.1 0 0 1 1.1 13h3.1c.2 1.8.8 3.5 1.6 5ZM12 19.9c-.9-1.1-2.1-3.2-2.6-6h5.2c-.5 2.8-1.7 4.9-2.6 6Zm2.8-1.9a15.4 15.4 0 0 0 1.6-5h3.1a8.1 8.1 0 0 1-4.7 5Z",
  wallet: "M4 6.5A2.5 2.5 0 0 1 6.5 4H19a2 2 0 0 1 2 2v2.2H6.5A1.5 1.5 0 0 0 5 9.7v7.8A2.5 2.5 0 0 1 2.5 15V8A2 2 0 0 1 4 6.5Zm2.5 3.2H21v7.8a2.5 2.5 0 0 1-2.5 2.5h-12A1.5 1.5 0 0 1 5 18.5v-7.3A1.5 1.5 0 0 1 6.5 9.7Zm10.3 4.1a1.4 1.4 0 1 0 0 2.8 1.4 1.4 0 0 0 0-2.8Z",
  monitor: "M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-6l1.2 2H18v2H6v-2h2.8l1.2-2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm0 2v10h16V6H4Z",
  spark: "M12 2.5 14 8l5.5.3-4.3 3.4 1.5 5.3L12 13.7 7.3 17l1.5-5.3-4.3-3.4L10 8l2-5.5Z",
  code: "M8.6 7 3.2 12l5.4 5 1.5-1.6L6.5 12l3.6-3.4L8.6 7Zm6.8 0-1.5 1.6 3.6 3.4-3.6 3.4 1.5 1.6 5.4-5-5.4-5ZM9.8 20h2.4l2-16H11.8l-2 16Z",
  database: "M12 3C7 3 3 4.6 3 6.5v11C3 19.4 7 21 12 21s9-1.6 9-3.5v-11C21 4.6 17 3 12 3Zm0 2c4.4 0 7 .9 7 1.5S16.4 8 12 8 5 7.1 5 6.5 7.6 5 12 5Zm0 6c4.4 0 7-.9 7-1.5v2.6c0 .6-2.6 1.5-7 1.5s-7-.9-7-1.5V9.5c0 .6 2.6 1.5 7 1.5Zm0 6c4.4 0 7-.9 7-1.5v2c0 .6-2.6 1.5-7 1.5s-7-.9-7-1.5v-2c0 .6 2.6 1.5 7 1.5Z",
  terminal: "M3 5.5A2.5 2.5 0 0 1 5.5 3h13A2.5 2.5 0 0 1 21 5.5v13a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 18.5v-13Zm3.2 2.3 3.1 3.1-3.1 3.1 1.4 1.4 4.5-4.5-4.5-4.5-1.4 1.4ZM12 15h5v-2h-5v2Z",
  package: "M12 2 3 6.5V17L12 22l9-5V6.5L12 2Zm0 2.3 6.4 3.2L12 10.7 5.6 7.5 12 4.3Zm-7 5.2 6 3v7.1l-6-3v-7.1Zm8 10.1v-7.1l6-3v7.1l-6 3Z"
};

const statusClassMap = {
  Live: "status-live",
  Current: "status-live",
  Implemented: "status-live",
  GitHub: "status-docs",
  Building: "status-building",
  Pending: "status-placeholder",
  Published: "status-live",
  Planned: "status-planned",
  Docs: "status-docs",
  Editable: "status-editable",
  Placeholder: "status-placeholder",
  Now: "status-now",
  "In Progress": "status-progress",
  Next: "status-next"
};

const brandIconPaths = {
  github: "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61-.546-1.385-1.335-1.755-1.335-1.755-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12",
  discord: "M20.317 4.3698a19.7913 19.7913 0 0 0-4.8851-1.5152.0741.0741 0 0 0-.0785.0371c-.211.3753-.4447.8648-.6083 1.2495-1.8447-.2762-3.68-.2762-5.4868 0-.1636-.3933-.4058-.8742-.6177-1.2495a.077.077 0 0 0-.0785-.037 19.7363 19.7363 0 0 0-4.8852 1.515.0699.0699 0 0 0-.0321.0277C.5334 9.0458-.319 13.5799.0992 18.0578a.0824.0824 0 0 0 .0312.0561c2.0528 1.5076 4.0413 2.4228 5.9929 3.0294a.0777.0777 0 0 0 .0842-.0276c.4616-.6304.8731-1.2952 1.226-1.9942a.076.076 0 0 0-.0416-.1057c-.6528-.2476-1.2743-.5495-1.8722-.8923a.077.077 0 0 1-.0076-.1277c.1258-.0943.2517-.1923.3718-.2914a.0743.0743 0 0 1 .0776-.0105c3.9278 1.7933 8.18 1.7933 12.0614 0a.0739.0739 0 0 1 .0785.0095c.1202.099.246.1981.3728.2924a.077.077 0 0 1-.0066.1276 12.2986 12.2986 0 0 1-1.873.8914.0766.0766 0 0 0-.0407.1067c.3604.698.7719 1.3628 1.225 1.9932a.076.076 0 0 0 .0842.0286c1.961-.6067 3.9495-1.5219 6.0023-3.0294a.077.077 0 0 0 .0313-.0552c.5004-5.177-.8382-9.6739-3.5485-13.6604a.061.061 0 0 0-.0312-.0286zM8.02 15.3312c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9555-2.4189 2.157-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.9555 2.4189-2.1569 2.4189zm7.9748 0c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9554-2.4189 2.1569-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.946 2.4189-2.1568 2.4189Z",
  x: "M18.244 2.25h3.308l-7.227 8.26 8.502 11.24h-6.657l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231 5.45-6.231Zm-1.161 17.52h1.833L7.084 4.126H5.117L17.083 19.77Z"
};

const siteBase = document.body?.dataset?.siteBase?.trim() || "./";

function resolveSiteHref(href) {
  if (!href) {
    return href;
  }
  if (/^(?:[a-z]+:|#|\/)/i.test(href)) {
    return href;
  }
  if (href.startsWith("./")) {
    return `${siteBase}${href.slice(2)}`;
  }
  return href;
}

function createIcon(name) {
  const wrap = document.createElement("span");
  wrap.className = name === "shield" || name === "hash" || name === "grid" || name === "layers" || name === "pickaxe" || name === "bolt"
    ? "feature-icon"
    : "ecosystem-icon";

  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", iconPaths[name] || iconPaths.spark);
  svg.appendChild(path);
  wrap.appendChild(svg);
  return wrap;
}

function createBadge(label) {
  const badge = document.createElement("span");
  badge.className = `status-badge ${statusClassMap[label] || "status-planned"}`;
  badge.textContent = label;
  return badge;
}

function createCardSurface({ href = "", className = "" } = {}) {
  const resolvedHref = resolveSiteHref(href);
  if (resolvedHref) {
    const link = document.createElement("a");
    link.className = className;
    link.href = resolvedHref;
    return link;
  }

  const article = document.createElement("article");
  article.className = className;
  return article;
}

function appendHoverDetail(card, text) {
  if (!(card instanceof HTMLElement) || !text) {
    return;
  }

  card.classList.add("card-hoverable");
  if (!card.hasAttribute("tabindex")) {
    card.tabIndex = 0;
  }

  const detail = document.createElement("div");
  detail.className = "card-hover-detail";
  detail.innerHTML = `
    <span>More</span>
    <p>${text}</p>
  `;
  card.appendChild(detail);
}

function hydrateStaticHoverCards() {
  document.querySelectorAll("[data-hover-copy]").forEach((node) => {
    if (!(node instanceof HTMLElement)) {
      return;
    }

    appendHoverDetail(node, node.dataset.hoverCopy || "");
  });
}

function renderHeroSignals() {
  const target = document.querySelector("#hero-signals");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.heroSignals.forEach((label) => {
    const chip = document.createElement("span");
    chip.className = "signal-chip";
    chip.textContent = label;
    target.appendChild(chip);
  });
}

function renderProtocolHighlights() {
  const target = document.querySelector("#protocol-highlights");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.protocolHighlights.forEach((item) => {
    const article = document.createElement("article");
    article.className = "card number-card";
    article.setAttribute("data-reveal", "");
    article.innerHTML = `
      <span class="eyebrow-number">${item.number}</span>
      <div>
        <h3>${item.title}</h3>
        <p>${item.copy}</p>
      </div>
    `;
    appendHoverDetail(article, item.hover);
    target.appendChild(article);
  });
}

function renderRuntimePills() {
  const target = document.querySelector("#runtime-pills");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.runtimePills.forEach((item) => {
    const card = document.createElement("article");
    card.className = "pill-card";
    card.setAttribute("data-reveal", "");
    card.innerHTML = `
      <span class="pill-label">${item.label}</span>
      <strong>${item.value}</strong>
      <p>${item.copy}</p>
    `;
    appendHoverDetail(card, item.hover);
    target.appendChild(card);
  });
}

function renderNetworkConstants() {
  const target = document.querySelector("#network-constants");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.networkConstants.forEach((item) => {
    const card = createCardSurface({
      href: item.href,
      className: "network-constant-card simple-link-card"
    });
    card.setAttribute("data-reveal", "");
    card.innerHTML = `
      <span>${item.name}</span>
      <strong class="stack-value">${item.value}</strong>
      <p><code>${item.detail}</code></p>
      <p>${item.copy}</p>
      <em class="simple-link-meta">${item.actionLabel || "Open docs"}</em>
    `;
    appendHoverDetail(card, item.hover);
    target.appendChild(card);
  });
}

function renderStats() {
  const target = document.querySelector("#network-stats");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.stats.forEach((item) => {
    const card = document.createElement("article");
    card.className = "card stat-card";
    card.setAttribute("data-reveal", "");
    card.dataset.statKey = item.key;
    card.innerHTML = `
      <span class="stat-meta ${statusClassMap[item.badge] || ""}">${item.badge}</span>
      <strong class="stat-value">${item.value}</strong>
      <h3>${item.label}</h3>
      <p>${item.detail}</p>
    `;
    appendHoverDetail(card, item.hover);
    target.appendChild(card);
  });
}

function renderCoreFeatures() {
  const target = document.querySelector("#core-features");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.coreFeatures.forEach((item) => {
    const card = createCardSurface({
      href: item.href,
      className: "card feature-card simple-link-card"
    });
    card.setAttribute("data-reveal", "");
    card.appendChild(createIcon(item.icon));

    const content = document.createElement("div");
    content.innerHTML = `
      <h3>${item.title}</h3>
      <p>${item.copy}</p>
      <em class="simple-link-meta">${item.actionLabel || "Open docs"}</em>
    `;
    card.appendChild(content);
    appendHoverDetail(card, item.hover);
    target.appendChild(card);
  });
}

function renderHomepageAccess() {
  const target = document.querySelector("#access-links");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.homepageAccess.forEach((item) => {
    const card = createCardSurface({
      href: item.href,
      className: "ecosystem-card simple-link-card"
    });
    card.setAttribute("data-reveal", "");

    const top = document.createElement("div");
    top.className = "ecosystem-card-top";

    const left = document.createElement("div");
    left.style.display = "flex";
    left.style.gap = "14px";
    left.style.alignItems = "flex-start";
    left.appendChild(createIcon(item.icon));

    const text = document.createElement("div");
    text.innerHTML = `
      <h3>${item.title}</h3>
      <p>${item.copy}</p>
      <em class="simple-link-meta">${item.actionLabel}</em>
    `;
    left.appendChild(text);
    top.appendChild(left);

    card.appendChild(top);
    appendHoverDetail(card, item.hover);
    target.appendChild(card);
  });
}

function renderEcosystem() {
  const target = document.querySelector("#ecosystem-groups");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.ecosystemGroups.forEach((group) => {
    const wrapper = document.createElement("section");
    wrapper.className = "ecosystem-group";
    wrapper.setAttribute("data-reveal", "");

    const head = document.createElement("div");
    head.className = "ecosystem-group-head";
    head.innerHTML = `<h3>${group.title}</h3>`;
    wrapper.appendChild(head);

    const grid = document.createElement("div");
    grid.className = "ecosystem-grid";

    group.items.forEach((item) => {
      const card = document.createElement("article");
      card.className = "ecosystem-card";

      const top = document.createElement("div");
      top.className = "ecosystem-card-top";

      const left = document.createElement("div");
      left.style.display = "flex";
      left.style.gap = "14px";
      left.style.alignItems = "flex-start";
      left.appendChild(createIcon(item.icon));

      const text = document.createElement("div");
      text.innerHTML = `
        <h3>${item.title}</h3>
        <p>${item.copy}</p>
      `;
      left.appendChild(text);
      top.appendChild(left);
      top.appendChild(createBadge(item.status));

      const action = document.createElement("a");
      action.className = "ecosystem-action";
      action.href = resolveSiteHref(item.actionHref);
      action.textContent = item.actionLabel;
      if (item.external) {
        action.target = "_blank";
        action.rel = "noopener noreferrer";
      }

      card.appendChild(top);
      card.appendChild(action);
      appendHoverDetail(card, item.hover);
      grid.appendChild(card);
    });

    wrapper.appendChild(grid);
    target.appendChild(wrapper);
  });
}

function renderEconomics() {
  const target = document.querySelector("#economics-grid");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.economics.forEach((item) => {
    const card = document.createElement("article");
    card.className = "card economics-card";
    card.setAttribute("data-reveal", "");
    card.innerHTML = `
      <span class="economics-badge ${statusClassMap[item.badge] || ""}">${item.badge}</span>
      <h3>${item.label}</h3>
      <strong class="economics-value">${item.value}</strong>
      <p>${item.note}</p>
    `;
    appendHoverDetail(card, item.hover);
    target.appendChild(card);
  });
}

function renderDeveloperPoints() {
  const target = document.querySelector("#developer-points");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.developerPoints.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    target.appendChild(li);
  });
}

function renderDeveloperCommands() {
  const target = document.querySelector("#developer-commands");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.developerCommands.forEach((item) => {
    if (item.kind === "comment") {
      const comment = document.createElement("div");
      comment.className = "terminal-comment";
      comment.textContent = item.text;
      target.appendChild(comment);
      return;
    }

    const line = document.createElement("div");
    line.className = "terminal-line";
    const prompt = document.createElement("span");
    prompt.className = "terminal-prompt";
    prompt.textContent = item.prompt;
    const command = document.createElement("span");
    command.className = "terminal-command";
    command.textContent = item.text;
    line.append(prompt, command);
    target.appendChild(line);
  });
}

function renderStatusCards() {
  const target = document.querySelector("#status-cards");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.statusCards.forEach((item) => {
    const card = document.createElement("article");
    card.className = "card status-card";
    card.setAttribute("data-reveal", "");
    card.appendChild(createBadge(item.label));
    const body = document.createElement("div");
    body.innerHTML = `
      <h3>${item.title}</h3>
      <p>${item.copy}</p>
    `;
    card.appendChild(body);
    appendHoverDetail(card, item.hover);
    target.appendChild(card);
  });
}

function renderCommunityActions() {
  const target = document.querySelector("#community-actions");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.communityActions.forEach((item) => {
    const link = document.createElement("a");
    link.className = `button button-${item.variant}`;
    link.href = resolveSiteHref(item.href);
    link.textContent = item.label;
    if (item.external) {
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    }
    target.appendChild(link);
  });
}

function renderFooterColumns() {
  const target = document.querySelector("#footer-columns");
  if (!(target instanceof HTMLElement)) {
    return;
  }

  siteContent.footerColumns.forEach((column) => {
    const section = document.createElement("div");
    section.className = "footer-column";

    const title = document.createElement("span");
    title.className = "footer-column-title";
    title.textContent = column.title;
    section.appendChild(title);

    column.links.forEach((item) => {
      const link = document.createElement("a");
      link.href = resolveSiteHref(item.href);
      const label = document.createElement("span");
      label.textContent = item.label;
      link.appendChild(label);
      if (item.badge) {
        link.classList.add("has-badge");
        const badge = createBadge(item.badge);
        badge.classList.add("footer-link-badge");
        link.appendChild(badge);
      }
      if (item.external) {
        link.target = "_blank";
        link.rel = "noopener noreferrer";
      }
      section.appendChild(link);
    });

    target.appendChild(section);
  });
}

function createSocialLinks(position) {
  const group = document.createElement("div");
  group.className = `social-links social-links-${position}`;
  group.setAttribute("aria-label", "Atho community links");

  siteContent.socialLinks.forEach((item) => {
    const link = document.createElement("a");
    link.className = "social-icon-link";
    link.href = item.href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.setAttribute("aria-label", item.label);
    link.title = item.label;

    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", brandIconPaths[item.icon]);
    svg.appendChild(path);
    link.appendChild(svg);
    group.appendChild(link);
  });

  return group;
}

function renderSocialLinks() {
  const footerTarget = document.querySelector(".footer-brand");
  if (footerTarget instanceof HTMLElement && !footerTarget.querySelector(".social-links-footer")) {
    footerTarget.appendChild(createSocialLinks("footer"));
  }
}

function renderFooterDisclaimer() {
  const footer = document.querySelector(".site-footer");
  const bottom = footer?.querySelector(".footer-bottom");
  if (!(footer instanceof HTMLElement) || !(bottom instanceof HTMLElement) || footer.querySelector(".footer-disclaimer")) {
    return;
  }
  const note = document.createElement("p");
  note.className = "container footer-disclaimer";
  note.textContent = "Atho is open-source, experimental software under active development. Keep recovery backups and verify official releases. Website information is educational and does not constitute financial, investment, legal, or tax advice.";
  footer.insertBefore(note, bottom);
}

function normalizeFooterBrand() {
  const brand = document.querySelector(".footer-brand");
  if (!(brand instanceof HTMLElement) || brand.querySelector(".footer-brand-lockup")) {
    return;
  }
  const image = brand.querySelector(":scope > img");
  if (!(image instanceof HTMLImageElement)) {
    return;
  }
  image.alt = "";
  const lockup = document.createElement("div");
  lockup.className = "footer-brand-lockup";
  const name = document.createElement("strong");
  name.textContent = "ATHO";
  lockup.append(image, name);
  brand.prepend(lockup);
}

function initReveal() {
  const items = document.querySelectorAll("[data-reveal]");
  if (!items.length) {
    return;
  }

  const params = new URLSearchParams(window.location.search);
  if (params.has("capture")) {
    items.forEach((item) => item.classList.add("is-visible"));
    return;
  }

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    items.forEach((item) => item.classList.add("is-visible"));
    return;
  }

  const observer = new IntersectionObserver((entries, currentObserver) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) {
        return;
      }

      entry.target.classList.add("is-visible");
      currentObserver.unobserve(entry.target);
    });
  }, {
    threshold: 0.16,
    rootMargin: "0px 0px -8% 0px"
  });

  const viewportHeight = window.innerHeight || document.documentElement.clientHeight;

  items.forEach((item) => {
    const rect = item.getBoundingClientRect();
    if (rect.top < viewportHeight * 0.92) {
      item.classList.add("is-visible");
      return;
    }

    observer.observe(item);
  });
}

function initMenu() {
  const toggle = document.querySelector("[data-menu-toggle]");
  const panel = document.querySelector("[data-nav-panel]");
  if (!(toggle instanceof HTMLButtonElement) || !(panel instanceof HTMLElement)) {
    return;
  }

  const closeMenu = () => {
    document.body.classList.remove("nav-open");
    toggle.setAttribute("aria-expanded", "false");
    if (window.innerWidth < 980 && panel.contains(document.activeElement)) toggle.focus();
    panel.inert = window.innerWidth < 980;
    document.dispatchEvent(new Event("atho:navigation-close"));
  };

  closeMenu();

  toggle.addEventListener("click", () => {
    const isOpen = document.body.classList.toggle("nav-open");
    toggle.setAttribute("aria-expanded", String(isOpen));
    panel.inert = !isOpen && window.innerWidth < 980;
    if (isOpen) document.dispatchEvent(new Event("atho:navigation-open"));
    else document.dispatchEvent(new Event("atho:navigation-close"));
  });

  panel.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", closeMenu);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Tab" && document.body.classList.contains("nav-open")) {
      const links = [toggle, ...[...panel.querySelectorAll("a[href], button:not([disabled])")].filter(node => node.getClientRects().length && !node.closest("[inert]"))];
      const last = links[links.length - 1];
      if (event.shiftKey && document.activeElement === toggle) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        toggle.focus();
      }
    }
    if (event.key === "Escape") {
      const wasOpen = document.body.classList.contains("nav-open");
      closeMenu();
      if (wasOpen) toggle.focus();
    }
  });

  document.addEventListener("click", (event) => {
    if (!document.body.classList.contains("nav-open")) {
      return;
    }
    if (panel.contains(event.target) || toggle.contains(event.target)) {
      return;
    }
    closeMenu();
  });

  let menuWidth = window.innerWidth;
  window.addEventListener("resize", () => {
    // Mobile browser chrome can resize only the height while scrolling.
    if (menuWidth === window.innerWidth) return;
    menuWidth = window.innerWidth;
    closeMenu();
    panel.querySelectorAll(".nav-dropdown").forEach(group => group.classList.remove("is-dismissed", "is-keyboard-open"));
  });
}

function initMobileNavigationSections() {
  const mobile = window.matchMedia("(max-width: 979px)");
  const sections = [];
  document.querySelectorAll(".site-nav .nav-dropdown").forEach((group, index) => {
    const link = group.querySelector(".nav-dropdown-trigger");
    const menu = group.querySelector(".nav-dropdown-panel");
    if (!link || !menu) return;
    const control = document.createElement("button");
    control.type = "button";
    control.className = "nav-section-toggle";
    control.append(document.createTextNode(link.textContent.trim()));
    const chevron = document.createElement("span");
    chevron.className = "nav-chevron";
    chevron.setAttribute("aria-hidden", "true");
    control.append(chevron);
    menu.id = `nav-section-${index + 1}`;
    control.setAttribute("aria-controls", menu.id);
    group.insertBefore(control, menu);
    const setOpen = open => {
      const expanded = mobile.matches && open;
      if (!expanded && (menu.contains(document.activeElement) || (!mobile.matches && document.activeElement === control))) {
        (mobile.matches ? control : link).focus();
      }
      group.classList.toggle("is-mobile-open", expanded);
      control.setAttribute("aria-expanded", String(expanded));
      menu.inert = mobile.matches && !expanded;
    };
    control.addEventListener("click", () => setOpen(control.getAttribute("aria-expanded") !== "true"));
    group.addEventListener("keydown", event => {
      if (!mobile.matches || event.key !== "Escape" || control.getAttribute("aria-expanded") !== "true") return;
      event.preventDefault();
      event.stopPropagation();
      setOpen(false);
      control.focus();
    });
    sections.push(setOpen);
    setOpen(false);
  });
  const reset = () => sections.forEach(setOpen => setOpen(false));
  document.addEventListener("atho:navigation-close", reset);
  mobile.addEventListener("change", reset);
}

function enhanceNavigation() {
  const nav = document.querySelector(".site-nav");
  if (!(nav instanceof HTMLElement) || nav.dataset.enhanced === "true") {
    return;
  }

  const relativeRoot = window.location.pathname.includes("/explore/") ? "../" : "./";
  const local = (path) => `${relativeRoot}${path}`;
  const groups = {
    Technology: [
      ["Protocol", local("docs#protocol"), "Consensus and ledger rules"],
      ["Cryptography", local("docs#cryptography"), "Signature profiles and domains"],
      ["Monetary policy", local("simulator"), "Interactive supply, holdings, mining and fees"],
      ["Network modes", local("networks"), "Mainnet, local, and test modes"]
    ],
    Developers: [
      ["Build Atho", local("join"), "Desktop and headless workflows"],
      ["Headless binaries", local("docs#headless-binaries"), "Focused operator tools"],
      ["RPC and API", local("docs#rpc-api"), "Node and wallet integration"],
      ["Source code", "https://github.com/Atho-Labs", "Review the open-source project", "external"]
    ],
    Resources: [
      ["Releases & patch notes", local("releases"), "Official Atho Core downloads and verification"],
      ["Open your node", local("public-node"), "Portmap setup, incoming peers and safe public access"],
      ["Web Wallet", local("webwallet/"), "Open the browser wallet · Beta"],
      ["Wallet guide", local("wallet-guide"), "Create, receive, send and recover"],
      ["Wallet education", local("webwallet/education/"), "Safer browser and backup habits"],
      ["White paper", local("whitepaper"), "Read online or download the matching PDF"],
      ["Documentation", local("docs"), "Start with the current reference"],
      ["Project status", local("roadmap"), "Release gates and current scope"],
      ["Explorer", local("explore/"), "Mainnet explorer"],
      ["Contact", local("contact"), "Project and security channels"]
    ]
  };

  Array.from(nav.children).forEach((child) => {
    if (!(child instanceof HTMLAnchorElement)) {
      return;
    }
    const label = child.textContent.trim();
    const items = groups[label];
    if (!items) {
      return;
    }

    const group = document.createElement("div");
    group.className = "nav-dropdown";
    child.classList.add("nav-dropdown-trigger");
    child.insertAdjacentHTML("beforeend", '<span class="nav-chevron" aria-hidden="true"></span>');

    const menu = document.createElement("div");
    menu.className = "nav-dropdown-panel";
    menu.setAttribute("aria-label", `${label} links`);
    items.forEach(([title, href, description, external]) => {
      const link = document.createElement("a");
      link.href = href;
      if (external) {
        link.target = "_blank";
        link.rel = "noopener noreferrer";
      }
      link.innerHTML = `<strong>${title}</strong><small>${description}</small>`;
      menu.appendChild(link);
    });

    child.replaceWith(group);
    group.append(child, menu);
    // Keep native links and tab order; offer a predictable keyboard escape.
    child.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowDown" || window.innerWidth < 980) return;
      event.preventDefault();
      group.classList.remove("is-dismissed");
      group.classList.add("is-keyboard-open");
      menu.querySelector("a")?.focus();
    });
    group.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || window.innerWidth < 980) return;
      event.preventDefault();
      group.classList.remove("is-keyboard-open");
      group.classList.add("is-dismissed");
      child.focus();
    });
    group.addEventListener("pointerenter", () => group.classList.remove("is-dismissed"));
    group.addEventListener("focusout", (event) => {
      if (!group.contains(event.relatedTarget)) group.classList.remove("is-dismissed", "is-keyboard-open");
    });
  });

  nav.dataset.enhanced = "true";
}

function markCurrentNavigation() {
  const clean = (path) => path.replace(/\/index\.html$/, "/").replace(/\.html$/, "").replace(/\/$/, "") || "/";
  const here = clean(location.pathname);
  const links = [...document.querySelectorAll(".site-nav a[href]")];
  const matchesPath = target => target.origin === location.origin && clean(target.pathname) === here;
  const exactSection = !!location.hash && links.some(link => {const target=new URL(link.href,location.href);return matchesPath(target)&&target.hash===location.hash;});
  for (const link of links) {
    const target = new URL(link.href, location.href);
    const current = matchesPath(target) && (exactSection ? target.hash === location.hash : !target.hash);
    if (current) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  for (const group of document.querySelectorAll(".nav-dropdown")) {
    group.classList.toggle("is-current", !!group.querySelector('[aria-current="page"]'));
  }
}

function initHeroMotion() {
  const hero = document.querySelector(".simple-hero");
  if (!(hero instanceof HTMLElement) || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    return;
  }

  hero.addEventListener("pointermove", (event) => {
    const bounds = hero.getBoundingClientRect();
    hero.style.setProperty("--hero-x", `${((event.clientX - bounds.left) / bounds.width) * 100}%`);
    hero.style.setProperty("--hero-y", `${((event.clientY - bounds.top) / bounds.height) * 100}%`);
  });
  hero.addEventListener("pointerleave", () => {
    hero.style.removeProperty("--hero-x");
    hero.style.removeProperty("--hero-y");
  });
}

function initYear() {
  document.querySelectorAll("[data-year]").forEach((node) => {
    node.textContent = String(new Date().getFullYear());
  });
}

function initSupplyCounter() {
  const counter = document.querySelector("[data-supply-counter]");
  if (!(counter instanceof HTMLElement)) {
    return;
  }

  const target = Number.parseInt(counter.dataset.target || "", 10);
  if (!Number.isFinite(target) || target <= 0) {
    return;
  }

  const formatter = new Intl.NumberFormat("en-US");
  const render = (value) => {
    counter.textContent = formatter.format(Math.min(target, Math.max(0, Math.round(value))));
  };

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) {
    render(target);
    return;
  }

  render(0);
  const observer = new IntersectionObserver((entries, currentObserver) => {
    if (!entries.some((entry) => entry.isIntersecting)) {
      return;
    }

    currentObserver.disconnect();
    const startedAt = performance.now();
    const duration = 2800;
    const step = (now) => {
      const progress = Math.min(1, (now - startedAt) / duration);
      const eased = 1 - Math.pow(1 - progress, 4);
      render(target * eased);
      if (progress < 1) {
        window.requestAnimationFrame(step);
      }
    };
    window.requestAnimationFrame(step);
  }, { threshold: 0.45 });

  observer.observe(counter);
}

async function hydrateStats() {
  const endpoint = document.body.dataset.statsEndpoint?.trim();
  if (!endpoint) {
    return;
  }

  try {
    const response = await fetch(endpoint, { headers: { Accept: "application/json" } });
    if (!response.ok) {
      throw new Error(`Stats request failed with ${response.status}`);
    }

    const data = await response.json();
    siteContent.stats.forEach((item) => {
      if (!(item.key in data)) {
        return;
      }

      const card = document.querySelector(`[data-stat-key="${item.key}"]`);
      if (!(card instanceof HTMLElement)) {
        return;
      }

      const value = card.querySelector(".stat-value");
      const meta = card.querySelector(".stat-meta");
      const detail = card.querySelector("p");
      if (value) {
        value.textContent = String(data[item.key]);
      }
      if (meta) {
        meta.textContent = "Live";
        meta.className = "stat-meta status-live";
      }
      if (detail) {
        detail.textContent = "Live network feed.";
      }
    });
  } catch {
    /* keep placeholders when no public stats feed is connected */
  }
}

let networkStatusRefreshPending = false;

function initLaunchCountdown() {
  const root = document.querySelector("[data-launch-countdown]");
  if (!(root instanceof HTMLElement)) {
    return;
  }

  const target = Date.parse(root.dataset.launchAt || "");
  const days = root.querySelector("[data-countdown-days]");
  const hours = root.querySelector("[data-countdown-hours]");
  const minutes = root.querySelector("[data-countdown-minutes]");
  const seconds = root.querySelector("[data-countdown-seconds]");
  const status = root.querySelector("[data-countdown-status]");
  const label = root.querySelector(".hero-countdown-label");
  const scheduledLabel = label?.textContent;
  const fields = [days, hours, minutes, seconds];
  if (!Number.isFinite(target) || fields.some((field) => !(field instanceof HTMLElement))) {
    return;
  }

  const pad = (value) => String(value).padStart(2, "0");
  const render = () => {
    const remainingSeconds = Math.max(0, Math.floor((target - Date.now()) / 1000));
    const remainingDays = Math.floor(remainingSeconds / 86_400);
    const remainingHours = Math.floor((remainingSeconds % 86_400) / 3_600);
    const remainingMinutes = Math.floor((remainingSeconds % 3_600) / 60);
    const remainingClockSeconds = remainingSeconds % 60;

    days.textContent = String(remainingDays);
    hours.textContent = pad(remainingHours);
    minutes.textContent = pad(remainingMinutes);
    seconds.textContent = pad(remainingClockSeconds);
    if (label) label.textContent = remainingSeconds > 0 ? scheduledLabel : "SCHEDULED TIME REACHED · CHECK PROJECT STATUS";
    if (status instanceof HTMLElement) {
      status.textContent = remainingSeconds > 0
        ? "Counting down to the scheduled Atho mainnet launch."
        : "The scheduled Atho mainnet launch time has arrived.";
    }
  };

  render();
  const timer = window.setInterval(render, 1_000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) {
      render();
    }
  });
  window.addEventListener("pagehide", () => window.clearInterval(timer), { once: true });
}

async function hydrateNetworkStatus() {
  const statusEndpoint = document.body.dataset.networkStatusEndpoint?.trim();
  const statsEndpoint = document.body.dataset.networkStatsEndpoint?.trim();
  const band = document.querySelector("[data-network-status-band]");
  const title = document.querySelector("[data-network-status-title]");
  const note = document.querySelector("[data-network-status-note]");
  const heightValue = document.querySelector("[data-network-height]");
  const supplyValue = document.querySelector("[data-network-supply]");
  const halvingValue = document.querySelector("[data-network-halving]");
  const halvingReward = document.querySelector("[data-network-halving-reward]");
  const requiredElements = [band, title, note, heightValue, supplyValue, halvingValue, halvingReward];
  if (!statusEndpoint || !statsEndpoint || requiredElements.some((element) => !(element instanceof HTMLElement))) {
    return;
  }
  if (networkStatusRefreshPending) {
    return;
  }
  networkStatusRefreshPending = true;

  const formatDecimal = (rawValue) => {
    const match = String(rawValue ?? "").trim().match(/^(-?)(\d+)(?:\.(\d+))?/);
    if (!match) {
      return "--";
    }
    const whole = match[2].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    const fraction = String(match[3] || "").replace(/0+$/, "");
    return `${match[1]}${whole}${fraction ? `.${fraction}` : ""}`;
  };

  try {
    const [statusResponse, statsResponse] = await Promise.all([
      fetch(statusEndpoint, { headers: { Accept: "application/json" }, signal: AbortSignal.timeout(8_000) }),
      fetch(statsEndpoint, { headers: { Accept: "application/json" }, signal: AbortSignal.timeout(8_000) })
    ]);
    const [statusPayload, statsPayload] = await Promise.all([
      statusResponse.json(),
      statsResponse.json()
    ]);
    const status = statusPayload?.data;
    const stats = statsPayload?.data;
    const expectedGenesis = "00006c52846d7db99bfa725340cbe956aeb56bec326ce4a809097de587738211e6b656a3a56a659ba52e6ce139055902";
    if (
      !statusResponse.ok
      || !statsResponse.ok
      || !statusPayload?.success
      || !statsPayload?.success
      || statusPayload.network_id !== "atho-mainnet"
      || statsPayload.network_id !== "atho-mainnet"
      || statusPayload.genesis_hash !== expectedGenesis
      || statsPayload.genesis_hash !== expectedGenesis
      || !status?.running
      || !status?.api_online
      || !status?.index?.ready
    ) {
      throw new Error("mainnet status response is not ready");
    }

    const height = new Intl.NumberFormat("en-US").format(Number(stats.height || 0));
    const blocksUntilHalving = new Intl.NumberFormat("en-US").format(Number(stats.blocks_until_next_era || 0));
    const currentReward = formatDecimal(stats.current_reward_atho);
    const nextReward = formatDecimal(stats.next_era_reward_atho);
    title.textContent = "Atho mainnet";
    note.textContent = status.safe_to_serve ? "Online and fully indexed" : "Synchronizing verified chain data";
    heightValue.textContent = height;
    supplyValue.textContent = `${formatDecimal(stats.circulating_supply)} ATHO`;
    halvingValue.textContent = `${blocksUntilHalving} blocks`;
    halvingReward.textContent = `${currentReward} to ${nextReward} ATHO`;
    band.classList.add("is-live");
    band.classList.remove("is-degraded");
  } catch {
    title.textContent = "Atho mainnet";
    note.textContent = "Coming soon";
    heightValue.textContent = "--";
    supplyValue.textContent = "--";
    halvingValue.textContent = "--";
    halvingReward.textContent = "Reward schedule";
    band.classList.remove("is-live");
    band.classList.add("is-degraded");
  } finally {
    networkStatusRefreshPending = false;
  }
}

function renderPage() {
  document.querySelectorAll('.header-cta').forEach(link=>{link.textContent='Download now';link.href='/releases';});
  renderHeroSignals();
  renderProtocolHighlights();
  renderRuntimePills();
  renderNetworkConstants();
  renderStats();
  renderCoreFeatures();
  renderHomepageAccess();
  renderEcosystem();
  renderEconomics();
  renderDeveloperPoints();
  renderDeveloperCommands();
  renderStatusCards();
  renderCommunityActions();
  renderFooterColumns();
  normalizeFooterBrand();
  renderSocialLinks();
  renderFooterDisclaimer();
  hydrateStaticHoverCards();
  enhanceNavigation();
  initMobileNavigationSections();
  markCurrentNavigation();
  window.addEventListener('hashchange', markCurrentNavigation);
  initMenu();
  initHeroMotion();
  initReveal();
  initYear();
  initSupplyCounter();
  initLaunchCountdown();
  hydrateStats();
  hydrateNetworkStatus();
  if (document.body.dataset.networkStatusEndpoint) {
    window.setInterval(hydrateNetworkStatus, 15_000);
  }
}

renderPage();
