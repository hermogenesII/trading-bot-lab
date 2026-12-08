const $ = (selector) => document.querySelector(selector);

function splitRow(line) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((cell) => cell.trim());
}

function parseTables(markdown) {
  const lines = markdown.split(/\r?\n/);
  const tables = [];

  for (let i = 0; i < lines.length - 1; i += 1) {
    if (!lines[i].trim().startsWith("|")) continue;
    const headers = splitRow(lines[i]);
    const separator = splitRow(lines[i + 1]);
    if (!separator.every((cell) => /^:?-{3,}:?$/.test(cell))) continue;

    const rows = [];
    for (i += 2; i < lines.length && lines[i].trim().startsWith("|"); i += 1) {
      const cells = splitRow(lines[i]);
      if (cells.length === headers.length) rows.push(cells);
    }
    tables.push({ headers, rows });
  }
  return tables;
}

function plainText(markdownCell) {
  return markdownCell
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/`/g, "")
    .replace(/\*\*/g, "")
    .trim();
}

function markdownLink(markdownCell) {
  const match = markdownCell.match(/\[([^\]]+)\]\(([^)]+)\)/);
  return match ? { label: match[1], href: match[2] } : null;
}

function cellFor(row, headers, name) {
  const index = headers.indexOf(name);
  return index === -1 ? "" : row[index];
}

function tableInSection(markdown, sectionName, requiredHeaders) {
  const sectionStart = markdown.indexOf(`## ${sectionName}`);
  if (sectionStart === -1) return null;
  const afterSection = markdown.slice(sectionStart + sectionName.length + 3);
  const nextHeading = afterSection.search(/^## /m);
  const section = nextHeading === -1 ? afterSection : afterSection.slice(0, nextHeading);
  return parseTables(section).find((table) => requiredHeaders.every((header) => table.headers.includes(header))) || null;
}

function executionCount(pair) {
  const basket = pair.match(/\b(\d+)\s+FX pairs\b/i);
  return basket ? Number(basket[1]) : 1;
}

function sourceKey(row, headers) {
  const source = markdownLink(cellFor(row, headers, "Code"));
  if (!source) return plainText(cellFor(row, headers, "Bot"));
  const match = source.href.match(/(?:bots|repro)\/([^/]+)\/(?:src|repro)\//);
  return match ? match[1] : source.href;
}

function verdictGroup(verdict) {
  const text = verdict.toLowerCase();
  if (text.includes("rejected")) return "Rejected";
  if (text.includes("control")) return "Control";
  if (text.includes("candidate") || text.includes("promising") || text.includes("pass")) return "Promising / candidate";
  if (text.includes("needs more data")) return "Needs more data";
  return "Other";
}

function addTextCell(row, text, className = "") {
  const cell = document.createElement("td");
  if (className) cell.className = className;
  cell.textContent = text;
  row.append(cell);
  return cell;
}

function addSourceCell(row, markdownCell, markdownUrl) {
  const cell = document.createElement("td");
  const link = markdownLink(markdownCell);
  if (!link) {
    cell.textContent = plainText(markdownCell) || "—";
    row.append(cell);
    return;
  }

  try {
    const url = new URL(link.href, markdownUrl);
    if (url.protocol !== "http:" && url.protocol !== "https:") throw new Error("Unsupported link protocol");
    const anchor = document.createElement("a");
    anchor.href = url.href;
    anchor.textContent = link.label;
    if (url.origin !== window.location.origin) {
      anchor.target = "_blank";
      anchor.rel = "noopener noreferrer";
    }
    cell.append(anchor);
  } catch {
    cell.textContent = link.label;
  }
  row.append(cell);
}

function addVerdictCell(row, value) {
  const cell = document.createElement("td");
  const badge = document.createElement("span");
  const group = verdictGroup(plainText(value));
  badge.className = "verdict";
  if (group === "Rejected") badge.classList.add("verdict--rejected");
  if (group === "Control") badge.classList.add("verdict--control");
  if (group === "Promising / candidate") badge.classList.add("verdict--positive");
  badge.textContent = plainText(value);
  cell.append(badge);
  row.append(cell);
}

function renderResult(rowData, headers, markdownUrl) {
  const row = document.createElement("tr");
  const textColumns = ["Bot", "Pair", "TF", "Period", "Trades", "Net", "Gross", "PF", "Max DD", "Fees"];

  for (const name of textColumns) {
    const value = plainText(cellFor(rowData, headers, name));
    let className = "";
    if (["Net", "Gross", "Fees"].includes(name)) {
      if (/^[−-]/.test(value)) className = "number-negative";
      if (/^\+/.test(value)) className = "number-positive";
    }
    addTextCell(row, value || "—", className);
  }

  addVerdictCell(row, cellFor(rowData, headers, "Verdict"));
  addSourceCell(row, cellFor(rowData, headers, "Code"), markdownUrl);

  const repro = cellFor(rowData, headers, "Repro").match(/`([^`]+)`/);
  const reproCell = addTextCell(row, repro ? repro[1] : plainText(cellFor(rowData, headers, "Repro")) || "—");
  const reproCode = document.createElement("code");
  reproCode.textContent = reproCell.textContent;
  reproCell.textContent = "";
  reproCell.append(reproCode);
  return row;
}

function renderBlockedItems(markdown) {
  const list = $("#blocked-list");
  list.replaceChildren();
  const blocked = new Map();

  for (const table of parseTables(markdown)) {
    const statusIndex = table.headers.indexOf("Status");
    const strategyIndex = table.headers.indexOf("Strategy");
    if (statusIndex === -1 || strategyIndex === -1) continue;
    for (const row of table.rows) {
      if (!/\bblocked\b/i.test(row[statusIndex])) continue;
      blocked.set(plainText(row[strategyIndex]), { row, headers: table.headers });
    }
  }

  $("#blocked-count").textContent = String(blocked.size);
  if (blocked.size === 0) {
    const item = document.createElement("li");
    item.textContent = "No blocked strategies.";
    list.append(item);
    return;
  }

  const ledgerUrl = new URL("../strategies.md", window.location.href);
  for (const [name, entry] of blocked) {
    const item = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = name;
    item.append(title);

    const note = markdownLink(cellFor(entry.row, entry.headers, "Note"));
    if (note) {
      const separator = document.createTextNode(" · ");
      const anchor = document.createElement("a");
      try {
        const url = new URL(note.href, ledgerUrl);
        if (url.protocol === "http:" || url.protocol === "https:") anchor.href = url.href;
        else throw new Error("Unsupported link protocol");
        anchor.textContent = "pre-registration";
        item.append(separator, anchor);
      } catch {
        item.append(separator, document.createTextNode("blocked"));
      }
    }

    const detail = document.createElement("span");
    detail.className = "muted blocked-detail";
    detail.textContent = ` — ${plainText(cellFor(entry.row, entry.headers, "Family"))}; not run`;
    item.append(detail);
    list.append(item);
  }
}

function renderControl(control, markdownUrl) {
  const target = $("#control-content");
  target.replaceChildren();
  const row = control.rows[0];
  if (!row) {
    target.textContent = "No frozen control record is listed.";
    return 0;
  }

  const values = [
    ["Bot", plainText(cellFor(row, control.headers, "Bot"))],
    ["Market", plainText(cellFor(row, control.headers, "Pair"))],
    ["Period", plainText(cellFor(row, control.headers, "Period"))],
    ["Trades", plainText(cellFor(row, control.headers, "Trades"))],
    ["Net", plainText(cellFor(row, control.headers, "Net"))],
    ["Gross", plainText(cellFor(row, control.headers, "Gross"))],
    ["Profit factor", plainText(cellFor(row, control.headers, "PF"))],
    ["Verdict", plainText(cellFor(row, control.headers, "Verdict"))],
  ];
  for (const [term, value] of values) {
    const label = document.createElement("dt");
    label.textContent = term;
    const detail = document.createElement("dd");
    detail.textContent = value || "—";
    target.append(label, detail);
  }

  const sourceLabel = document.createElement("dt");
  sourceLabel.textContent = "Code";
  const sourceValue = document.createElement("dd");
  const link = markdownLink(cellFor(row, control.headers, "Code"));
  if (link) {
    const anchor = document.createElement("a");
    try {
      const url = new URL(link.href, markdownUrl);
      anchor.href = url.href;
      anchor.textContent = link.label;
      if (url.origin !== window.location.origin) {
        anchor.target = "_blank";
        anchor.rel = "noopener noreferrer";
      }
      sourceValue.append(anchor);
    } catch {
      sourceValue.textContent = link.label;
    }
  } else {
    sourceValue.textContent = "—";
  }
  target.append(sourceLabel, sourceValue);
  return executionCount(plainText(cellFor(row, control.headers, "Pair")));
}

function setupFilters(rows, headers) {
  const search = $("#search");
  const verdict = $("#verdict-filter");
  const tbody = $("#results-body");
  const empty = $("#results-empty");
  const count = $("#visible-count");
  const groups = [...new Set(rows.map((row) => verdictGroup(plainText(cellFor(row, headers, "Verdict")))))].sort();

  for (const group of groups) {
    const option = document.createElement("option");
    option.value = group;
    option.textContent = group;
    verdict.append(option);
  }

  function update() {
    const query = search.value.trim().toLowerCase();
    const group = verdict.value;
    const visible = rows.filter((row) => {
      const rowText = row.map(plainText).join(" ").toLowerCase();
      const matchesSearch = !query || rowText.includes(query);
      const matchesVerdict = !group || verdictGroup(plainText(cellFor(row, headers, "Verdict"))) === group;
      return matchesSearch && matchesVerdict;
    });

    tbody.replaceChildren(...visible.map((row) => renderResult(row, headers, new URL("../index.md", window.location.href))));
    count.textContent = `${visible.length} of ${rows.length} records`;
    empty.hidden = visible.length !== 0;
  }

  search.disabled = false;
  verdict.disabled = false;
  search.addEventListener("input", update);
  verdict.addEventListener("change", update);
  update();
}

async function loadMarkdown(path) {
  const response = await fetch(path, { cache: "no-cache" });
  if (!response.ok) throw new Error(`Could not load ${path} (${response.status})`);
  return response.text();
}

async function start() {
  const status = $("#load-status");
  const error = $("#load-error");
  try {
    const [indexMarkdown, strategiesMarkdown] = await Promise.all([
      loadMarkdown("../index.md"),
      loadMarkdown("../strategies.md"),
    ]);
    const results = tableInSection(indexMarkdown, "Tested strategy tally", ["Bot", "Pair", "Trades", "Verdict", "Code", "Repro"]);
    const control = tableInSection(indexMarkdown, "Controls", ["Bot", "Pair", "Trades", "Verdict", "Code", "Repro"]);
    if (!results || !control) throw new Error("The research index tables could not be found.");

    const testedBots = new Set(results.rows.map((row) => sourceKey(row, results.headers)));
    const strategyRuns = results.rows.reduce((sum, row) => sum + executionCount(plainText(cellFor(row, results.headers, "Pair"))), 0);
    const controlRuns = renderControl(control, new URL("../index.md", window.location.href));

    $("#tested-count").textContent = String(testedBots.size);
    $("#record-count").textContent = String(results.rows.length);
    $("#backtest-count").textContent = String(strategyRuns + controlRuns);
    renderBlockedItems(strategiesMarkdown);
    setupFilters(results.rows, results.headers);
    status.hidden = true;
  } catch (cause) {
    status.hidden = true;
    error.hidden = false;
    console.error("Strategy dashboard failed to load", cause);
  }
}

start();
