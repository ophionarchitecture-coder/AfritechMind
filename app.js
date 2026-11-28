
"use strict";

// ============================================
// AFRITECHMIND Ã¢â‚¬â€ APPLICATION CORE
// ============================================

const STORAGE_KEY = "afritechmind_v1";

const defaultData = {
  budget: 5000,
  expenses: [],
  income: [],
  savings: [],
  studySessions: [],
  quizProgress: {},
  studyHistory: [],
  lastStudiedSession: null
};

// --------------------------------------------
// LOAD AND PRESERVE EXISTING USER DATA
// --------------------------------------------

function loadData() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};

    return {
      ...defaultData,
      ...saved,
      expenses: Array.isArray(saved.expenses) ? saved.expenses : [],
      income: Array.isArray(saved.income) ? saved.income : [],
      savings: Array.isArray(saved.savings) ? saved.savings : [],
      studySessions: Array.isArray(saved.studySessions)
        ? saved.studySessions : [],
      quizProgress: saved.quizProgress &&
        typeof saved.quizProgress === "object" &&
        !Array.isArray(saved.quizProgress)
          ? saved.quizProgress : {},
      studyHistory: Array.isArray(saved.studyHistory)
        ? saved.studyHistory : [],
      lastStudiedSession: typeof saved.lastStudiedSession === "string"
        ? saved.lastStudiedSession : null
    };
  } catch (error) {
    console.error("Could not load saved data:", error);
    return { ...defaultData };
  }
}

let data = loadData();

// --------------------------------------------
// UTILITIES
// --------------------------------------------

const money = value =>
  new Intl.NumberFormat("en-NG", {
    style: "currency",
    currency: "NGN",
    maximumFractionDigits: 0
  }).format(Number(value) || 0);

const getElement = id => document.getElementById(id);

function saveData() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    return true;
  } catch (error) {
    console.error("Could not save data:", error);
    alert("Your data could not be saved. Check your browser storage.");
    return false;
  }
}

function totalExpenses() {
  return data.expenses.reduce(
    (sum, item) => sum + Number(item.amount || 0), 0
  );
}

function totalIncome() {
  return data.income.reduce(
    (sum, item) => sum + Number(item.amount || 0), 0
  );
}

// All money in a vault remains reserved until released.
function totalSavings() {
  return data.savings.reduce(
    (sum, vault) => sum + Number(vault.amount || 0), 0
  );
}

function availableBalance() {
  return Number(data.budget || 0)
    + totalIncome()
    - totalExpenses()
    - totalSavings();
}

function isVaultLocked(vault) {
  if (vault.type === "goal") {
    return Number(vault.amount) < Number(vault.target);
  }

  return Date.now() < Number(vault.unlockAt);
}

function safeText(value) {
  return String(value).replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;"
  })[character]);
}

// --------------------------------------------
// DASHBOARD
// --------------------------------------------

function updateDashboard() {
  const balance = getElement("balance");
  const spent = getElement("spent");
  const activityList = getElement("activityList");

  if (balance) balance.textContent = money(availableBalance());
  if (spent) spent.textContent = money(totalExpenses());

  if (!activityList) return;

  const activities = [
    ...data.expenses.map(item => ({
      description: item.description,
      amount: -Number(item.amount),
      date: item.date,
      type: "expense"
    })),
    ...data.income.map(item => ({
      description: item.description,
      amount: Number(item.amount),
      date: item.date,
      type: "income"
    })),
    ...data.savings.map(item => ({
      description: `Savings vault: ${item.name}`,
      amount: -Number(item.amount),
      date: item.createdAt,
      type: "savings"
    }))
  ];

  activities.sort(
    (a, b) => new Date(b.date || 0) - new Date(a.date || 0)
  );

  activityList.innerHTML = "";

  if (!activities.length) {
    activityList.textContent = "Your activity will appear here.";
    activityList.className = "empty-state";
    return;
  }

  activityList.className = "";

  activities.slice(0, 8).forEach(item => {
    const row = document.createElement("div");
    row.className = "activity-item";

    const name = document.createElement("span");
    name.textContent = item.description;

    const amount = document.createElement("strong");
    amount.textContent =
      (item.amount < 0 ? "Ã¢Ë†â€™" : "+") + money(Math.abs(item.amount));

    row.append(name, amount);
    activityList.append(row);
  });
}

// --------------------------------------------
// INTERNET CONNECTION
// --------------------------------------------

function updateConnection() {
  const online = navigator.onLine;

  const text = getElement("connectionText");
  const dot = getElement("connectionDot");

  if (text) {
    text.textContent = online
      ? "Internet connected"
      : "Offline mode";
  }

  if (dot) {
    dot.classList.toggle("online", online);
  }
}

// --------------------------------------------
// MONEY WORKSPACE
// --------------------------------------------

function moneyWorkspace() {
  return `
    <div class="money-overview">
      <div class="money-panel">
        <span>Available to spend</span>
        <h2 id="moneyAvailable">${money(availableBalance())}</h2>
      </div>

      <div class="money-panel">
        <span>Reserved in savings</span>
        <h2 id="moneyLocked">${money(totalSavings())}</h2>
      </div>
    </div>

    <section class="vault-section">
      <h3>Add available funds</h3>
      <label for="incomeDescription">Source of funds</label>
      <input class="field" id="incomeDescription"
        placeholder="e.g. Allowance, salary or sales">

      <label for="incomeAmount">Amount (Ã¢â€šÂ¦)</label>
      <input class="field" id="incomeAmount"
        type="number" min="1" step="1" placeholder="e.g. 10000">

      <button class="primary-button" id="incomeButton">
        Add funds
      </button>
      <div id="incomeResult" aria-live="polite"></div>
    </section>

    <section class="vault-section">
      <h3>Record an expense</h3>
      <label for="expenseDescription">What did you spend on?</label>
      <input class="field" id="expenseDescription"
        placeholder="e.g. Transport">

      <label for="expenseAmount">Amount (Ã¢â€šÂ¦)</label>
      <input class="field" id="expenseAmount"
        type="number" min="1" step="1" placeholder="e.g. 500">

      <button class="primary-button" id="expenseButton">
        Save expense
      </button>
      <div id="moneyResult" aria-live="polite"></div>
    </section>

    <section class="vault-section">
      <h3>Create a Savings Vault</h3>
      <p>Set money aside and keep it reserved until your conditions are met.</p>

      <label for="vaultName">Savings name</label>
      <input class="field" id="vaultName"
        placeholder="e.g. New laptop">

      <label for="vaultAmount">Initial deposit (Ã¢â€šÂ¦)</label>
      <input class="field" id="vaultAmount"
        type="number" min="1" step="1" placeholder="e.g. 2000">

      <label for="vaultType">Savings method</label>
      <select class="field" id="vaultType">
        <option value="fixed">Fixed-period savings</option>
        <option value="goal">Goal-based savings</option>
      </select>

      <div id="fixedOptions">
        <label for="vaultDays">Lock period</label>
        <select class="field" id="vaultDays">
          <option value="7">7 days</option>
          <option value="30">30 days</option>
          <option value="90">3 months (90 days)</option>
          <option value="180">6 months (180 days)</option>
          <option value="365">1 year (365 days)</option>
        </select>
      </div>

      <div id="goalOptions" hidden>
        <label for="vaultTarget">Savings target (Ã¢â€šÂ¦)</label>
        <input class="field" id="vaultTarget"
          type="number" min="1" step="1" placeholder="e.g. 50000">
      </div>

      <button class="primary-button" id="createVaultButton">
        Create savings vault
      </button>
      <div id="vaultResult" aria-live="polite"></div>
    </section>

    <section class="vault-section">
      <div class="vault-heading">
        <h3>My Savings Vaults</h3>
        <strong id="vaultTotal">${money(totalSavings())}</strong>
      </div>
      <div id="vaultList"></div>
    </section>

    <p class="vault-note">
      Important: This is an app-level savings record stored on this
      device. It does not transfer money to a bank or prevent access
      through your bank account. Back up your records regularly.
    </p>
  `;
}

// --------------------------------------------
// REFRESH MONEY WORKSPACE
// --------------------------------------------

function refreshMoneyWorkspace() {
  const available = getElement("moneyAvailable");
  const locked = getElement("moneyLocked");
  const vaultTotal = getElement("vaultTotal");

  if (available) available.textContent = money(availableBalance());
  if (locked) locked.textContent = money(totalSavings());
  if (vaultTotal) vaultTotal.textContent = money(totalSavings());

  renderVaults();
}

// --------------------------------------------
// ADD FUNDS
// --------------------------------------------

function addFunds() {
  const description = getElement("incomeDescription").value.trim();
  const amount = Number(getElement("incomeAmount").value);
  const result = getElement("incomeResult");

  if (!description || !Number.isSafeInteger(amount) || amount <= 0) {
    result.textContent = "Enter a description and a valid whole amount.";
    return;
  }

  data.income.push({
    description,
    amount,
    date: new Date().toISOString()
  });

  if (!saveData()) return;

  updateDashboard();
  refreshMoneyWorkspace();

  result.textContent = `Added ${money(amount)} successfully.`;

  getElement("incomeDescription").value = "";
  getElement("incomeAmount").value = "";
}

// --------------------------------------------
// RECORD EXPENSE
// --------------------------------------------

function addExpense() {
  const description = getElement("expenseDescription").value.trim();
  const amount = Number(getElement("expenseAmount").value);
  const result = getElement("moneyResult");

  if (!description || !Number.isSafeInteger(amount) || amount <= 0) {
    result.textContent = "Enter a description and a valid whole amount.";
    return;
  }

  if (amount > availableBalance()) {
    result.textContent =
      "Insufficient available funds. Your reserved savings cannot be spent.";
    return;
  }

  data.expenses.push({
    description,
    amount,
    date: new Date().toISOString()
  });

  if (!saveData()) return;

  updateDashboard();
  refreshMoneyWorkspace();

  result.textContent = `Saved expense: ${money(amount)}.`;

  getElement("expenseDescription").value = "";
  getElement("expenseAmount").value = "";
}

// --------------------------------------------
// CREATE SAVINGS VAULT
// --------------------------------------------

function createVault() {
  const name = getElement("vaultName").value.trim();
  const amount = Number(getElement("vaultAmount").value);
  const type = getElement("vaultType").value;
  const result = getElement("vaultResult");

  if (!name || !Number.isSafeInteger(amount) || amount <= 0) {
    result.textContent = "Enter a name and a valid deposit.";
    return;
  }

  if (amount > availableBalance()) {
    result.textContent = "You do not have enough available funds.";
    return;
  }

  const vault = {
    id: crypto.randomUUID(),
    name,
    amount,
    type,
    createdAt: new Date().toISOString(),
    target: null,
    days: null,
    unlockAt: null
  };

  if (type === "fixed") {
    const days = Number(getElement("vaultDays").value);

    if (!Number.isInteger(days) || days <= 0) {
      result.textContent = "Choose a valid savings period.";
      return;
    }

    vault.days = days;
    vault.unlockAt = Date.now() + days * 24 * 60 * 60 * 1000;
  } else {
    const target = Number(getElement("vaultTarget").value);

    if (!Number.isSafeInteger(target) || target <= 0) {
      result.textContent = "Enter a valid savings target.";
      return;
    }

    if (target < amount) {
      result.textContent =
        "Your savings target cannot be lower than your initial deposit.";
      return;
    }

    vault.target = target;
  }

  data.savings.push(vault);

  if (!saveData()) {
    data.savings.pop();
    return;
  }

  updateDashboard();
  refreshMoneyWorkspace();

  result.textContent = `Savings vault "${name}" created.`;

  getElement("vaultName").value = "";
  getElement("vaultAmount").value = "";
  getElement("vaultTarget").value = "";
}

// --------------------------------------------
// ADD MONEY TO AN EXISTING VAULT
// --------------------------------------------

function contributeToVault(id) {
  const vault = data.savings.find(item => item.id === id);

  if (!vault) return;

  if (!isVaultLocked(vault)) {
    alert("This vault is already eligible for release.");
    return;
  }

  const amountText = prompt("How much would you like to add? (Ã¢â€šÂ¦)");

  if (amountText === null) return;

  const amount = Number(amountText);

  if (!Number.isSafeInteger(amount) || amount <= 0) {
    alert("Enter a valid whole amount.");
    return;
  }

  if (amount > availableBalance()) {
    alert("You do not have enough available funds.");
    return;
  }

  if (vault.type === "goal" &&
      vault.amount + amount > vault.target) {
    alert("That contribution exceeds your savings target.");
    return;
  }

  vault.amount += amount;

  if (!saveData()) {
    vault.amount -= amount;
    return;
  }

  updateDashboard();
  refreshMoneyWorkspace();
}

// --------------------------------------------
// RELEASE SAVINGS
// --------------------------------------------

function releaseVault(id) {
  const index = data.savings.findIndex(item => item.id === id);

  if (index === -1) return;

  const vault = data.savings[index];

  if (isVaultLocked(vault)) {
    alert("This savings vault is still locked.");
    return;
  }

  const confirmed = confirm(
    `Release ${money(vault.amount)} from "${vault.name}"?`
  );

  if (!confirmed) return;

  data.savings.splice(index, 1);

  if (!saveData()) {
    data.savings.splice(index, 0, vault);
    return;
  }

  updateDashboard();
  refreshMoneyWorkspace();

  alert(`${money(vault.amount)} has been released to your available balance.`);
}

// --------------------------------------------
// DISPLAY SAVINGS VAULTS
// --------------------------------------------

function renderVaults() {
  const list = getElement("vaultList");
  if (!list) return;

  list.innerHTML = "";

  if (!data.savings.length) {
    const empty = document.createElement("p");
    empty.className = "vault-empty";
    empty.textContent = "You have not created a savings vault yet.";
    list.append(empty);
    return;
  }

  data.savings.forEach(vault => {
    const locked = isVaultLocked(vault);

    const card = document.createElement("div");
    card.className = "vault-card";

    const heading = document.createElement("div");
    heading.className = "vault-heading";

    const name = document.createElement("h4");
    name.textContent = vault.name;

    const status = document.createElement("span");
    status.textContent = locked ? "LOCKED" : "READY TO RELEASE";

    heading.append(name, status);

    const amount = document.createElement("h3");
    amount.textContent = money(vault.amount);

    const details = document.createElement("p");

    if (vault.type === "goal") {
      const percentage = Math.min(
        100,
        Math.round((vault.amount / vault.target) * 100)
      );

      details.textContent =
        `Goal: ${money(vault.target)} Ã‚Â· ${percentage}% complete`;
    } else {
      details.textContent = locked
        ? `Fixed savings Ã‚Â· ${vault.days} days Ã‚Â· Unlocks ${new Date(vault.unlockAt).toLocaleDateString()}`
        : "Your fixed savings period has ended.";
    }

    const progress = document.createElement("div");
    progress.className = "vault-progress";

    const fill = document.createElement("div");

    if (vault.type === "goal") {
      fill.style.width = `${Math.min(
        100,
        (vault.amount / vault.target) * 100
      )}%`;
    } else {
      const elapsed = Date.now() - new Date(vault.createdAt).getTime();
      const duration = vault.days * 24 * 60 * 60 * 1000;

      fill.style.width = `${Math.min(
        100,
        Math.max(0, elapsed / duration * 100)
      )}%`;
    }

    progress.append(fill);

    const actions = document.createElement("div");
    actions.className = "vault-actions";

    if (locked) {
      const addButton = document.createElement("button");
      addButton.className = "secondary-button";
      addButton.textContent = "Add to savings";
      addButton.addEventListener("click", () =>
        contributeToVault(vault.id)
      );
      actions.append(addButton);
    } else {
      const releaseButton = document.createElement("button");
      releaseButton.className = "primary-button";
      releaseButton.textContent = "Release savings";
      releaseButton.addEventListener("click", () =>
        releaseVault(vault.id)
      );
      actions.append(releaseButton);
    }

    card.append(heading, amount, details, progress, actions);
    list.append(card);
  });
}

// --------------------------------------------
// --------------------------------------------
// --------------------------------------------
// SAFE MARKDOWN RENDERER
// --------------------------------------------

function renderMarkdown(container, markdown) {
  container.replaceChildren();

  const lines = String(markdown || "").split(/\r?\n/);
  let currentList = null;

  function addInlineText(parent, text) {
    const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;
    let lastIndex = 0;
    let match;

    while ((match = pattern.exec(text)) !== null) {
      if (match.index > lastIndex) {
        parent.append(
          document.createTextNode(text.slice(lastIndex, match.index))
        );
      }

      const token = match[0];
      let element;

      if (token.startsWith("**")) {
        element = document.createElement("strong");
        element.textContent = token.slice(2, -2);
      } else if (token.startsWith("`")) {
        element = document.createElement("code");
        element.textContent = token.slice(1, -1);
      } else {
        element = document.createElement("em");
        element.textContent = token.slice(1, -1);
      }

      parent.append(element);
      lastIndex = pattern.lastIndex;
    }

    if (lastIndex < text.length) {
      parent.append(
        document.createTextNode(text.slice(lastIndex))
      );
    }
  }

  function closeList() {
    currentList = null;
  }

  lines.forEach(line => {
    const trimmed = line.trim();

    if (!trimmed) {
      closeList();
      return;
    }

    const heading = trimmed.match(/^(#{1,3})\s+(.+)$/);

    if (heading) {
      closeList();

      const level = heading[1].length;
      const element = document.createElement("h" + level);

      addInlineText(element, heading[2]);
      container.append(element);
      return;
    }

    const bullet = trimmed.match(/^[-*]\s+(.+)$/);
    const numbered = trimmed.match(/^\d+[.)]\s+(.+)$/);

    if (bullet || numbered) {
      const type = bullet ? "ul" : "ol";

      if (!currentList || currentList.tagName.toLowerCase() !== type) {
        closeList();
        currentList = document.createElement(type);
        container.append(currentList);
      }

      const item = document.createElement("li");
      addInlineText(item, (bullet || numbered)[1]);
      currentList.append(item);
      return;
    }

    closeList();

    const paragraph = document.createElement("p");
    addInlineText(paragraph, trimmed);
    container.append(paragraph);
  });
}
// LOCAL AI CONNECTION
// --------------------------------------------

async function requestLocalAI(prompt, button, result) {
  const originalText = button.textContent;

  button.disabled = true;
  button.textContent = "AI is thinking...";
  result.textContent = "Connecting to your local AI model...";

  try {
    const response = await fetch(window.AFRITECHMIND_API_BASE_URL + "/api/ai/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ prompt })
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "The AI request failed.");
    }

    if (!data.success || !data.answer) {
      throw new Error("The AI returned an empty response.");
    }

    renderMarkdown(result, data.answer);
    result.style.whiteSpace = "pre-wrap";

  } catch (error) {
    console.error("Local AI error:", error);

    result.textContent =
      "Could not connect to local AI. Make sure the backend and Ollama are running.\n\n" +
      "Details: " + error.message;

  } finally {
    button.disabled = false;
    button.textContent = originalText;
  }
}

// --------------------------------------------
// --------------------------------------------
// STUDY SESSION AND QUIZ ENGINE
// --------------------------------------------

function createStudyId() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") {
    return window.crypto.randomUUID();
  }

  return "study-" + Date.now() + "-" +
    Math.random().toString(36).slice(2, 10);
}

function parseStudyResponse(raw) {
  let cleaned = raw.trim()
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/, "");

  const firstBrace = cleaned.indexOf("{");
  const lastBrace = cleaned.lastIndexOf("}");

  if (firstBrace === -1 || lastBrace === -1) {
    throw new Error("The AI did not return valid study data.");
  }

  cleaned = cleaned.slice(firstBrace, lastBrace + 1);

  // Repair literal control characters inside JSON strings.
  let repaired = "";
  let insideString = false;
  let escaped = false;

  for (let i = 0; i < cleaned.length; i++) {
    const character = cleaned[i];
    const code = cleaned.charCodeAt(i);

    if (insideString) {
      if (escaped) {
        repaired += character;
        escaped = false;
        continue;
      }

      if (character === "\\") {
        repaired += character;
        escaped = true;
        continue;
      }

      if (character === '"') {
        repaired += character;
        insideString = false;
        continue;
      }

      if (character === "\n") {
        repaired += "\\n";
        continue;
      }

      if (character === "\r") {
        repaired += "\\r";
        continue;
      }

      if (character === "\t") {
        repaired += "\\t";
        continue;
      }

      if (code < 32) {
        repaired += " ";
        continue;
      }

      repaired += character;
      continue;
    }

    if (character === '"') {
      insideString = true;
    }

    repaired += character;
  }

  const parsed = JSON.parse(repaired);

  if (
    typeof parsed.lesson !== "string" ||
    !parsed.lesson.trim() ||
    !Array.isArray(parsed.questions) ||
    parsed.questions.length !== 5
  ) {
    throw new Error(
      "The study response must contain a lesson and exactly five questions."
    );
  }

  parsed.questions.forEach((question, index) => {
    const validOptions =
      Array.isArray(question.options) &&
      question.options.length === 4 &&
      question.options.every(option =>
        option &&
        typeof option.id === "string" &&
        typeof option.text === "string" &&
        option.text.trim()
      );

    const validAnswer = validOptions &&
      question.options.some(
        option => option.id === question.correctAnswer
      );

    if (
      typeof question.question !== "string" ||
      !question.question.trim() ||
      !validOptions ||
      !validAnswer ||
      typeof question.explanation !== "string"
    ) {
      throw new Error(
        "Question " + (index + 1) + " has an invalid format."
      );
    }
  });

  return parsed;
}
function saveStudySession(session) {
  session.updatedAt = new Date().toISOString();

  const index = data.studySessions.findIndex(
    item => item.id === session.id
  );

  if (index === -1) {
    data.studySessions.unshift(session);
  } else {
    data.studySessions[index] = session;
  }

  data.lastStudiedSession = session.id;
  data.quizProgress[session.id] = {
    answers: session.answers,
    submitted: session.submitted,
    score: session.score
  };

  return saveData();
}

function renderStudySession(session) {
  const result = getElement("studyResult");
  if (!result) return;

  result.replaceChildren();

  const heading = document.createElement("h3");
  heading.textContent = session.topic;
  result.append(heading);

  const lesson = document.createElement("div");
  lesson.className = "study-lesson";
  renderMarkdown(lesson, session.lesson);
  result.append(lesson);

  const quizHeading = document.createElement("h3");
  quizHeading.textContent = "Test your understanding";
  result.append(quizHeading);

  session.questions.forEach((question, index) => {
    const card = document.createElement("section");
    card.className = "study-question";

    const questionTitle = document.createElement("h4");
    questionTitle.textContent =
      (index + 1) + ". " + question.question;
    card.append(questionTitle);

    question.options.forEach(option => {
      const label = document.createElement("label");
      label.className = "study-option";

      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "study-question-" + session.id + "-" + index;
      radio.value = option.id;
      radio.checked = session.answers[index] === option.id;
      radio.disabled = session.submitted;

      radio.addEventListener("change", () => {
        session.answers[index] = option.id;
        saveStudySession(session);
      });

      const optionText = document.createElement("span");
      optionText.textContent = option.id + ". " + option.text;

      label.append(radio, optionText);
      card.append(label);
    });

    if (session.submitted) {
      const correct = session.answers[index] === question.correctAnswer;
      const feedback = document.createElement("p");

      feedback.textContent =
        (correct ? "Correct. " : "Not quite. Correct answer: " +
          question.correctAnswer + ". ") +
        question.explanation;

      feedback.className = correct
        ? "study-correct"
        : "study-incorrect";

      card.append(feedback);
    }

    result.append(card);
  });

  if (session.submitted) {
    const score = document.createElement("h3");
    score.textContent =
      "Your score: " + session.score + " / " + session.questions.length;
    result.append(score);
    return;
  }

  const submit = document.createElement("button");
  submit.className = "primary-button";
  submit.textContent = "Submit quiz";

  submit.addEventListener("click", () => {
    const answered = session.answers.filter(Boolean).length;

    if (answered !== session.questions.length) {
      alert("Please answer all five questions before submitting.");
      return;
    }

    session.score = session.questions.reduce(
      (total, question, index) =>
        total + (session.answers[index] === question.correctAnswer ? 1 : 0),
      0
    );

    session.submitted = true;
    session.completedAt = new Date().toISOString();

    data.studyHistory = data.studyHistory.filter(
      item => item.id !== session.id
    );

    data.studyHistory.unshift({
      id: session.id,
      topic: session.topic,
      score: session.score,
      total: session.questions.length,
      completedAt: session.completedAt
    });

    saveStudySession(session);
    renderStudySession(session);
  });

  result.append(submit);
}

function renderSavedStudySessions() {
  const container = getElement("studySavedSessions");
  if (!container) return;

  container.replaceChildren();

  if (data.studySessions.length === 0) {
    const empty = document.createElement("p");
    empty.textContent = "Your saved study sessions will appear here.";
    container.append(empty);
    return;
  }

  const heading = document.createElement("h3");
  heading.textContent = "Your study sessions";
  container.append(heading);

  data.studySessions.forEach(session => {
    const item = document.createElement("div");
    item.className = "saved-study-session";

    const title = document.createElement("strong");
    title.textContent = session.topic;
    item.append(title);

    const status = document.createElement("p");
    status.textContent = session.submitted
      ? "Completed Ã¢â‚¬â€ Score: " + session.score + "/5"
      : "In progress Ã¢â‚¬â€ " +
        session.answers.filter(Boolean).length + "/5 answered";
    item.append(status);

    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary-button";
    button.textContent = session.submitted ? "Review lesson" : "Continue";
    button.addEventListener("click", () => {
      openSavedStudySession(session.id);
    });

    item.append(button);
    container.append(item);
  });
}
function openSavedStudySession(sessionId) {
  const session = data.studySessions.find(
    item => item.id === sessionId
  );

  if (!session) {
    alert("That study session could not be found.");
    return;
  }

  const topicInput = getElement("studyTopic");
  if (topicInput) topicInput.value = session.topic;

  renderStudySession(session);
}
// WORKSPACES
// --------------------------------------------

const workspaces = {
  explain: {
    title: "Explain",
    html: `
      <label for="explainInput">What would you like explained?</label>
      <textarea class="field" id="explainInput" rows="5"
        placeholder="Paste a concept, document, code or METAR report..."></textarea>

      <button class="primary-button" id="explainButton">
        Explain this
      </button>

      <div id="explainResult" aria-live="polite"></div>
    `
  },

  study: {
    title: "Study & Quiz",
    html: `
      <label for="studyTopic">What topic do you want to study?</label>
      <input class="field" id="studyTopic"
        placeholder="e.g. Introduction to meteorology">

      <button class="primary-button" id="studyButton">
        Prepare study session
      </button>

      <div id="studyResult" aria-live="polite"></div>
      <div id="studySavedSessions"></div>
    `
  },

  business: {
    title: "Business Help",
    html: `
      <label for="businessIdea">What do you sell or want to start?</label>
      <input class="field" id="businessIdea"
        placeholder="e.g. Snacks and drinks">

      <label for="businessBudget">Your available budget (Ã¢â€šÂ¦)</label>
      <input class="field" id="businessBudget"
        type="number" min="1" placeholder="e.g. 10000">

      <button class="primary-button" id="businessButton">
        Build my plan
      </button>

      <div id="businessResult" aria-live="polite"></div>
    `
  },


  "financial-ai": {
    title: "Financial AI Summary",
    html: `
      <div class="financial-ai">
        <div class="financial-ai-intro">
          <span class="financial-ai-eyebrow">PERSONAL FINANCIAL INTELLIGENCE</span>
          <h2>Understand your money better.</h2>
          <p>Get an AI explanation of your Stellar Testnet assets and recent network activity.</p>
        </div>

        <div class="financial-ai-stats" id="financialAiStats" hidden>
          <div class="financial-ai-stat">
            <span>XLM balance</span>
            <strong id="financialAiAvailable">â€”</strong>
          </div>
          <div class="financial-ai-stat">
            <span>USDC balance</span>
            <strong id="financialAiSavings">â€”</strong>
          </div>
          <div class="financial-ai-stat">
            <span>Other assets</span>
            <strong id="financialAiCredits">â€”</strong>
          </div>
          <div class="financial-ai-stat">
            <span>Recent transactions</span>
            <strong id="financialAiDebits">â€”</strong>
          </div>
        </div>

        <div class="financial-ai-actions">
          <button class="primary-button" id="financialAiRun" type="button">
            Generate my financial summary
          </button>
          <p id="financialAiStatus" aria-live="polite">
            Sign in to analyse your account's financial records.
          </p>
        </div>

        <div class="financial-ai-summary" id="financialAiSummary"></div>

        <p class="financial-ai-note">
          Read-only analysis of public Stellar Testnet data. Testnet assets have no real-world monetary value.
          Wallet ownership is not verified. AI recommendations do not move money or
          authorize transactions.
        </p>
      </div>
    `
  },
  tribunal: {
    title: "Investment Tribunal",
    html: `
      <div class="financial-ai">
        <div class="financial-ai-intro">
          <span class="financial-ai-eyebrow">AFRITECHMIND INVESTMENT INTELLIGENCE</span>
          <h2>Don't invest blindly. Let the Tribunal assess it.</h2>
          <p>Review crypto, stocks, businesses, projects and market opportunities.</p>
        </div>

        <label for="tribunalCategory">Investment category</label>
        <select class="field" id="tribunalCategory">
          <option value="crypto">Cryptocurrency / Tokens</option>
          <option value="stocks">Stocks / Shares</option>
          <option value="business">Business / Startup</option>
          <option value="project">Investment Project</option>
          <option value="market_opportunity">Market Opportunity</option>
          <option value="other">Other Investment</option>
        </select>

        <label for="tribunalInput">Describe the investment or paste its claims</label>
        <textarea class="field" id="tribunalInput" rows="7" maxlength="12000"
          placeholder="Describe the opportunity, promised returns, company, token, contract, risks or claims you want assessed..."></textarea>

        <button class="primary-button" id="tribunalRun" type="button">
          Submit to the Tribunal
        </button>

        <p id="tribunalStatus" aria-live="polite">
          Your submission is analysed by the local AI model.
        </p>

        <div id="tribunalResult" aria-live="polite"></div>

        <p class="financial-ai-note">
          AI-assisted due diligence only. No live market data or independent
          verification is currently performed. This is not financial advice.
          Never share passwords, private keys or recovery phrases.
        </p>
      </div>
    `
  },
  merchant: {
    title: "Merchant Workspace",
    html: '<div id="merchantWorkspaceMount"></div>'
  },

  account: {
    title: "Your AfriTechMind Account",
    html: '<div id="atm-wallet-mount"></div>'
  },

  stellar: {
    title: "Stellar Wallet",
    html: '<div id="atm-stellar-mount"></div>'
  },

  naira: {
    title: "Naira Wallet",
    html: '<div id="atm-naira-mount"></div>'
  }
};


// --------------------------------------------
// MERCHANT WORKSPACE
// --------------------------------------------

const MERCHANT_API_BASE = window.AFRITECHMIND_API_BASE_URL;

function escapeMerchantHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[character]);
}

async function merchantApiRequest(path, options = {}) {
  const token = sessionStorage.getItem("afritechmind_access_token");

  if (!token) {
    throw new Error("Please sign in to your AfriTechMind account first.");
  }

  const headers = {
    "Accept": "application/json",
    "Authorization": "Bearer " + token,
    ...(options.body ? { "Content-Type": "application/json" } : {})
  };

  const response = await fetch(MERCHANT_API_BASE + path, {
    method: options.method || "GET",
    headers,
    body: options.body
  });

  let result = {};
  try {
    result = await response.json();
  } catch {
    result = {};
  }

  if (!response.ok) {
    const detail = result.detail;
    throw new Error(
      typeof detail === "string"
        ? detail
        : "Merchant request failed (" + response.status + ")."
    );
  }

  return result;
}

function merchantApplicationForm() {
  return `
    <section class="merchant-panel">
      <span class="merchant-eyebrow">MERCHANT ONBOARDING</span>
      <h2>Apply for a Merchant Workspace</h2>
      <p>
        Tell us about your business. Your application will be reviewed
        before merchant access is enabled.
      </p>

      <form id="merchantApplicationForm">
        <label for="merchantBusinessName">Business name *</label>
        <input class="field" id="merchantBusinessName"
          name="business_name" minlength="2" maxlength="160"
          placeholder="e.g. Acme Foods" required>

        <label for="merchantLegalName">Registered legal name</label>
        <input class="field" id="merchantLegalName"
          name="legal_name" maxlength="200"
          placeholder="Optional">

        <div class="merchant-form-grid">
          <div>
            <label for="merchantCountry">Country code *</label>
            <input class="field" id="merchantCountry"
              name="country_code" value="NG"
              minlength="2" maxlength="2" required>
          </div>
          <div>
            <label for="merchantType">Business type *</label>
            <input class="field" id="merchantType"
              name="business_type" minlength="2" maxlength="60"
              placeholder="e.g. Retail, Agriculture" required>
          </div>
        </div>

        <label for="merchantRegistration">Registration number</label>
        <input class="field" id="merchantRegistration"
          name="registration_number" maxlength="100"
          placeholder="Optional">

        <label for="merchantWebsite">Business website</label>
        <input class="field" id="merchantWebsite"
          name="website" type="url" maxlength="255"
          placeholder="https://example.com">

        <label for="merchantDescription">Business description</label>
        <textarea class="field" id="merchantDescription"
          name="description" rows="4" maxlength="1000"
          placeholder="Describe your products, services and customers"></textarea>

        <p class="merchant-form-note">
          Only submit accurate information. Do not enter passwords,
          wallet secret keys or recovery phrases.
        </p>

        <div id="merchantApplicationMessage"
          class="merchant-message" aria-live="polite"></div>

        <button class="primary-button" id="merchantSubmitButton"
          type="submit">Submit merchant application</button>
      </form>
    </section>
  `;
}

async function renderMerchantWorkspace() {
  const mount = getElement("merchantWorkspaceMount");
  if (!mount) return;

  const token = sessionStorage.getItem("afritechmind_access_token");

  if (!token) {
    mount.innerHTML = `
      <section class="merchant-panel">
        <h2>Sign in to continue</h2>
        <p>You need an AfriTechMind account to apply for merchant access.</p>
        <button class="primary-button" id="merchantSignInButton">
          Sign in to AfriTechMind
        </button>
      </section>
    `;

    const signInButton = getElement("merchantSignInButton");
    if (signInButton) {
      signInButton.addEventListener("click", () => {
        openWorkspace("account");
        if (window.AfriTechMindWallet) {
          window.AfriTechMindWallet.showAuthentication("login");
        }
      });
    }
    return;
  }

  mount.innerHTML = `
    <section class="merchant-panel">
      <p>Checking your merchant access...</p>
    </section>
  `;

  try {
    const [workspaceData, applicationData] = await Promise.all([
      merchantApiRequest("/api/merchant/workspaces"),
      merchantApiRequest("/api/merchant/applications/me")
    ]);

    const workspaces = Array.isArray(workspaceData.workspaces)
      ? workspaceData.workspaces
      : [];

    const businesses = workspaces.filter(item => item.type === "merchant");
    const applications = Array.isArray(applicationData.applications)
      ? applicationData.applications
      : [];

    const pending = applications.find(item => item.status === "pending");
    const latest = applications[0];

    let businessHtml = "";

    if (businesses.length) {
      businessHtml = `
        <section class="merchant-panel merchant-access-panel">
          <h2>Your merchant businesses</h2>
          ${businesses.map(business => `
            <article class="merchant-business-card">
              <h3>${escapeMerchantHtml(business.name)}</h3>
              <p>Role: ${escapeMerchantHtml(business.role)}</p>
              <p>Workspace status: ${escapeMerchantHtml(business.status)}</p>
              <p>Verification: ${escapeMerchantHtml(
                business.verification_status || "Not applicable"
              )}</p>
            </article>
          `).join("")}
          <p class="merchant-form-note">
            Your merchant access is confirmed. Merchant financial operations
            are not enabled in this frontend yet; secure server-side workspace
            context and permissions must be implemented first.
          </p>
        </section>
      `;
    }

    let applicationHtml = "";

    if (pending) {
      applicationHtml = `
        <section class="merchant-panel">
          <span class="merchant-eyebrow">APPLICATION STATUS</span>
          <h2>Under review</h2>
          <p>
            Your application for
            <strong>${escapeMerchantHtml(pending.business_name)}</strong>
            has been submitted and is awaiting review.
          </p>
          <p class="merchant-status-pending">Pending review</p>
        </section>
      `;
    } else if (latest && latest.status === "rejected") {
      applicationHtml = `
        <section class="merchant-panel">
          <span class="merchant-eyebrow">APPLICATION STATUS</span>
          <h2>Previous application not approved</h2>
          <p>${escapeMerchantHtml(
            latest.review_notes || "No additional review notes were provided."
          )}</p>
          <p>You may submit a new application with updated information.</p>
        </section>
        ${merchantApplicationForm()}
      `;
    } else if (!businesses.length) {
      applicationHtml = merchantApplicationForm();
    }

    mount.innerHTML = `
      <div class="merchant-intro">
        <span class="merchant-eyebrow">AFRITECHMIND BUSINESS</span>
        <h2>One platform. Your business workspace.</h2>
        <p>
          Manage your business identity and access merchant services
          through your existing AfriTechMind account.
        </p>
      </div>
      ${businessHtml}
      ${applicationHtml}
    `;

    const form = getElement("merchantApplicationForm");

    if (form) {
      form.addEventListener("submit", async event => {
        event.preventDefault();

        const button = getElement("merchantSubmitButton");
        const message = getElement("merchantApplicationMessage");
        const formData = new FormData(form);

        const payload = {
          business_name: String(formData.get("business_name") || "").trim(),
          legal_name: String(formData.get("legal_name") || "").trim() || null,
          country_code: String(formData.get("country_code") || "").trim().toUpperCase(),
          business_type: String(formData.get("business_type") || "").trim(),
          registration_number: String(formData.get("registration_number") || "").trim() || null,
          website: String(formData.get("website") || "").trim() || null,
          description: String(formData.get("description") || "").trim() || null
        };

        button.disabled = true;
        button.textContent = "Submitting application...";
        message.textContent = "";

        try {
          await merchantApiRequest("/api/merchant/applications", {
            method: "POST",
            body: JSON.stringify(payload)
          });

          await renderMerchantWorkspace();
        } catch (error) {
          message.textContent = error.message || "Application submission failed.";
          button.disabled = false;
          button.textContent = "Submit merchant application";
        }
      });
    }
  } catch (error) {
    mount.innerHTML = `
      <section class="merchant-panel">
        <h2>Could not load Merchant Workspace</h2>
        <p class="merchant-error">${escapeMerchantHtml(error.message)}</p>
        <button class="primary-button" id="merchantRetryButton">
          Try again
        </button>
      </section>
    `;

    const retryButton = getElement("merchantRetryButton");
    if (retryButton) {
      retryButton.addEventListener("click", renderMerchantWorkspace);
    }
  }
}

// --------------------------------------------
// OPEN A WORKSPACE
// --------------------------------------------

function openWorkspace(tool) {
  const workspace = workspaces[tool];

  if (!workspace) {
    console.error("Unknown workspace:", tool);
    return;
  }

  getElement("workspaceTitle").textContent = workspace.title;
  getElement("workspaceContent").innerHTML = workspace.html;
  getElement("workspace").hidden = false;

  if (tool === "merchant") {
    renderMerchantWorkspace();
  }

  if (tool === "account" && window.AfriTechMindWallet) {
    window.AfriTechMindWallet.mount(getElement("atm-wallet-mount"));
  }

  if (tool === "naira" && window.AfriTechMindWallet) {
    window.AfriTechMindWallet.mountNaira(getElement("atm-naira-mount"));
  }

  if (tool === "stellar" && window.AfriTechMindWallet) {
    window.AfriTechMindWallet.mountStellar(getElement("atm-stellar-mount"));
  }


  if (tool === "financial-ai") {
    const runButton = getElement("financialAiRun");
    const status = getElement("financialAiStatus");
    const summary = getElement("financialAiSummary");
    const stats = getElement("financialAiStats");

    runButton.addEventListener("click", async () => {
      const token = sessionStorage.getItem("afritechmind_access_token");

      if (!token) {
        status.textContent =
          "Please sign in through Your AfriTechMind Account, then reopen Financial AI.";
        return;
      }

      const publicKey = sessionStorage.getItem("afritechmind_stellar_public_key");

      if (!publicKey) {
        status.textContent =
          "Connect your Stellar Testnet wallet first, then generate your summary.";
        return;
      }

      runButton.disabled = true;
      runButton.textContent = "Analysing Stellar account...";
      status.textContent = "Reading public Stellar Testnet balances and recent transactions...";
      summary.replaceChildren();
      stats.hidden = true;

      try {
        const response = await fetch(
          window.AFRITECHMIND_API_BASE_URL + "/api/ai/financial-summary?public_key=" +
            encodeURIComponent(publicKey),
          {
            method: "GET",
            headers: {
              "Authorization": "Bearer " + token,
              "Accept": "application/json"
            }
          }
        );

        const result = await response.json().catch(() => ({}));

        if (!response.ok) {
          if (response.status === 401 || response.status === 403) {
            throw new Error("Your session may have expired. Please sign in again.");
          }
          throw new Error(
            typeof result.detail === "string"
              ? result.detail
              : "The financial summary could not be generated. Check that the backend and AI model are running."
          );
        }

        if (!result.success || !result.summary || !result.financial_data) {
          throw new Error("The backend returned an incomplete financial summary.");
        }

        const financial = result.financial_data;
        const balances = Array.isArray(financial.balances) ? financial.balances : [];

        const xlm = balances.find(item => item.asset_type === "native");
        const usdc = balances.find(item => item.asset_code === "USDC");
        const otherAssets = balances.filter(
          item => item.asset_type !== "native" && item.asset_code !== "USDC"
        );

        function formatAssetAmount(item) {
          if (!item) return "0";
          const amount = Number(item.balance);
          return Number.isFinite(amount)
            ? amount.toLocaleString("en-US", { maximumFractionDigits: 7 })
            : "Unavailable";
        }

        getElement("financialAiAvailable").textContent = formatAssetAmount(xlm) + " XLM";
        getElement("financialAiSavings").textContent = formatAssetAmount(usdc) + " USDC";
        getElement("financialAiCredits").textContent = String(otherAssets.length);
        getElement("financialAiDebits").textContent =
          String(financial.activity_records_analysed ?? 0);

        stats.hidden = false;

        if (typeof renderMarkdown === "function") {
          renderMarkdown(summary, result.summary);
        } else {
          summary.textContent = result.summary;
        }

        status.textContent =
          "Stellar Testnet summary generated using " +
          (result.model || "the configured AI model") +
          ". Public account data only; ownership is not verified. Read-only.";

      } catch (error) {
        status.textContent = error.message ||
          "Unable to generate your financial summary. Please try again.";
      } finally {
        runButton.disabled = false;
        runButton.textContent = "Generate my financial summary";
      }
    });
  }
  if (tool === "tribunal") {
    const runButton = getElement("tribunalRun");
    const status = getElement("tribunalStatus");
    const resultBox = getElement("tribunalResult");

    runButton.addEventListener("click", async () => {
      const category = getElement("tribunalCategory").value;
      const text = getElement("tribunalInput").value.trim();

      if (text.length < 10) {
        status.textContent = "Please provide at least 10 characters describing the investment.";
        return;
      }

      runButton.disabled = true;
      runButton.textContent = "Tribunal is assessing...";
      status.textContent = "Sending your case to the local AI model...";
      resultBox.replaceChildren();

      try {
        const response = await fetch(window.AFRITECHMIND_API_BASE_URL + "/api/tribunal/analyse", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ category, text })
        });

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
          throw new Error(data.detail || "The Tribunal could not assess this submission.");
        }

        if (!data.success || !data.assessment) {
          throw new Error("The backend returned an incomplete assessment.");
        }

        const assessment = data.assessment;

        function addText(tag, value, parent) {
          const element = document.createElement(tag);
          element.textContent = String(value ?? "");
          parent.appendChild(element);
          return element;
        }

        function addList(title, items) {
          if (!Array.isArray(items) || items.length === 0) return;

          addText("h3", title, resultBox);
          const list = document.createElement("ul");

          items.forEach(item => {
            const detail = typeof item === "string"
              ? item
              : (item.detail || JSON.stringify(item));

            const li = document.createElement("li");
            li.textContent = detail;
            list.appendChild(li);
          });

          resultBox.appendChild(list);
        }

        addText(
          "h2",
          "VERDICT: " + String(assessment.verdict || "INSUFFICIENT_EVIDENCE").replace(/_/g, " "),
          resultBox
        );

        addText("p", "Confidence: " + String(assessment.confidence || "LOW"), resultBox);
        addText("p", assessment.summary || "No summary was provided.", resultBox);

        addList("Evidence", assessment.evidence);
        addList("Identified risks", assessment.risks);
        addList("Missing information", assessment.missing_information);
        addList("Recommended verification steps", assessment.next_steps);

        if (Array.isArray(assessment.opinions) && assessment.opinions.length) {
          addText("h3", "The three judges", resultBox);

          assessment.opinions.forEach(opinion => {
            addText("h4", opinion.judge || "Judge", resultBox);
            addText("p", opinion.opinion || "", resultBox);
          });
        }



        status.textContent =
          "Assessment completed using " + (data.model || "the local AI model") +
          ". Live market data: unavailable. Independent verification: not performed.";
      } catch (error) {
        status.textContent = error.message ||
          "Unable to complete the assessment. Check the backend and local AI model.";
      } finally {
        runButton.disabled = false;
        runButton.textContent = "Submit to the Tribunal";
      }
    });
  }
  if (tool === "explain") {
    getElement("explainButton").addEventListener("click", () => {
      const value = getElement("explainInput").value.trim();

      if (!value) {
        getElement("explainResult").textContent =
          "Please enter something to explain.";
        return;
      }

      const prompt = `
You are AfriTechMind, a helpful educational assistant.

Explain the following in simple, clear language suitable for a beginner.
Use headings and practical examples where useful.

If the content contains code, explain what it does.
If it contains a METAR report, explain its groups, abbreviations and units.
Do not invent information that is not present.

USER CONTENT:
${value}
`;

      requestLocalAI(
        prompt,
        getElement("explainButton"),
        getElement("explainResult")
      );
    });
  }

  if (tool === "study") {
    renderSavedStudySessions();

    getElement("studyButton").addEventListener("click", async () => {
      const topic = getElement("studyTopic").value.trim();
      const button = getElement("studyButton");
      const result = getElement("studyResult");
      const originalText = button.textContent;

      if (!topic) {
        result.textContent = "Please enter a study topic.";
        return;
      }

      const prompt = `
You are AfriTechMind, a careful university-level study assistant.

Create a beginner-friendly university study session about:
${topic}

Return ONLY valid JSON. Do not use Markdown code fences or text outside the JSON.

Use this exact structure:
{
  "lesson": "A complete Markdown lesson with introduction, important concepts, explanations, practical examples and revision notes.",
  "questions": [
    {
      "question": "Question text",
      "options": [
        {"id": "A", "text": "First option"},
        {"id": "B", "text": "Second option"},
        {"id": "C", "text": "Third option"},
        {"id": "D", "text": "Fourth option"}
      ],
      "correctAnswer": "A",
      "explanation": "Explain why the correct answer is correct."
    }
  ]
}

Requirements:
- Provide exactly five multiple-choice questions.
- Each question must have exactly four options labelled A, B, C and D.
- Each correctAnswer must be one of those four labels.
- Include accurate explanations.
- Keep the lesson clear, educational and factually careful.
- Put all lesson content inside the lesson string.
`;

      button.disabled = true;
      button.textContent = "Preparing your lesson...";
      result.textContent = "Your local AI is preparing the lesson and quiz...";

      try {
        const response = await fetch(window.AFRITECHMIND_API_BASE_URL + "/api/ai/chat", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({prompt})
        });

        const responseData = await response.json();

        if (!response.ok) {
          throw new Error(responseData.detail || "The AI request failed.");
        }

        if (!responseData.success || !responseData.answer) {
          throw new Error("The AI returned an empty response.");
        }

        const study = parseStudyResponse(responseData.answer);

        const session = {
          id: createStudyId(),
          topic,
          lesson: study.lesson,
          questions: study.questions,
          answers: [null, null, null, null, null],
          submitted: false,
          score: null,
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
          completedAt: null
        };

        if (!saveStudySession(session)) {
          throw new Error("The lesson could not be saved to browser storage.");
        }

        renderStudySession(session);
        renderSavedStudySessions();

      } catch (error) {
        console.error("Study session error:", error);
        result.textContent =
          "Could not prepare your study session.\n\n" + error.message;

      } finally {
        button.disabled = false;
        button.textContent = originalText;
      }
    });
  }
  if (tool === "business") {
    getElement("businessButton").addEventListener("click", () => {
      const idea = getElement("businessIdea").value.trim();
      const budget = Number(getElement("businessBudget").value);

      if (!idea || !Number.isSafeInteger(budget) || budget <= 0) {
        getElement("businessResult").textContent =
          "Enter your business idea and a valid whole-number budget.";
        return;
      }

      const prompt = `
You are AfriTechMind, a practical small-business adviser.

Help a Nigerian beginner plan this business:

Business idea: ${idea}
Available starting budget: Ã¢â€šÂ¦${budget.toLocaleString("en-NG")}

Prepare:
1. Business overview
2. Target customers
3. Suggested budget breakdown in Nigerian Naira
4. Equipment and supplies needed
5. Suggested pricing and revenue considerations
6. Marketing strategy
7. Possible risks and how to reduce them
8. A practical 30-day starting plan

Keep the advice realistic for the stated budget.
Do not guarantee profits. Clearly identify estimates and assumptions.
`;

      requestLocalAI(
        prompt,
        getElement("businessButton"),
        getElement("businessResult")
      );
    });
  }

  getElement("workspace").scrollIntoView({
    behavior: "smooth",
    block: "start"
  });
}
// WORKSPACE NAVIGATION
// --------------------------------------------

const workspaceSwitcher = getElement("workspaceSwitcher");

if (workspaceSwitcher) {
  workspaceSwitcher.addEventListener("change", () => {
    if (workspaceSwitcher.value === "merchant") {
      openWorkspace("merchant");
    } else {
      getElement("workspace").hidden = true;
    }
  });
}

// BUTTON EVENTS
// --------------------------------------------

document.querySelectorAll("[data-tool]").forEach(button => {
  button.addEventListener("click", () => {
    openWorkspace(button.dataset.tool);
  });
});

const closeButton = getElement("closeWorkspace");

if (closeButton) {
  closeButton.addEventListener("click", () => {
    getElement("workspace").hidden = true;
  });
}

// --------------------------------------------
// GLOBAL ENTRY SCREEN
// --------------------------------------------

const entryScreen = getElement("entryScreen");
const appShell = getElement("appShell");

function leaveEntryScreen() {
  if (entryScreen) entryScreen.hidden = true;
  if (appShell) appShell.hidden = false;
}

const exploreEntryButton = getElement("entryExplore");
if (exploreEntryButton) {
  exploreEntryButton.addEventListener("click", () => {
    leaveEntryScreen();
  });
}

const createEntryButton = getElement("entryCreate");
if (createEntryButton) {
  createEntryButton.addEventListener("click", () => {
    leaveEntryScreen();
    openWorkspace("account");
    if (window.AfriTechMindWallet) {
      window.AfriTechMindWallet.showAuthentication("register");
    }
  });
}

const signInEntryButton = getElement("entrySignIn");
if (signInEntryButton) {
  signInEntryButton.addEventListener("click", () => {
    leaveEntryScreen();
    openWorkspace("account");
    if (window.AfriTechMindWallet) {
      window.AfriTechMindWallet.showAuthentication("login");
    }
  });
}

// --------------------------------------------
// ONLINE / OFFLINE EVENTS
// --------------------------------------------

window.addEventListener("online", updateConnection);
window.addEventListener("offline", updateConnection);

// --------------------------------------------
// SERVICE WORKER
// --------------------------------------------

if ("serviceWorker" in navigator) {
  window.addEventListener("load", async () => {
    try {
      await navigator.serviceWorker.register("./sw.js");

      const status = getElement("offlineStatus");
      if (status) status.textContent = "Enabled";
    } catch (error) {
      console.error("Service worker registration failed:", error);

      const status = getElement("offlineStatus");
      if (status) status.textContent = "Unavailable";
    }
  });
}

// --------------------------------------------
// INITIALIZE APPLICATION
// --------------------------------------------

updateDashboard();
updateConnection();

console.log("AfriTechMind initialized successfully.");
