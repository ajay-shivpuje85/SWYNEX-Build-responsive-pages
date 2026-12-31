"use strict";

const DATA_URL = "data/services.json";
const DISPLAY_DATA_URL = "data/service-display-data.json";
const SVG_NS = "http://www.w3.org/2000/svg";

async function loadServices() {
  const [serviceResponse, displayResponse] = await Promise.all([
    fetch(DATA_URL),
    fetch(DISPLAY_DATA_URL),
  ]);
  if (!serviceResponse.ok || !displayResponse.ok) {
    throw new Error("Could not load local service or display data.");
  }
  const [services, displayData] = await Promise.all([
    serviceResponse.json(),
    displayResponse.json(),
  ]);
  if (!Array.isArray(services) || !displayData || typeof displayData !== "object") {
    throw new Error("Local service data must be a list.");
  }
  for (const service of services) {
    const display = displayData[service.service_id];
    if (
      !display ||
      typeof display.display_name !== "string" ||
      typeof display.category !== "string" ||
      typeof display.description !== "string" ||
      typeof display.icon !== "string"
    ) {
      throw new Error(`Display details are missing for ${service.service_id}.`);
    }
  }
  return { services, displayData };
}

function text(target, value) {
  target.textContent = String(value);
}

function priceText(price) {
  return String(price);
}

function serviceIcon(path, className = "service-icon") {
  const wrapper = document.createElement("span");
  wrapper.className = className;
  wrapper.setAttribute("aria-hidden", "true");
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("focusable", "false");
  const shape = document.createElementNS(SVG_NS, "path");
  shape.setAttribute("d", path);
  shape.setAttribute("fill", "none");
  shape.setAttribute("stroke", "currentColor");
  shape.setAttribute("stroke-width", "1.55");
  shape.setAttribute("stroke-linecap", "round");
  shape.setAttribute("stroke-linejoin", "round");
  svg.append(shape);
  wrapper.append(svg);
  return wrapper;
}

function renderBrowse(services, displayData) {
  const list = document.querySelector("#service-list");
  const count = document.querySelector("#result-count");
  const search = document.querySelector("#service-search");
  const categoryFilter = document.querySelector("#category-filter");
  const timeFilter = document.querySelector("#time-filter");
  const empty = document.querySelector("#empty-state");
  const error = document.querySelector("#data-error");
  const categories = [...new Set(services.map((service) => displayData[service.service_id].category))].sort();
  const times = [...new Set(services.map((service) => service.available_slot))].sort();
  for (const [select, values] of [[categoryFilter, categories], [timeFilter, times]]) {
    for (const value of values) {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = value;
      select.append(option);
    }
  }

  const filter = () => {
    const query = search.value.trim().toLocaleLowerCase();
    const selectedCategory = categoryFilter.value;
    const selectedTime = timeFilter.value;
    const matches = services.filter((service) => {
      const display = displayData[service.service_id];
      const matchesQuery = [
        display.display_name,
        service.name,
        service.service_id,
      ].some((value) => value.toLocaleLowerCase().includes(query));
      return (
        matchesQuery &&
        (!selectedCategory || display.category === selectedCategory) &&
        (!selectedTime || service.available_slot === selectedTime)
      );
    });
    list.replaceChildren();
    for (const service of matches) {
      const display = displayData[service.service_id];
      const article = document.createElement("article");
      article.className = "service-card";
      const top = document.createElement("div");
      top.className = "service-card-top";
      const icon = serviceIcon(display.icon);
      const id = document.createElement("span");
      id.className = "service-id";
      text(id, service.service_id);
      top.append(icon, id);

      const category = document.createElement("span");
      category.className = "category-label";
      text(category, display.category);
      const heading = document.createElement("h3");
      text(heading, display.display_name);
      const sourceName = document.createElement("p");
      sourceName.className = "source-name";
      text(sourceName, `Source name: ${service.name}`);
      const description = document.createElement("p");
      description.className = "service-description";
      text(description, display.description);
      const facts = document.createElement("dl");
      facts.className = "card-facts";
      for (const [label, value] of [
        ["Duration", `${service.duration_min} min`],
        ["Price", priceText(service.price)],
        ["Available", service.available_slot],
      ]) {
        const row = document.createElement("div");
        const term = document.createElement("dt");
        const detail = document.createElement("dd");
        text(term, label);
        text(detail, value);
        row.append(term, detail);
        facts.append(row);
      }
      const link = document.createElement("a");
      link.className = "button button-teal card-book";
      link.href = `service.html?service_id=${encodeURIComponent(service.service_id)}`;
      text(link, "Book now");
      link.setAttribute("aria-label", `Book ${display.display_name}, service ${service.service_id}`);
      const arrow = document.createElement("span");
      arrow.setAttribute("aria-hidden", "true");
      text(arrow, "→");
      link.append(arrow);
      article.append(top, category, heading, sourceName, description, facts, link);
      list.append(article);
    }
    text(count, `${matches.length} ${matches.length === 1 ? "service" : "services"} available`);
    empty.hidden = matches.length > 0;
  };

  search.addEventListener("input", filter);
  categoryFilter.addEventListener("change", filter);
  timeFilter.addEventListener("change", filter);
  document.querySelector("#filter-form").addEventListener("reset", () => {
    requestAnimationFrame(filter);
  });
  document.querySelector("#empty-clear").addEventListener("click", () => {
    document.querySelector("#filter-form").reset();
    search.focus();
  });
  error.hidden = true;
  list.setAttribute("aria-busy", "false");
  filter();
}

function readServiceId() {
  return new URLSearchParams(window.location.search).get("service_id");
}

function renderService(services, displayData) {
  const service = services.find((item) => item.service_id === readServiceId());
  document.querySelector("#service-loading").hidden = true;
  if (!service) {
    document.querySelector("#service-missing").hidden = false;
    return;
  }
  const display = displayData[service.service_id];
  document.querySelector("#service-content").hidden = false;
  document.title = `${display.display_name} — Slotwise`;
  text(document.querySelector("#service-name"), display.display_name);
  text(document.querySelector("#service-source-name"), service.name);
  text(document.querySelector("#service-description"), display.description);
  document.querySelector("#service-detail-icon").replaceWith(
    serviceIcon(display.icon, "detail-icon detail-service-icon"),
  );
  text(document.querySelector("#service-category"), display.category);
  text(document.querySelector("#service-id"), service.service_id);
  text(document.querySelector("#service-duration"), `${service.duration_min} minutes`);
  text(document.querySelector("#service-price"), priceText(service.price));
  text(document.querySelector("#service-slot"), service.available_slot);

  const select = document.querySelector("#slot-select");
  const option = document.createElement("option");
  option.value = service.available_slot;
  option.textContent = service.available_slot;
  select.append(option);
  const error = document.querySelector("#slot-error");
  document.querySelector("#booking-form").addEventListener("submit", (event) => {
    event.preventDefault();
    if (select.value !== service.available_slot) {
      error.hidden = false;
      select.setAttribute("aria-invalid", "true");
      select.focus();
      return;
    }
    error.hidden = true;
    select.removeAttribute("aria-invalid");
    const params = new URLSearchParams({
      service_id: service.service_id,
      slot: select.value,
    });
    window.location.href = `confirmation.html?${params.toString()}`;
  });
  select.addEventListener("change", () => {
    if (select.value === service.available_slot) {
      error.hidden = true;
      select.removeAttribute("aria-invalid");
    }
  });
}

function renderConfirmation(services, displayData) {
  const params = new URLSearchParams(window.location.search);
  const service = services.find((item) => item.service_id === params.get("service_id"));
  const slot = params.get("slot");
  document.querySelector("#confirmation-loading").hidden = true;
  if (!service || slot !== service.available_slot) {
    document.querySelector("#confirmation-invalid").hidden = false;
    return;
  }
  const display = displayData[service.service_id];
  document.querySelector("#confirmation-content").hidden = false;
  text(document.querySelector("#summary-name"), display.display_name);
  text(document.querySelector("#summary-source-name"), service.name);
  text(document.querySelector("#summary-id"), service.service_id);
  text(document.querySelector("#summary-duration"), `${service.duration_min} minutes`);
  text(document.querySelector("#summary-price"), priceText(service.price));
  text(document.querySelector("#summary-slot"), slot);
}

async function start() {
  const page = document.body.dataset.page;
  try {
    const { services, displayData } = await loadServices();
    if (page === "browse") renderBrowse(services, displayData);
    if (page === "service") renderService(services, displayData);
    if (page === "confirmation") renderConfirmation(services, displayData);
  } catch (error) {
    if (page === "browse") {
      document.querySelector("#service-list").setAttribute("aria-busy", "false");
      document.querySelector("#result-count").textContent = "Services are unavailable.";
      document.querySelector("#data-error").hidden = false;
    } else {
      const target = document.querySelector(
        page === "service" ? "#service-loading" : "#confirmation-loading",
      );
      target.textContent = `${error.message} Return to the service list and try again after rebuilding.`;
      target.setAttribute("role", "alert");
    }
  }
}

start();
