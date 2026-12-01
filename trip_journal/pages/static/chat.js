// ADDED [PROMPT #42]: page-local history, polling transitions and citation focus.
(() => {
  const form = document.getElementById("ask-form");
  const question = form.elements.question;
  const history = form.elements.history;
  // CHANGED [PROMPT #43]: bound request history while keeping the full answer visible.
  const maxMessages = Number(history.dataset.maxMessages);
  const maxMessageChars = Number(history.dataset.maxMessageChars);
  const ask = form.querySelector('[type="submit"]');
  const clear = form.querySelector('[type="button"]');
  const error = document.getElementById("ask-error");
  const conversation = document.getElementById("conversation");
  const job = document.getElementById("ask-job");
  const panel = document.getElementById("cite-panel-chat");
  let questionShown = false;
  let opener;

  function busy(value) {
    form.setAttribute("aria-busy", String(value));
    ask.disabled = clear.disabled = question.readOnly = value;
  }

  // ADDED [PROMPT #43]: terminal errors keep the draft and leave the form ready to retry.
  function finish() {
    questionShown = false;
    job.replaceChildren();
    busy(false);
    question.focus();
  }

  function showQuestion() {
    if (questionShown) return;
    const message = document.createElement("p");
    message.className = "chat-question";
    message.textContent = question.value.trim();
    conversation.append(message);
    questionShown = true;
  }

  form.addEventListener("htmx:confirm", event => {
    if (ask.disabled) return event.preventDefault();
    const length = Array.from(question.value.trim()).length;
    if (!length || length > question.maxLength) {
      event.preventDefault();
      error.textContent = "Ask a question of 1-500 characters.";
      question.setAttribute("aria-invalid", "true");
      question.focus();
    }
  });
  form.addEventListener("htmx:beforeRequest", () => {
    busy(true);
    error.replaceChildren();
    question.removeAttribute("aria-invalid");
  });
  question.addEventListener("keydown", event => {
    if (event.ctrlKey && event.key === "Enter") {
      event.preventDefault();
      if (!ask.disabled) form.requestSubmit();
    }
  });

  document.addEventListener("htmx:beforeSwap", event => {
    const {target, xhr, requestConfig} = event.detail;
    if (target === job && [404, 422, 429, 503].includes(xhr.status)) {
      event.detail.shouldSwap = true;
    }
    if (target === panel && requestConfig.elt !== opener) event.detail.shouldSwap = false;
  });
  document.addEventListener("htmx:afterSwap", event => {
    if (event.detail.target === panel) {
      opener?.setAttribute("aria-expanded", "true");
      panel.querySelector("[data-close-citation]")?.focus();
      return;
    }
    if (event.target !== job && !job.contains(event.target)) return;
    const problem = job.querySelector("[data-code]");
    if (problem) {
      error.replaceChildren(problem);
      question.value = problem.dataset.question ?? question.value;
      if (problem.dataset.code === "bad_question") question.setAttribute("aria-invalid", "true");
      finish();
      return;
    }
    error.replaceChildren();
    if (job.querySelector('[data-state="running"]')) {
      showQuestion();
      return;
    }
    const exchange = job.querySelector("[data-history-ok]");
    if (!exchange) {
      error.textContent = "Could not load the answer. Try again.";
      finish();
      return;
    }
    if (exchange.dataset.historyOk === "true") {
      const {question: asked, answer} = exchange.dataset;
      const turns = JSON.parse(history.value);
      const chars = Array.from(answer);
      const content = chars.length > maxMessageChars
        ? chars.slice(0, maxMessageChars - 1).join("") + "\u2026"
        : answer;
      turns.push({role: "user", content: asked}, {role: "assistant", content});
      history.value = JSON.stringify(turns.slice(-maxMessages));
      if (questionShown) exchange.querySelector(".chat-question").remove();
      for (const button of exchange.querySelectorAll("button.cite")) {
        button.setAttribute("aria-label", "Source: " + button.textContent);
      }
      question.value = "";
    } else {
      showQuestion();
    }
    conversation.append(exchange);
    htmx.process(exchange);
    finish();
  });

  // CHANGED [PROMPT #43]: keep polling through transient failures without re-submitting the question.
  document.addEventListener("htmx:afterRequest", event => {
    const {xhr, requestConfig, successful} = event.detail;
    if (successful || !ask.disabled) return;
    if (requestConfig.elt === form) {
      error.textContent = xhr.status ? "Could not submit the question. Try again." : "Connection lost.";
      finish();
    } else if (job.contains(requestConfig.elt)) {
      if (xhr.status === 404 || xhr.status === 410) {
        error.textContent = "This answer is no longer available. Ask again.";
        finish();
      } else {
        const message = "Could not check answer progress. Retrying\u2026";
        if (error.textContent !== message) error.textContent = message;
      }
    }
  });

  conversation.addEventListener("htmx:beforeRequest", event => {
    const button = event.detail.elt;
    if (!button.matches("button.cite")) return;
    opener?.setAttribute("aria-expanded", "false");
    opener = button;
  });
  function closePanel() {
    panel.replaceChildren();
    opener?.setAttribute("aria-expanded", "false");
    opener?.focus();
    opener = null;
  }
  panel.addEventListener("click", event => {
    if (event.target.closest("[data-close-citation]")) closePanel();
  });
  panel.addEventListener("keydown", event => {
    if (event.key === "Escape") closePanel();
  });
  clear.addEventListener("click", () => {
    closePanel();
    conversation.replaceChildren();
    history.value = "[]";
    question.value = "";
    question.removeAttribute("aria-invalid");
    error.replaceChildren();
    question.focus();
  });
})();
