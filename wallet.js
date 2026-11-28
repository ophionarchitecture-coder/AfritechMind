"use strict";

/* AFRITECHMIND ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â ACCOUNT & WALLET EXPERIENCE */

(() => {
  const API = window.AFRITECHMIND_API_BASE_URL;
  const TOKEN_KEY = "afritechmind_access_token";

  let token = sessionStorage.getItem(TOKEN_KEY);
  let authMode = "welcome";

  const styles = `
    #atm-wallet {
      --atm-bg: #0b1420;
      --atm-panel: #111e2c;
      --atm-panel-2: #162536;
      --atm-border: #26394b;
      --atm-text: #edf4f8;
      --atm-muted: #91a5b8;
      --atm-green: #35d69a;
      --atm-red: #ff747d;
      max-width: 1120px;
      margin: 28px auto;
      padding: 26px;
      color: var(--atm-text);
      background: var(--atm-bg);
      border: 1px solid var(--atm-border);
      border-radius: 22px;
      box-shadow: 0 18px 55px rgba(0,0,0,.22);
      font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    #atm-wallet * { box-sizing: border-box; }

    #atm-wallet h2,
    #atm-wallet h3,
    #atm-wallet p { margin-top: 0; }

    #atm-wallet h2 {
      font-size: 25px;
      letter-spacing: -.6px;
      margin-bottom: 8px;
    }

    #atm-wallet h3 {
      font-size: 17px;
      margin-bottom: 16px;
    }

    #atm-wallet .atm-brand {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 25px;
    }

    #atm-wallet .atm-brand-mark {
      width: 43px;
      height: 43px;
      display: grid;
      place-items: center;
      border-radius: 13px;
      background: linear-gradient(145deg,#35d69a,#159b70);
      color: #061a13;
      font-size: 20px;
      font-weight: 900;
      box-shadow: 0 7px 22px rgba(53,214,154,.17);
    }

    #atm-wallet .atm-brand-name {
      font-weight: 800;
      font-size: 16px;
      letter-spacing: -.3px;
    }

    #atm-wallet .atm-brand-subtitle {
      color: var(--atm-muted);
      font-size: 11px;
      margin-top: 3px;
      letter-spacing: 1.2px;
      text-transform: uppercase;
    }

    #atm-wallet .atm-auth-layout {
      display: grid;
      grid-template-columns: minmax(0,1.05fr) minmax(280px,.95fr);
      gap: 28px;
      align-items: stretch;
    }

    #atm-wallet .atm-auth-main {
      padding: 12px 4px;
      max-width: 530px;
      width: 100%;
      margin: auto;
    }

    #atm-wallet .atm-eyebrow {
      color: var(--atm-green);
      text-transform: uppercase;
      font-size: 11px;
      letter-spacing: 1.7px;
      font-weight: 800;
      margin-bottom: 13px;
    }

    #atm-wallet .atm-auth-title {
      font-size: clamp(27px,4vw,36px);
      line-height: 1.15;
      letter-spacing: -1.1px;
      margin-bottom: 11px;
    }

    #atm-wallet .atm-auth-description {
      color: var(--atm-muted);
      line-height: 1.65;
      font-size: 14px;
      margin-bottom: 25px;
    }

    #atm-wallet .atm-auth-side {
      min-height: 430px;
      border: 1px solid var(--atm-border);
      border-radius: 19px;
      padding: 28px;
      background:
        radial-gradient(ellipse at 80% 10%,rgba(53,214,154,.13),transparent 48%),
        linear-gradient(145deg,#142638,#0e1926);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }

    #atm-wallet .atm-side-symbol {
      width: 72px;
      height: 72px;
      display: grid;
      place-items: center;
      border: 1px solid rgba(53,214,154,.3);
      border-radius: 22px;
      color: var(--atm-green);
      font-size: 34px;
      background: rgba(53,214,154,.07);
    }

    #atm-wallet .atm-auth-side h3 {
      font-size: 25px;
      line-height: 1.3;
      max-width: 320px;
      margin-bottom: 12px;
    }

    #atm-wallet .atm-auth-side p {
      color: var(--atm-muted);
      font-size: 13px;
      line-height: 1.7;
    }

    #atm-wallet .atm-feature {
      display: flex;
      gap: 10px;
      align-items: center;
      padding: 12px 0;
      border-top: 1px solid rgba(255,255,255,.07);
      color: #c5d4df;
      font-size: 12px;
    }

    #atm-wallet .atm-feature-mark {
      color: var(--atm-green);
      font-weight: 900;
    }

    #atm-wallet .atm-field {
      margin: 15px 0;
    }

    #atm-wallet .atm-field label {
      display: block;
      font-size: 12px;
      color: #c4d2dd;
      font-weight: 650;
      margin-bottom: 8px;
    }

    #atm-wallet input {
      display: block;
      width: 100%;
      min-height: 47px;
      padding: 12px 14px;
      margin: 0;
      border: 1px solid var(--atm-border);
      border-radius: 10px;
      color: var(--atm-text);
      background: #0b1724;
      font: inherit;
      font-size: 14px;
      outline: none;
      transition: border-color .2s, box-shadow .2s;
    }

    #atm-wallet input:focus {
      border-color: var(--atm-green);
      box-shadow: 0 0 0 3px rgba(53,214,154,.1);
    }

    #atm-wallet input::placeholder {
      color: #64798b;
    }

    #atm-wallet .atm-password-wrap {
      position: relative;
    }

    #atm-wallet .atm-password-wrap input {
      padding-right: 75px;
    }

    #atm-wallet .atm-show-password {
      position: absolute;
      right: 9px;
      top: 7px;
      width: auto;
      min-height: 32px;
      padding: 5px 8px;
      margin: 0;
      background: transparent;
      color: var(--atm-green);
      font-size: 11px;
      border: 0;
    }

    #atm-wallet button {
      width: 100%;
      min-height: 46px;
      padding: 12px 16px;
      margin: 8px 0;
      border: 0;
      border-radius: 10px;
      background: var(--atm-green);
      color: #062017;
      font: inherit;
      font-weight: 800;
      font-size: 13px;
      cursor: pointer;
      transition: transform .15s, opacity .15s, background .15s;
    }

    #atm-wallet button:hover:not(:disabled) {
      transform: translateY(-1px);
      background: #52e5ad;
    }

    #atm-wallet button:disabled {
      opacity: .45;
      cursor: not-allowed;
      transform: none;
    }

    #atm-wallet button.secondary {
      background: var(--atm-panel-2);
      border: 1px solid var(--atm-border);
      color: var(--atm-text);
    }

    #atm-wallet .atm-auth-switch {
      text-align: center;
      margin: 19px 0 0;
      color: var(--atm-muted);
      font-size: 13px;
    }

    #atm-wallet .atm-link {
      display: inline;
      width: auto;
      min-height: 0;
      padding: 0;
      margin: 0;
      background: transparent;
      color: var(--atm-green);
      font-weight: 800;
      border: 0;
      font-size: inherit;
      cursor: pointer;
    }

    #atm-wallet .atm-link:hover {
      background: transparent;
      text-decoration: underline;
      transform: none;
    }

    #atm-wallet .atm-muted {
      color: var(--atm-muted);
      font-size: 12px;
      line-height: 1.6;
    }

    #atm-wallet .atm-message {
      padding: 12px 14px;
      border-radius: 10px;
      margin: 12px 0;
      font-size: 13px;
      line-height: 1.5;
      overflow-wrap: anywhere;
    }

    #atm-wallet .atm-error {
      background: rgba(255,116,125,.12);
      border: 1px solid rgba(255,116,125,.25);
      color: #ffb8bd;
    }

    #atm-wallet .atm-success {
      background: rgba(53,214,154,.1);
      border: 1px solid rgba(53,214,154,.22);
      color: #9cf0cc;
    }

    #atm-wallet .atm-password-meter {
      height: 5px;
      border-radius: 20px;
      background: #26394b;
      overflow: hidden;
      margin: 11px 0 9px;
    }

    #atm-wallet .atm-password-meter-fill {
      height: 100%;
      width: 0;
      border-radius: inherit;
      background: var(--atm-red);
      transition: width .2s, background .2s;
    }

    #atm-wallet .atm-password-status {
      font-size: 11px;
      color: var(--atm-muted);
      margin-bottom: 9px;
    }

    #atm-wallet .atm-requirements {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px 12px;
      margin: 12px 0;
    }

    #atm-wallet .atm-requirement {
      color: #8296a8;
      font-size: 11px;
      display: flex;
      gap: 7px;
      align-items: center;
    }

    #atm-wallet .atm-requirement.pass {
      color: var(--atm-green);
    }

    #atm-wallet .atm-requirement-mark {
      font-weight: 900;
    }

    #atm-wallet .atm-match {
      font-size: 11px;
      margin-top: 7px;
      min-height: 15px;
      color: var(--atm-muted);
    }

    #atm-wallet .atm-match.pass { color: var(--atm-green); }
    #atm-wallet .atm-match.fail { color: var(--atm-red); }

    #atm-wallet .atm-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit,minmax(220px,1fr));
      gap: 15px;
      margin: 17px 0;
    }

    #atm-wallet .atm-card {
      padding: 19px;
      border: 1px solid var(--atm-border);
      border-radius: 15px;
      background: var(--atm-panel);
      min-width: 0;
    }

    #atm-wallet .atm-card h2 {
      overflow-wrap: anywhere;
    }

    #atm-wallet .atm-balance {
      font-size: 31px;
      font-weight: 850;
      letter-spacing: -1px;
      margin: 13px 0;
    }

    #atm-wallet .atm-transaction {
      padding: 14px 0;
      border-bottom: 1px solid var(--atm-border);
      overflow-wrap: anywhere;
      font-size: 13px;
    }

    #atm-wallet .atm-transaction:last-child {
      border-bottom: 0;
    }

    #atm-wallet .atm-dashboard-header {
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: center;
      flex-wrap: wrap;
    }

    #atm-wallet .atm-status {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      color: var(--atm-green);
      font-size: 11px;
      font-weight: 750;
      text-transform: uppercase;
      letter-spacing: 1px;
    }

    #atm-wallet .atm-status-dot {
      width: 7px;
      height: 7px;
      background: var(--atm-green);
      border-radius: 50%;
    }

    #atm-wallet .atm-account-actions {
      display: flex;
      gap: 9px;
      align-items: center;
    }

    #atm-wallet .atm-account-actions button {
      width: auto;
      min-width: 95px;
    }

    @media(max-width:760px) {
      #atm-wallet {
        margin: 15px 8px;
        padding: 17px;
        border-radius: 16px;
      }

      #atm-wallet .atm-auth-layout {
        grid-template-columns: 1fr;
      }

      #atm-wallet .atm-auth-side {
        min-height: 280px;
        padding: 21px;
      }

      #atm-wallet .atm-requirements {
        grid-template-columns: 1fr 1fr;
      }
    }

    @media(max-width:420px) {
      #atm-wallet .atm-requirements {
        grid-template-columns: 1fr;
      }
    }
  `;

  function element(id) {
    return document.getElementById(id);
  }

  function money(value, currency = "NGN") {
    const amount = Number(value || 0);
    return new Intl.NumberFormat("en-NG", {
      style: "currency",
      currency
    }).format(amount);
  }

  function showMessage(message, type = "success") {
    const target = element("atm-message");
    if (!target) return;

    target.className = "atm-message atm-" + type;
    target.textContent = message;
    target.hidden = false;
  }

  async function request(path, options = {}) {
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {})
    };

    if (token) {
      headers.Authorization = "Bearer " + token;
    }

    const response = await fetch(API + path, {
      ...options,
      headers
    });

    let data;
    try {
      data = await response.json();
    } catch {
      data = {};
    }

    if (!response.ok) {
      if (response.status === 401 && token) {
        token = null;
        sessionStorage.removeItem(TOKEN_KEY);
            render();
      }

      const detail = data.detail;
      let message = "Request failed (" + response.status + ")";

      if (typeof detail === "string") {
        message = detail;
      } else if (Array.isArray(detail)) {
        message = detail.map(item => item.msg || "Invalid input").join(" ");
      } else if (detail?.message) {
        message = detail.message;
      }

      throw new Error(message);
    }

    return data;
  }

  function passwordRules(password) {
    return {
      length: password.length >= 12 && password.length <= 128,
      upper: /[A-Z]/.test(password),
      lower: /[a-z]/.test(password),
      number: /[0-9]/.test(password),
      symbol: /[^A-Za-z0-9]/.test(password)
    };
  }

  function passwordIsStrong(password) {
    const rules = passwordRules(password);
    return Object.values(rules).every(Boolean);
  }

  function render() {
    const root = element("atm-wallet-root");
    if (!root) return;


    if (!token) {
      renderAuthentication(root);
      return;
    }

    renderDashboard(root);
  }

  function renderWelcome(root) {
    root.innerHTML = `
      <div class="atm-auth-layout">
        <div class="atm-auth-main">
          <div class="atm-eyebrow">WELCOME TO AFRITECHMIND</div>
          <h2 class="atm-auth-title">Your digital workspace starts here.</h2>
          <p class="atm-auth-description">
            Create an account or sign in to access your personal tools,
            Money Manager and connected services.
          </p>
          <div class="atm-grid">
            <div>
              <button type="button" id="atm-create-account">
                Create an account
              </button>
            </div>
            <div>
              <button type="button" class="secondary" id="atm-sign-in">
                Sign in
              </button>
            </div>
          </div>
        </div>
        <aside class="atm-auth-side">
          <div class="atm-side-symbol">A</div>
          <div>
            <div class="atm-eyebrow">ONE DIGITAL WORKSPACE</div>
            <h3>Build, learn and manage with clarity.</h3>
            <p>
              Access productivity tools, local budgeting and
              non-custodial Stellar wallet connectivity.
            </p>
          </div>
          <div>
            <div class="atm-feature">
              <span class="atm-feature-mark">ÃƒÂ¢Ã…â€œÃ¢â‚¬Å“</span>
              Secure account authentication
            </div>
            <div class="atm-feature">
              <span class="atm-feature-mark">ÃƒÂ¢Ã…â€œÃ¢â‚¬Å“</span>
              Personal Money Manager
            </div>
            <div class="atm-feature">
              <span class="atm-feature-mark">ÃƒÂ¢Ã…â€œÃ¢â‚¬Å“</span>
              Stellar Testnet wallet integration
            </div>
          </div>
        </aside>
      </div>
    `;

    element("atm-create-account").addEventListener("click", () => {
      authMode = "register";
      render();
    });

    element("atm-sign-in").addEventListener("click", () => {
      authMode = "login";
      render();
    });
  }

  function renderAuthentication(root) {
    if (authMode === "welcome") {
      renderWelcome(root);
      return;
    }

    const isRegister = authMode === "register";

    root.innerHTML = `
      <div class="atm-auth-layout">
        <div class="atm-auth-main">
          <div class="atm-eyebrow">
            ${isRegister ? "Get started" : "Welcome back"}
          </div>

          <h2 class="atm-auth-title">
            ${isRegister
              ? "Create your AfriTechMind account."
              : "Welcome back to AfriTechMind."}
          </h2>

          <p class="atm-auth-description">
            ${isRegister
              ? "Set up your account to access your personal tools, Money Manager and connected services."
              : "Sign in securely to continue to your AfriTechMind workspace."}
          </p>

          <form id="atm-auth-form" novalidate>
            ${isRegister ? `
              <div class="atm-field">
                <label for="atm-name">Full name</label>
                <input id="atm-name" name="display_name"
                  type="text" autocomplete="name"
                  minlength="2" maxlength="120"
                  placeholder="Enter your full name" required>
              </div>
            ` : ""}

            <div class="atm-field">
              <label for="atm-email">Email address</label>
              <input id="atm-email" name="email"
                type="email" autocomplete="email"
                maxlength="255"
                placeholder="you@example.com" required>
            </div>

            <div class="atm-field">
              <label for="atm-password">Password</label>
              <div class="atm-password-wrap">
                <input id="atm-password" name="password"
                  type="password"
                  autocomplete="${isRegister ? "new-password" : "current-password"}"
                  maxlength="128"
                  placeholder="${isRegister ? "Create a strong password" : "Enter your password"}"
                  required>
                <button type="button" class="atm-show-password"
                  data-target="atm-password">Show</button>
              </div>
            </div>

            ${isRegister ? `
              <div id="atm-password-feedback">
                <div class="atm-password-meter">
                  <div id="atm-password-meter-fill"
                    class="atm-password-meter-fill"></div>
                </div>

                <div id="atm-password-status"
                  class="atm-password-status">
                  Password strength: not evaluated
                </div>

                <div class="atm-requirements">
                  <div class="atm-requirement" data-rule="length">
                    <span class="atm-requirement-mark">ÃƒÂ¢Ã¢â‚¬â€Ã¢â‚¬Â¹</span>
                    12ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“128 characters
                  </div>
                  <div class="atm-requirement" data-rule="upper">
                    <span class="atm-requirement-mark">ÃƒÂ¢Ã¢â‚¬â€Ã¢â‚¬Â¹</span>
                    Uppercase letter
                  </div>
                  <div class="atm-requirement" data-rule="lower">
                    <span class="atm-requirement-mark">ÃƒÂ¢Ã¢â‚¬â€Ã¢â‚¬Â¹</span>
                    Lowercase letter
                  </div>
                  <div class="atm-requirement" data-rule="number">
                    <span class="atm-requirement-mark">ÃƒÂ¢Ã¢â‚¬â€Ã¢â‚¬Â¹</span>
                    Number
                  </div>
                  <div class="atm-requirement" data-rule="symbol">
                    <span class="atm-requirement-mark">ÃƒÂ¢Ã¢â‚¬â€Ã¢â‚¬Â¹</span>
                    Special symbol
                  </div>
                </div>
              </div>

              <div class="atm-field">
                <label for="atm-confirm-password">Confirm password</label>
                <div class="atm-password-wrap">
                  <input id="atm-confirm-password"
                    name="confirm_password"
                    type="password"
                    autocomplete="new-password"
                    maxlength="128"
                    placeholder="Enter your password again" required>
                  <button type="button" class="atm-show-password"
                    data-target="atm-confirm-password">Show</button>
                </div>
                <div id="atm-password-match" class="atm-match">
                  Re-enter your password to confirm it.
                </div>
              </div>
            ` : ""}

            <button id="atm-auth-submit" type="submit"
              ${isRegister ? "disabled" : ""}>
              ${isRegister ? "Create secure account" : "Log in securely"}
            </button>
          </form>

          <p class="atm-auth-switch">
            ${isRegister
              ? `Already have an account?
                 <button type="button" id="atm-switch-login"
                   class="atm-link">Log in</button>`
              : `New to AfriTechMind?
                 <button type="button" id="atm-switch-register"
                   class="atm-link">Create new account</button>`}
          </p>
        </div>

        <aside class="atm-auth-side">
          <div class="atm-side-symbol">A</div>

          <div>
            <div class="atm-eyebrow">Your digital workspace</div>
            <h3>One place for your financial and personal growth.</h3>
            <p>
              Access your productivity tools, manage your budget,
              and connect supported services through one account.
            </p>
          </div>

          <div>
            <div class="atm-feature">
              <span class="atm-feature-mark">ÃƒÂ¢Ã…â€œÃ¢â‚¬Å“</span>
              Secure account authentication
            </div>
            <div class="atm-feature">
              <span class="atm-feature-mark">ÃƒÂ¢Ã…â€œÃ¢â‚¬Å“</span>
              Non-custodial Stellar wallet connectivity
            </div>
            <div class="atm-feature">
              <span class="atm-feature-mark">ÃƒÂ¢Ã…â€œÃ¢â‚¬Å“</span>
              Connected digital tools
            </div>
          </div>
        </aside>
      </div>
    `;

    const form = element("atm-auth-form");
    form.addEventListener("submit", isRegister ? register : login);

    if (isRegister) {
      const password = element("atm-password");
      const confirm = element("atm-confirm-password");

      password.addEventListener("input", updatePasswordFeedback);
      confirm.addEventListener("input", updatePasswordFeedback);

      updatePasswordFeedback();
    }

    const loginSwitch = element("atm-switch-login");
    const registerSwitch = element("atm-switch-register");

    if (loginSwitch) {
      loginSwitch.addEventListener("click", () => {
        authMode = "login";
        render();
      });
    }

    if (registerSwitch) {
      registerSwitch.addEventListener("click", () => {
        authMode = "register";
        render();
      });
    }

    root.querySelectorAll(".atm-show-password").forEach(button => {
      button.addEventListener("click", () => {
        const input = element(button.dataset.target);
        if (!input) return;

        const showing = input.type === "text";
        input.type = showing ? "password" : "text";
        button.textContent = showing ? "Show" : "Hide";
      });
    });
  }

  function updatePasswordFeedback() {
    const password = element("atm-password");
    const confirm = element("atm-confirm-password");
    const submit = element("atm-auth-submit");

    if (!password || !confirm || !submit) return;

    const value = password.value;
    const rules = passwordRules(value);
    const passed = Object.values(rules).filter(Boolean).length;

    document.querySelectorAll(
      "#atm-wallet .atm-requirement"
    ).forEach(item => {
      const rule = item.dataset.rule;
      const valid = Boolean(rules[rule]);
      item.classList.toggle("pass", valid);

      const mark = item.querySelector(".atm-requirement-mark");
      if (mark) mark.textContent = valid ? "ÃƒÂ¢Ã…â€œÃ¢â‚¬Å“" : "ÃƒÂ¢Ã¢â‚¬â€Ã¢â‚¬Â¹";
    });

    const meter = element("atm-password-meter-fill");
    const status = element("atm-password-status");

    if (meter) {
      meter.style.width = (passed / 5 * 100) + "%";
      meter.style.background =
        passed === 5 ? "#35d69a" :
        passed >= 3 ? "#e9b65a" : "#ff747d";
    }

    if (status) {
      status.textContent =
        passed === 5 ? "Password strength: Strong" :
        passed >= 3 ? "Password strength: Getting stronger" :
        value.length ? "Password strength: Weak" :
        "Password strength: not evaluated";
    }

    const match = element("atm-password-match");
    const passwordsMatch =
      confirm.value.length > 0 && value === confirm.value;

    if (match) {
      if (!confirm.value) {
        match.textContent = "Re-enter your password to confirm it.";
        match.className = "atm-match";
      } else if (passwordsMatch) {
        match.textContent = "ÃƒÂ¢Ã…â€œÃ¢â‚¬Å“ Passwords match.";
        match.className = "atm-match pass";
      } else {
        match.textContent = "Passwords do not match.";
        match.className = "atm-match fail";
      }
    }

    submit.disabled = !passwordIsStrong(value) || !passwordsMatch;
  }

  function renderDashboard(root) {
    root.innerHTML = `
      <div class="atm-dashboard-header">
        <div>
          <div class="atm-eyebrow">AFRITECHMIND ACCOUNT</div>
          <h2>Your account</h2>
          <div class="atm-status">
            <span class="atm-status-dot"></span>
            Authenticated session
          </div>
        </div>

        <div class="atm-account-actions">
          <button id="atm-logout" class="secondary" type="button">
            Log out
          </button>
        </div>
      </div>

      <div class="atm-card">
        <div class="atm-eyebrow">ACCOUNT PROFILE</div>
        <h3 id="atm-account">Loading your profile...</h3>
        <p class="atm-muted">
          Your AfriTechMind account is active.
        </p>
      </div>

      <div class="atm-card" style="margin-top:18px">
        <div class="atm-eyebrow">NAIRA WALLET Ã‚Â· NGN</div>
        <h3 id="atm-naira-balance">Loading balance...</h3>
        <p id="atm-naira-status" class="atm-muted">Checking your demo wallet...</p>
        <button id="atm-naira-refresh" class="secondary" type="button">
          Refresh balance
        </button>
        <p class="atm-muted">
          Demo wallet only. This is not a bank account or real-money balance.
        </p>
      </div>

      <div class="atm-card" style="margin-top:18px">
        <div class="atm-eyebrow">STELLAR TESTNET</div>
        <h3>Connect your Stellar wallet</h3>
        <p class="atm-muted">
          Connect an existing compatible wallet to access your public
          Stellar account information.
        </p>
        <p class="atm-muted">
          Non-custodial by design: your secret keys stay in your wallet.
          AfriTechMind will not ask you to enter or store your secret key.
        </p>
        <div class="atm-message" role="status">
          No Stellar wallet is connected yet. Wallet connection is being integrated.
        </div>
      </div>
    `;

    element("atm-logout").addEventListener("click", logout);
    element("atm-naira-refresh").addEventListener("click", refreshNairaWallet);
    refreshProfile();
    refreshNairaWallet();
  }

  async function login(event) {
    event.preventDefault();

    const form = new FormData(event.currentTarget);
    const button = element("atm-auth-submit");
    button.disabled = true;
    button.textContent = "Signing in...";

    try {
      const result = await request("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: form.get("email"),
          password: form.get("password")
        })
      });

      token = result.access_token;
      sessionStorage.setItem(TOKEN_KEY, token);

      render();
      showMessage("You are now signed in.");
    } catch (error) {
      showMessage(error.message, "error");
      button.disabled = false;
      button.textContent = "Log in securely";
    }
  }

  async function register(event) {
    event.preventDefault();

    const form = new FormData(event.currentTarget);
    const password = form.get("password");
    const confirmation = form.get("confirm_password");

    if (!passwordIsStrong(password)) {
      showMessage("Please satisfy all password requirements.", "error");
      return;
    }

    if (password !== confirmation) {
      showMessage("Your passwords do not match.", "error");
      return;
    }

    const button = element("atm-auth-submit");
    button.disabled = true;
    button.textContent = "Creating account...";

    try {
      const result = await request("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          display_name: form.get("display_name"),
          email: form.get("email"),
          password
        })
      });

      token = result.access_token;
      sessionStorage.setItem(TOKEN_KEY, token);

      render();
      showMessage("Your AfriTechMind account has been created.");
    } catch (error) {
      showMessage(error.message, "error");
      button.disabled = false;
      button.textContent = "Create secure account";
    }
  }


  async function refreshNairaWallet() {
    const balanceElement = element("atm-naira-balance");
    const statusElement = element("atm-naira-status");
    const refreshButton = element("atm-naira-refresh");

    if (!balanceElement || !statusElement) return;
    if (refreshButton) refreshButton.disabled = true;

    try {
      const result = await request("/api/wallet");
      const wallet = result.wallet || {};

      if (wallet.currency !== "NGN" || wallet.network !== "internal") {
        throw new Error("Expected simulated Naira wallet was not returned.");
      }

      const balance = Number(wallet.balance);
      if (!Number.isFinite(balance)) throw new Error("Invalid wallet balance.");

      balanceElement.textContent = new Intl.NumberFormat("en-NG", {
        style: "currency",
        currency: "NGN",
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
      }).format(balance);

      statusElement.textContent = "Simulated internal wallet Ã‚Â· Demo only";
    } catch (error) {
      balanceElement.textContent = "Unavailable";
      statusElement.textContent = error.message || "Could not load wallet.";
    } finally {
      if (refreshButton) refreshButton.disabled = false;
    }
  }

  async function mountNaira(container) {
    if (!container) return;

    container.innerHTML = `
      <section id="atm-naira-workspace" class="atm-naira">
        <header class="atm-naira-heading">
          <div>
            <div class="atm-naira-kicker">AFRITECHMIND FINANCIAL</div>
            <h2>Naira Wallet</h2>
            <p>Manage your NGN wallet and review your activity.</p>
          </div>
          <button id="atm-naira-refresh" class="atm-naira-refresh" type="button">
            Refresh
          </button>
        </header>

        <section class="atm-naira-balance">
          <div class="atm-naira-balance-top">
            <span>AVAILABLE BALANCE</span>
            <span class="atm-naira-demo-tag">SIMULATED NGN</span>
          </div>
          <div id="atm-naira-balance" class="atm-naira-amount">Loading...</div>
          <div id="atm-naira-status" class="atm-naira-balance-status">
            Retrieving your authenticated wallet...
          </div>
          <div class="atm-naira-balance-bottom">
            <span>Internal demo ledger</span>
            <span>NGN | Naira</span>
          </div>
        </section>

        <div class="atm-naira-notice">
          <strong>Demo wallet</strong>
          <span>This is an internal simulation, not a bank account. No real money is held or transferred.</span>
        </div>

        <section class="atm-naira-section">
          <div class="atm-naira-section-heading">
            <div>
              <h3>Quick actions</h3>
              <p>Financial services workspace</p>
            </div>
          </div>

          <div class="atm-naira-actions">
            <button id="atm-naira-add-money" class="atm-naira-action" type="button">
              <span class="atm-naira-action-icon">+</span>
              <strong>Add money</strong>
              <small>Simulated funding</small>
            </button>
            <button id="atm-naira-transfer" class="atm-naira-action" type="button">
              <span class="atm-naira-action-icon">↗</span>
              <strong>Transfer</strong>
              <small>Internal demo transfer</small>
            </button>
            <button id="atm-naira-withdraw" class="atm-naira-action" type="button">
              <span class="atm-naira-action-icon">↓</span>
              <strong>Withdraw</strong>
              <small>Simulated payout</small>
            </button>
          </div>
        </section>

        <section class="atm-naira-section">
          <div class="atm-naira-section-heading">
            <div>
              <h3>Pay for services</h3>
              <p>Service integrations are not active yet</p>
            </div>
          </div>

          <div class="atm-naira-services">
            <button class="atm-naira-service" type="button" data-sim-service="airtime">
              <span>Airtime</span>
              <strong>Airtime</strong>
              <small>Simulated purchase</small>
            </button>
            <button class="atm-naira-service" type="button" data-sim-service="data">
              <span>Data</span>
              <strong>Data</strong>
              <small>Simulated purchase</small>
            </button>
            <button class="atm-naira-service" type="button" data-sim-service="electricity">
              <span>Electricity</span>
              <strong>Electricity</strong>
              <small>Simulated payment</small>
            </button>
            <button class="atm-naira-service" type="button" data-sim-service="tv">
              <span>TV</span>
              <strong>TV</strong>
              <small>Simulated subscription</small>
            </button>
            <div class="atm-naira-service">
              <span>â—Ž</span>
              <strong>Savings</strong>
              <small>Coming soon</small>
            </div>
          </div>
        </section>

        <section class="atm-naira-section atm-naira-history">
          <div class="atm-naira-section-heading">
            <div>
              <h3>Recent transactions</h3>
              <p>Your latest recorded ledger activity</p>
            </div>
            <span id="atm-naira-count" class="atm-naira-count">0 records</span>
          </div>
          <div id="atm-naira-activity" class="atm-naira-activity">
            Loading transactions...
          </div>
        </section>

        <section class="atm-naira-stellar">
          <div class="atm-naira-stellar-heading">
            <div>
              <div class="atm-naira-kicker">SEPARATE NETWORK</div>
              <h3>Stellar Testnet connection</h3>
            </div>
            <span class="atm-naira-testnet-tag">TESTNET</span>
          </div>
          <p id="atm-naira-stellar-status">Checking browser session...</p>
          <code id="atm-naira-stellar-address"></code>
          <small>Testnet assets are separate from your NGN wallet. They are not real money and are not automatically converted.</small>
        </section>
      </section>
    `;

    const balanceElement = container.querySelector("#atm-naira-balance");
    const statusElement = container.querySelector("#atm-naira-status");
    const refreshButton = container.querySelector("#atm-naira-refresh");
    const activityElement = container.querySelector("#atm-naira-activity");
    const countElement = container.querySelector("#atm-naira-count");

    const publicKey = sessionStorage.getItem("afritechmind_stellar_public_key");
    const stellarStatus = container.querySelector("#atm-naira-stellar-status");
    const stellarAddress = container.querySelector("#atm-naira-stellar-address");

    if (publicKey) {
      stellarStatus.textContent = "Public address saved in this browser session";
      stellarAddress.textContent = publicKey;
    } else {
      stellarStatus.textContent = "No Stellar public address saved";
      stellarAddress.textContent = "Open Stellar Wallet to connect a Testnet address.";
    }

    const formatNGN = value => new Intl.NumberFormat("en-NG", {
      style: "currency",
      currency: "NGN",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(value);

    function renderActivity(records) {
      activityElement.replaceChildren();

      if (!Array.isArray(records) || records.length === 0) {
        countElement.textContent = "0 records";
        const empty = document.createElement("div");
        empty.className = "atm-naira-empty";
        empty.textContent = "No transactions have been recorded in this wallet yet.";
        activityElement.appendChild(empty);
        return;
      }

      countElement.textContent = `${records.length} recent records`;

      records.forEach(tx => {
        const row = document.createElement("div");
        row.className = "atm-naira-transaction";

        const left = document.createElement("div");
        left.className = "atm-naira-transaction-info";

        const title = document.createElement("strong");
        title.textContent = tx.description || tx.type || "Wallet transaction";

        const metadata = document.createElement("span");
        metadata.textContent = [
          tx.status || "Status unavailable",
          tx.created_at && !Number.isNaN(new Date(tx.created_at).getTime())
            ? new Date(tx.created_at).toLocaleString()
            : "Date unavailable"
        ].join(" | ");

        left.append(title, metadata);

        const right = document.createElement("div");
        right.className = "atm-naira-transaction-value";

        const amount = Number(tx.amount);
        const isCredit = tx.direction === "credit";

        const value = document.createElement("strong");
        value.textContent = Number.isFinite(amount)
          ? `${isCredit ? "+" : "-"}${formatNGN(amount)}`
          : "Amount unavailable";
        value.className = isCredit ? "atm-naira-credit" : "atm-naira-debit";

        const direction = document.createElement("small");
        direction.textContent = isCredit ? "Money in" : "Money out";

        right.append(value, direction);
        row.append(left, right);
        activityElement.appendChild(row);
      });
    }

    async function loadWallet() {
      refreshButton.disabled = true;
      balanceElement.textContent = "Loading...";
      statusElement.textContent = "Retrieving your authenticated wallet...";

      try {
        const result = await request("/api/wallet");
        const wallet = result.wallet || {};

        if (wallet.currency !== "NGN" || wallet.network !== "internal") {
          throw new Error("Expected NGN demo wallet was not returned.");
        }

        const balance = Number(wallet.balance);
        if (!Number.isFinite(balance)) {
          throw new Error("Invalid wallet balance.");
        }

        balanceElement.textContent = formatNGN(balance);
        statusElement.textContent = "Wallet active | Internal demo ledger";
      } catch (error) {
        balanceElement.textContent = "Unavailable";
        statusElement.textContent = error.message || "Could not load wallet.";
      }

      try {
        const history = await request("/api/wallet/transactions?limit=10");
        renderActivity(history.transactions || []);
      } catch (error) {
        activityElement.textContent = "Transaction history unavailable: " + error.message;
        countElement.textContent = "Unavailable";
      } finally {
        refreshButton.disabled = false;
      }
    }

    const addMoneyButton = container.querySelector("#atm-naira-add-money");

    const depositDialog = document.createElement("dialog");
    depositDialog.id = "atm-naira-deposit-dialog";
    depositDialog.style.cssText = `
      width:min(440px,calc(100% - 32px));
      border:1px solid rgba(148,163,184,.25);
      border-radius:18px;
      padding:24px;
      background:#111e2d;
      color:#edf5fa;
      box-shadow:0 24px 80px rgba(0,0,0,.45);
    `;

    depositDialog.innerHTML = `
      <form id="atm-naira-deposit-form">
        <h3 style="margin:0 0 8px">Add money</h3>
        <p style="color:#a8b7c8;font-size:13px;line-height:1.5">
          Simulated funding only. No bank, card or real money will be used.
        </p>

        <label for="atm-deposit-source" style="display:block;margin:18px 0 7px">
          Funding source
        </label>
        <select id="atm-deposit-source" required
          style="width:100%;padding:12px;border-radius:9px">
          <option value="demo_bank">Demo bank transfer</option>
          <option value="demo_card">Demo card</option>
          <option value="demo_cash">Demo cash deposit</option>
        </select>

        <label for="atm-deposit-amount" style="display:block;margin:16px 0 7px">
          Amount (NGN)
        </label>
        <input id="atm-deposit-amount" type="number"
          min="0.01" max="100000" step="0.01"
          placeholder="Enter amount" required
          style="width:100%;box-sizing:border-box;padding:12px;border-radius:9px">

        <p style="font-size:12px;color:#a8b7c8">
          Maximum per simulation: NGN 100,000.00
        </p>

        <div style="display:flex;gap:10px;margin-top:20px">
          <button type="button" id="atm-deposit-cancel"
            style="flex:1;padding:12px;border-radius:9px">
            Cancel
          </button>
          <button type="submit" id="atm-deposit-submit"
            style="flex:1;padding:12px;border-radius:9px">
            Review deposit
          </button>
        </div>
      </form>
    `;

    container.appendChild(depositDialog);

    const depositForm = depositDialog.querySelector("#atm-naira-deposit-form");
    const depositAmount = depositDialog.querySelector("#atm-deposit-amount");
    const depositSource = depositDialog.querySelector("#atm-deposit-source");
    const depositSubmit = depositDialog.querySelector("#atm-deposit-submit");

    addMoneyButton.addEventListener("click", () => {
      depositForm.reset();
      depositDialog.showModal();
      depositAmount.focus();
    });

    depositDialog.querySelector("#atm-deposit-cancel")
      .addEventListener("click", () => depositDialog.close());

    depositForm.addEventListener("submit", async event => {
      event.preventDefault();

      const amountText = depositAmount.value.trim();
      const amount = Number(amountText);
      const source = depositSource.value;

      if (!/^\d+(\.\d{1,2})?$/.test(amountText) ||
          !Number.isFinite(amount) ||
          amount <= 0 ||
          amount > 100000) {
        window.alert("Enter a valid amount from NGN 0.01 to NGN 100,000.00, using up to two decimal places.");
        return;
      }

      const sourceNames = {
        demo_bank: "Demo bank transfer",
        demo_card: "Demo card",
        demo_cash: "Demo cash deposit"
      };

      const confirmed = window.confirm(
        "CONFIRM SIMULATED DEPOSIT\n\n" +
        "Amount: " + formatNGN(amount) + "\n" +
        "Source: " + sourceNames[source] + "\n\n" +
        "This will update your internal demo ledger only. " +
        "No real money will move.\n\n" +
        "Do you want to record this simulation?"
      );

      if (!confirmed) return;

      depositSubmit.disabled = true;
      depositSubmit.textContent = "Recording...";

      try {
        const idempotencyKey = window.crypto?.randomUUID
          ? window.crypto.randomUUID()
          : "deposit-" + Date.now() + "-" + Math.random().toString(16).slice(2);

        const result = await request("/api/wallet/simulate-deposit", {
          method: "POST",
          body: JSON.stringify({
            amount: amountText,
            source,
            idempotency_key: idempotencyKey
          })
        });

        depositDialog.close();
        await loadWallet();

        window.alert(
          "SIMULATED DEPOSIT RECORDED\n\n" +
          "Amount: " + formatNGN(Number(result.amount)) + "\n" +
          "Source: " + sourceNames[source] + "\n" +
          "Reference: " + result.reference + "\n" +
          "New balance: " + formatNGN(Number(result.new_balance)) + "\n\n" +
          "No real funds were moved."
        );
      } catch (error) {
        window.alert("Deposit was not confirmed:\n" + (error.message || "Unknown error"));
      } finally {
        depositSubmit.disabled = false;
        depositSubmit.textContent = "Review deposit";
      }
    });
    // Shared, explicitly confirmed simulated financial actions.
    const actionDialog = document.createElement("dialog");
    actionDialog.id = "atm-naira-action-dialog";
    actionDialog.style.cssText = "width:min(460px,calc(100% - 32px));border:1px solid #334155;border-radius:16px;padding:22px;background:#101827;color:#f8fafc;max-height:85vh;overflow:auto;";
    container.appendChild(actionDialog);

    function openFinancialAction(mode) {
      const serviceNames = {
        airtime: "Airtime",
        data: "Data",
        electricity: "Electricity",
        tv: "TV subscription"
      };

      let title = "";
      let fields = "";

      if (mode === "transfer") {
        title = "Internal demo transfer";
        fields = `
          <label class="atm-action-label">Recipient email
            <input name="recipient_email" type="email" required autocomplete="email" placeholder="recipient@example.com">
          </label>
          <label class="atm-action-label">Amount (NGN)
            <input name="amount" type="number" min="0.01" max="100000" step="0.01" required placeholder="1000.00">
          </label>
          <label class="atm-action-label">Description (optional)
            <input name="description" type="text" maxlength="160" placeholder="Transfer note">
          </label>`;
      } else if (mode === "withdraw") {
        title = "Simulated withdrawal";
        fields = `
          <label class="atm-action-label">Amount (NGN)
            <input name="amount" type="number" min="0.01" max="100000" step="0.01" required placeholder="1000.00">
          </label>
          <label class="atm-action-label">Demo destination
            <select name="destination" required>
              <option value="demo_bank">Demo bank account</option>
              <option value="demo_cash">Demo cash payout</option>
            </select>
          </label>`;
      } else {
        title = "Simulated " + serviceNames[mode] + " payment";
        const referenceLabel = mode === "electricity"
          ? "Meter number"
          : mode === "tv"
            ? "Smartcard / decoder number"
            : "Phone number";

        fields = `
          <label class="atm-action-label">${referenceLabel}
            <input name="customer_reference" type="text" maxlength="100" required placeholder="Enter ${referenceLabel.toLowerCase()}">
          </label>
          <label class="atm-action-label">Amount (NGN)
            <input name="amount" type="number" min="0.01" max="100000" step="0.01" required placeholder="1000.00">
          </label>`;
      }

      actionDialog.innerHTML = `
        <form id="atm-naira-action-form">
          <h3 style="margin:0 0 8px;font-size:1.2rem;">${title}</h3>
          <p style="color:#aab8ca;font-size:.9rem;line-height:1.5;">
            Demo transaction only. No bank, telecom, electricity or TV provider will receive money or process a real payment.
          </p>
          <div style="display:grid;gap:14px;margin:18px 0;">${fields}</div>
          <div style="display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap;">
            <button type="button" id="atm-naira-action-cancel">Cancel</button>
            <button type="submit" id="atm-naira-action-submit">Review transaction</button>
          </div>
        </form>`;

      const form = actionDialog.querySelector("#atm-naira-action-form");
      const submit = actionDialog.querySelector("#atm-naira-action-submit");

      actionDialog.querySelector("#atm-naira-action-cancel").addEventListener("click", () => {
        actionDialog.close();
      });

      form.addEventListener("submit", async event => {
        event.preventDefault();
        if (!form.reportValidity()) return;

        const values = Object.fromEntries(new FormData(form).entries());
        const amountText = String(values.amount || "").trim();
        const amount = Number(amountText);

        if (!/^\d+(\.\d{1,2})?$/.test(amountText) ||
            !Number.isFinite(amount) || amount <= 0 || amount > 100000) {
          window.alert("Enter a valid amount from NGN 0.01 to NGN 100,000, with no more than two decimal places.");
          return;
        }

        let endpoint;
        let payload;
        let summary;

        const idempotencyKey = "naira-" +
          (window.crypto?.randomUUID
            ? window.crypto.randomUUID()
            : Date.now() + "-" + Math.random().toString(16).slice(2));

        if (mode === "transfer") {
          const recipient = values.recipient_email.trim();
          endpoint = "/api/wallet/transfer";
          payload = {
            recipient_email: recipient,
            amount: amountText,
            description: values.description.trim() || null,
            idempotency_key: idempotencyKey
          };
          summary = "Recipient: " + recipient;
        } else if (mode === "withdraw") {
          endpoint = "/api/finance/simulate-withdrawal";
          payload = {
            amount: amountText,
            destination: values.destination,
            idempotency_key: idempotencyKey
          };
          summary = "Destination: " + values.destination;
        } else {
          const customerReference = values.customer_reference.trim();
          if (!customerReference) {
            window.alert("Enter the required customer reference.");
            return;
          }
          endpoint = "/api/finance/simulate-service-payment";
          payload = {
            category: mode,
            amount: amountText,
            customer_reference: customerReference,
            idempotency_key: idempotencyKey
          };
          summary = "Customer reference: " + customerReference;
        }

        const confirmed = window.confirm(
          "REVIEW SIMULATED TRANSACTION\n\n" +
          "Action: " + title + "\n" +
          "Amount: " + formatNGN(amount) + "\n" +
          summary + "\n\n" +
          "This will update your AfriTechMind demo ledger only. " +
          "No real money will move and no external provider will be paid.\n\n" +
          "Continue?"
        );

        if (!confirmed) return;

        submit.disabled = true;
        submit.textContent = "Processing...";

        let result;
        try {
          result = await request(endpoint, {
            method: "POST",
            body: JSON.stringify(payload)
          });
        } catch (error) {
          window.alert(
            "Transaction was not confirmed:\n" +
            (error.message || "Unknown error") +
            "\n\nCheck your transaction history before trying again."
          );
          submit.disabled = false;
          submit.textContent = "Review transaction";
          return;
        }

        actionDialog.close();

        let refreshMessage = "";
        try {
          await loadWallet();
        } catch (error) {
          refreshMessage = "\nWallet refresh needs attention: " +
            (error.message || "Refresh failed");
        }

        window.alert(
          "SIMULATED TRANSACTION RECORDED\n\n" +
          "Amount: " + formatNGN(Number(result.amount || amountText)) + "\n" +
          "Reference: " + (result.reference || "Unavailable") + "\n" +
          "New balance: " +
          (result.new_balance != null
            ? formatNGN(Number(result.new_balance))
            : "Refreshed wallet balance") +
          "\n\nNo real funds moved and no external provider was paid." +
          refreshMessage
        );
      });

      actionDialog.showModal();
      const firstInput = actionDialog.querySelector("input");
      if (firstInput) firstInput.focus();
    }

    const transferButton = container.querySelector("#atm-naira-transfer");
    const withdrawButton = container.querySelector("#atm-naira-withdraw");

    if (transferButton) {
      transferButton.addEventListener("click", () => openFinancialAction("transfer"));
    }
    if (withdrawButton) {
      withdrawButton.addEventListener("click", () => openFinancialAction("withdraw"));
    }

    container.querySelectorAll("[data-sim-service]").forEach(button => {
      button.addEventListener("click", () => {
        openFinancialAction(button.dataset.simService);
      });
    });
    refreshButton.addEventListener("click", loadWallet);
    await loadWallet();
  }
  async function refreshProfile() {
    try {
      const result = await request("/api/auth/me");
      const user = result.user || result;

      if (element("atm-account")) {
        element("atm-account").textContent =
          user.display_name || user.email || "Signed in";
      }
    } catch (error) {
      if (token) showMessage(error.message, "error");
    }
  }

  function logout() {
    token = null;
    authMode = "welcome";
    sessionStorage.removeItem(TOKEN_KEY);
    render();
  }


  async function mountStellar(container) {
    if (!container) return;

    if (!document.getElementById("atm-stellar-dashboard-styles")) {
      const style = document.createElement("style");
      style.id = "atm-stellar-dashboard-styles";
      style.textContent = `
        #atm-stellar {
          --sw-bg: #0b1420;
          --sw-panel: #111e2d;
          --sw-border: rgba(148,163,184,.16);
          --sw-muted: #91a4b8;
          --sw-text: #edf5fa;
          --sw-green: #42e0a1;
          width: min(1120px, 100%);
          margin: 0 auto;
          color: var(--sw-text);
          font-family: Inter, system-ui, -apple-system, sans-serif;
        }
        #atm-stellar * { box-sizing: border-box; }
        #atm-stellar .sw-top {
          display:flex; align-items:center; justify-content:space-between;
          gap:14px; flex-wrap:wrap; margin-bottom:22px;
        }
        #atm-stellar .sw-eyebrow {
          color:var(--sw-green); font-size:11px; font-weight:800;
          letter-spacing:2px; text-transform:uppercase;
        }
        #atm-stellar h2 { font-size:clamp(23px,4vw,32px); margin:7px 0 5px; letter-spacing:-1px; }
        #atm-stellar .sw-muted { color:var(--sw-muted); font-size:13px; line-height:1.6; }
        #atm-stellar .sw-network {
          display:inline-flex; align-items:center; gap:8px;
          border:1px solid rgba(66,224,161,.25);
          background:rgba(66,224,161,.08); color:#8af0c3;
          border-radius:30px; padding:8px 12px; font-size:11px; font-weight:800;
        }
        #atm-stellar .sw-dot {
          width:7px; height:7px; border-radius:50%; background:var(--sw-green);
          box-shadow:0 0 12px rgba(66,224,161,.7);
        }
        #atm-stellar .sw-balance {
          position:relative; overflow:hidden; isolation:isolate;
          padding:clamp(22px,4vw,34px); border-radius:22px;
          border:1px solid rgba(87,226,174,.25);
          background:radial-gradient(ellipse at 90% 0%,rgba(66,224,161,.22),transparent 45%),
                     linear-gradient(135deg,#173b3b 0%,#102b35 48%,#102033 100%);
          box-shadow:0 18px 45px rgba(0,0,0,.2);
        }
        #atm-stellar .sw-balance:after {
          content:""; position:absolute; z-index:-1; width:210px; height:210px;
          border:1px solid rgba(255,255,255,.08); border-radius:50%;
          right:-65px; bottom:-135px; box-shadow:0 0 0 22px rgba(255,255,255,.025),
          0 0 0 46px rgba(255,255,255,.02);
        }
        #atm-stellar .sw-balance-label {
          color:#b6d7d0; font-size:12px; font-weight:700; letter-spacing:1.2px;
        }
        #atm-stellar .sw-amount {
          font-size:clamp(36px,7vw,54px); font-weight:800;
          letter-spacing:-2px; margin:12px 0 4px; overflow-wrap:anywhere;
        }
        #atm-stellar .sw-xlm { color:#a8d9cb; font-size:14px; font-weight:700; }
        #atm-stellar .sw-balance-foot {
          display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap;
          margin-top:25px; color:#b6d7d0; font-size:11px;
        }
        #atm-stellar .sw-actions { display:flex; gap:9px; flex-wrap:wrap; margin-top:20px; }
        #atm-stellar button {
          font:inherit; cursor:pointer; min-height:42px;
          border-radius:11px; padding:10px 15px; font-size:12px; font-weight:800;
          transition:transform .15s ease,opacity .15s ease;
        }
        #atm-stellar button:hover { transform:translateY(-1px); }
        #atm-stellar button:disabled { opacity:.55; cursor:wait; }
        #atm-stellar .sw-primary { background:var(--sw-green); color:#062219; border:0; }
        #atm-stellar .sw-secondary {
          color:var(--sw-text); background:#192b3d; border:1px solid var(--sw-border);
        }
        #atm-stellar .sw-grid {
          display:grid; grid-template-columns:minmax(0,1.25fr) minmax(230px,.75fr);
          gap:15px; margin-top:16px;
        }
        #atm-stellar .sw-card {
          min-width:0; background:linear-gradient(145deg,#142437,#101c2a);
          border:1px solid var(--sw-border); border-radius:17px; padding:19px;
        }
        #atm-stellar .sw-card-title {
          font-size:13px; font-weight:800; margin:0 0 15px;
        }
        #atm-stellar .sw-address {
          display:flex; align-items:center; gap:10px; min-width:0;
        }
        #atm-stellar .sw-address code {
          min-width:0; flex:1; overflow-wrap:anywhere; color:#d8e7f1;
          font-size:12px; line-height:1.7;
        }
        #atm-stellar .sw-copy { min-height:34px!important; padding:7px 10px!important; }
        #atm-stellar .sw-detail {
          display:flex; justify-content:space-between; gap:12px;
          padding:11px 0; border-top:1px solid var(--sw-border); font-size:12px;
        }
        #atm-stellar .sw-detail span:first-child { color:var(--sw-muted); }
        #atm-stellar .sw-detail strong { text-align:right; overflow-wrap:anywhere; }
        #atm-stellar .sw-assets { display:grid; gap:9px; }
        #atm-stellar .sw-asset {
          display:flex; align-items:center; justify-content:space-between;
          gap:12px; padding:12px; border:1px solid var(--sw-border);
          background:rgba(255,255,255,.025); border-radius:12px;
        }
        #atm-stellar .sw-asset-name { font-size:12px; font-weight:800; }
        #atm-stellar .sw-asset-amount { font-size:12px; text-align:right; overflow-wrap:anywhere; }
        #atm-stellar .sw-transactions { margin-top:16px; }
        #atm-stellar .sw-tx {
          display:flex; align-items:center; gap:12px; padding:14px 0;
          border-top:1px solid var(--sw-border); min-width:0;
        }
        #atm-stellar .sw-tx-icon {
          flex:0 0 38px; width:38px; height:38px; display:grid; place-items:center;
          border-radius:13px; background:rgba(66,224,161,.1); color:var(--sw-green);
          font-size:17px;
        }
        #atm-stellar .sw-tx-main { min-width:0; flex:1; }
        #atm-stellar .sw-tx-main strong { display:block; font-size:12px; }
        #atm-stellar .sw-tx-main small {
          display:block; color:var(--sw-muted); font-size:10px;
          margin-top:5px; overflow-wrap:anywhere;
        }
        #atm-stellar .sw-tx-status {
          font-size:10px; color:#8af0c3; font-weight:800;
          background:rgba(66,224,161,.09); border-radius:20px; padding:6px 8px;
        }
        #atm-stellar .sw-tx-status.failed { color:#ff9d9d; background:rgba(255,100,100,.1); }
        #atm-stellar .sw-empty {
          padding:22px 12px; text-align:center; color:var(--sw-muted);
          font-size:12px; line-height:1.7;
        }
        #atm-stellar .sw-status {
          margin-top:15px; border:1px solid var(--sw-border); border-radius:12px;
          padding:12px 14px; color:#c4d4df; background:#142437;
          font-size:12px; line-height:1.6;
        }
        #atm-stellar .sw-status.error {
          color:#ffb2b2; border-color:rgba(255,120,120,.25);
          background:rgba(130,40,40,.12);
        }
        #atm-stellar .sw-footer {
          display:flex; gap:9px; align-items:flex-start; margin-top:18px;
          color:var(--sw-muted); font-size:10px; line-height:1.7;
        }
        #atm-stellar a { color:var(--sw-green); text-decoration:none; }
        #atm-stellar a:hover { text-decoration:underline; }
        @media(max-width:700px) {
          #atm-stellar .sw-grid { grid-template-columns:1fr; }
          #atm-stellar .sw-card { padding:16px; }
        }
        @media(max-width:480px) {
          #atm-stellar { padding:0!important; }
          #atm-stellar .sw-top { align-items:flex-start; }
          #atm-stellar .sw-network { font-size:10px; }
          #atm-stellar .sw-balance { border-radius:18px; padding:22px 18px; }
          #atm-stellar .sw-amount { font-size:38px; }
          #atm-stellar .sw-actions { display:grid; grid-template-columns:1fr 1fr; }
          #atm-stellar .sw-actions button { width:100%; padding:10px 8px; }
          #atm-stellar .sw-actions .sw-primary { grid-column:1/-1; }
          #atm-stellar .sw-address { align-items:flex-start; flex-wrap:wrap; }
          #atm-stellar .sw-address code { flex-basis:calc(100% - 48px); }
          #atm-stellar .sw-tx-status { font-size:9px; }
        }
      `;
      document.head.appendChild(style);
    }

    container.innerHTML = `
      <section id="atm-stellar">
        <header class="sw-top">
          <div>
            <div class="sw-eyebrow">AfriTechMind / Digital assets</div>
            <h2>Stellar Wallet</h2>
            <div class="sw-muted">Your wallet overview, on Stellar Testnet.</div>
          </div>
          <div class="sw-network"><span class="sw-dot"></span> STELLAR TESTNET</div>
        </header>

        <section class="sw-balance">
          <div class="sw-balance-label">TOTAL NATIVE ASSET BALANCE</div>
          <div class="sw-amount" id="atm-stellar-balance">ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â</div>
          <div class="sw-xlm">XLM Ãƒâ€šÃ‚Â· Testnet</div>
          <div class="sw-balance-foot">
            <span>Public blockchain account</span>
            <span id="atm-stellar-updated">Awaiting account data</span>
          </div>
        </section>

        <div class="sw-actions">
          <button class="sw-primary" id="atm-stellar-connect">Connect Varial Wallet</button>
          <button class="sw-secondary" id="atm-stellar-refresh" hidden>ÃƒÂ¢Ã¢â‚¬Â Ã‚Â» Refresh</button>
          <button class="sw-secondary" id="atm-stellar-disconnect" hidden>Disconnect</button>
        </div>

        <div class="sw-status" id="atm-stellar-status" role="status">
          Ready to connect. Unlock Varial and make sure it is set to Testnet.
        </div>

        <div id="atm-stellar-account" hidden>
          <div class="sw-grid">
            <section class="sw-card">
              <h3 class="sw-card-title">Wallet address</h3>
              <div class="sw-address">
                <code id="atm-stellar-address"></code>
                <button class="sw-secondary sw-copy" id="atm-stellar-copy">Copy</button>
              </div>
              <div class="sw-detail">
                <span>Network</span><strong>Stellar Testnet</strong>
              </div>
              <div class="sw-detail">
                <span>Account sequence</span><strong id="atm-stellar-sequence">ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â</strong>
              </div>
              <div class="sw-detail">
                <span>Ownership proof</span><strong>Not verified</strong>
              </div>
              <div class="sw-detail">
                <span>Explorer</span>
                <a id="atm-stellar-explorer" target="_blank" rel="noopener noreferrer">View account ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â€</a>
              </div>
            </section>

            <section class="sw-card">
              <h3 class="sw-card-title">Your assets</h3>
              <div class="sw-assets" id="atm-stellar-assets">
                <div class="sw-empty">Waiting for live account balances.</div>
              </div>
            </section>
          </div>

          <section class="sw-card sw-transactions">
            <h3 class="sw-card-title">Recent activity <span class="sw-muted">Ãƒâ€šÃ‚Â· Latest 10</span></h3>
            <div id="atm-stellar-transactions">
              <div class="sw-empty">Transaction activity will appear here.</div>
            </div>
          </section>
        </div>

        <div class="sw-footer">
          <span>ÃƒÂ¢Ã¢â‚¬â€Ã‹â€ </span>
          <span>Read-only connection. Your secret key stays in Varial. AfriTechMind does not submit transactions. Testnet assets have no monetary value. Wallet address connection does not prove ownership.</span>
        </div>
      </section>
    `;

    const byId = id => container.querySelector("#" + id);
    const connectButton = byId("atm-stellar-connect");
    const refreshButton = byId("atm-stellar-refresh");
    const disconnectButton = byId("atm-stellar-disconnect");
    const status = byId("atm-stellar-status");
    const accountPanel = byId("atm-stellar-account");
    let publicAddress = sessionStorage.getItem("afritechmind_stellar_public_key") || "";

    function setStatus(message, isError = false) {
      status.textContent = message;
      status.classList.toggle("error", isError);
    }

    async function apiGet(path) {
      const accessToken = sessionStorage.getItem(TOKEN_KEY);
      if (!accessToken) throw new Error("Please sign in to AfriTechMind first.");

      const response = await fetch(API + path, {
        method: "GET",
        headers: { Authorization: "Bearer " + accessToken }
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Wallet service request failed (" + response.status + ").");
      }
      return data;
    }

    function showConnected(address) {
      publicAddress = address;
      sessionStorage.setItem("afritechmind_stellar_public_key", address);
      byId("atm-stellar-address").textContent = address;
      byId("atm-stellar-explorer").href =
        "https://stellar.expert/explorer/testnet/account/" + encodeURIComponent(address);
      accountPanel.hidden = false;
      connectButton.hidden = true;
      refreshButton.hidden = false;
      disconnectButton.hidden = false;
    }

    function showDisconnected() {
      publicAddress = "";
      sessionStorage.removeItem("afritechmind_stellar_public_key");
      accountPanel.hidden = true;
      connectButton.hidden = false;
      refreshButton.hidden = true;
      disconnectButton.hidden = true;
      byId("atm-stellar-balance").textContent = "ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â";
      byId("atm-stellar-transactions").replaceChildren();
    }

    function showAssets(balances) {
      const list = byId("atm-stellar-assets");
      list.replaceChildren();

      if (!balances || !balances.length) {
        const empty = document.createElement("div");
        empty.className = "sw-empty";
        empty.textContent = "No balances were returned for this account.";
        list.appendChild(empty);
        return;
      }

      balances.forEach(asset => {
        const row = document.createElement("div");
        row.className = "sw-asset";

        const name = document.createElement("div");
        name.className = "sw-asset-name";
        name.textContent = asset.asset_type === "native"
          ? "Stellar Lumens (XLM)"
          : (asset.asset_code || "Issued asset");

        const amount = document.createElement("div");
        amount.className = "sw-asset-amount";
        amount.textContent = asset.balance + " " +
          (asset.asset_type === "native" ? "XLM" : (asset.asset_code || ""));

        row.append(name, amount);
        list.appendChild(row);
      });
    }

    function showTransactions(transactions) {
      const list = byId("atm-stellar-transactions");
      list.replaceChildren();

      if (!transactions || !transactions.length) {
        const empty = document.createElement("div");
        empty.className = "sw-empty";
        empty.textContent = "No transactions have been recorded for this account yet.";
        list.appendChild(empty);
        return;
      }

      transactions.forEach(tx => {
        const row = document.createElement("div");
        row.className = "sw-tx";

        const icon = document.createElement("div");
        icon.className = "sw-tx-icon";
        icon.textContent = tx.successful ? "ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â€" : "!";

        const main = document.createElement("div");
        main.className = "sw-tx-main";

        const title = document.createElement("strong");
        title.textContent = tx.memo ? "Transaction Ãƒâ€šÃ‚Â· " + tx.memo : "Stellar transaction";

        const detail = document.createElement("small");
        const date = tx.created_at ? new Date(tx.created_at).toLocaleString() : "Date unavailable";
        detail.textContent = date + " Ãƒâ€šÃ‚Â· " + (tx.operation_count ?? "ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â") +
          " operation(s) Ãƒâ€šÃ‚Â· Fee: " + (tx.fee_charged ?? "ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â") + " stroops";

        const link = document.createElement("a");
        link.href = "https://stellar.expert/explorer/testnet/tx/" + encodeURIComponent(tx.hash || "");
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "View on Stellar Explorer ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â€";
        link.style.fontSize = "10px";

        main.append(title, detail, link);

        const badge = document.createElement("span");
        badge.className = "sw-tx-status" + (tx.successful ? "" : " failed");
        badge.textContent = tx.successful ? "SUCCESS" : "FAILED";

        row.append(icon, main, badge);
        list.appendChild(row);
      });
    }

    async function loadAccount(address) {
      setStatus("Fetching your public account data from Stellar Testnet...");
      byId("atm-stellar-updated").textContent = "UpdatingÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦";

      const account = await apiGet("/api/stellar/account/" + encodeURIComponent(address));
      const native = (account.balances || []).find(item => item.asset_type === "native");

      byId("atm-stellar-balance").textContent = native
        ? Number(native.balance).toLocaleString(undefined, { maximumFractionDigits: 7 })
        : "0";
      byId("atm-stellar-sequence").textContent = account.sequence || "ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â";
      byId("atm-stellar-updated").textContent = "Updated " + new Date().toLocaleTimeString();
      showAssets(account.balances || []);

      try {
        const history = await apiGet(
          "/api/stellar/transactions/" + encodeURIComponent(address) + "?limit=10"
        );
        showTransactions(history.transactions || []);
        setStatus("Live account balance and transaction activity loaded from Stellar Testnet.");
      } catch (error) {
        const list = byId("atm-stellar-transactions");
        list.replaceChildren();
        const message = document.createElement("div");
        message.className = "sw-empty";
        message.textContent = "Balance loaded, but transaction history is temporarily unavailable: " + error.message;
        list.appendChild(message);
        setStatus("Account balance loaded. Transaction history could not be retrieved.", true);
      }
    }

    async function connectWallet() {
      try {
        connectButton.disabled = true;
        connectButton.textContent = "ConnectingÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦";
        setStatus("Checking Varial wallet and Testnet networkÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦");

        if (!sessionStorage.getItem(TOKEN_KEY)) {
          throw new Error("Sign in to AfriTechMind before connecting your Stellar wallet.");
        }

        const api = window.freighterApi;
        if (!api) throw new Error("Varial wallet interface was not detected. Unlock Varial and refresh AfriTechMind.");

        const connection = await api.isConnected();
        if (connection.error) throw new Error(connection.error.message || String(connection.error));
        if (!connection.isConnected) throw new Error("Varial is not available. Unlock the wallet extension and try again.");

        const access = await api.requestAccess();
        if (access.error) throw new Error(access.error.message || String(access.error));
        if (!access.address) throw new Error("Varial did not return a public address.");

        const network = await api.getNetworkDetails();
        if (network.error) throw new Error(network.error.message || String(network.error));

        if (network.networkPassphrase !== "Test SDF Network ; September 2015") {
          throw new Error("Select Test Net in Varial settings, then reconnect.");
        }

        showConnected(access.address);
        await loadAccount(access.address);
      } catch (error) {
        setStatus(error.message || "Wallet connection failed.", true);
      } finally {
        connectButton.disabled = false;
        connectButton.textContent = "Connect Varial Wallet";
      }
    }

    connectButton.addEventListener("click", connectWallet);

    refreshButton.addEventListener("click", async () => {
      if (!publicAddress) return;
      refreshButton.disabled = true;
      try {
        await loadAccount(publicAddress);
      } catch (error) {
        setStatus(error.message || "Could not refresh account data.", true);
        byId("atm-stellar-updated").textContent = "Update failed";
      } finally {
        refreshButton.disabled = false;
      }
    });

    disconnectButton.addEventListener("click", () => {
      showDisconnected();
      setStatus("Wallet disconnected from this AfriTechMind session.");
    });

    byId("atm-stellar-copy").addEventListener("click", async () => {
      if (!publicAddress) return;
      try {
        await navigator.clipboard.writeText(publicAddress);
        byId("atm-stellar-copy").textContent = "Copied!";
      } catch {
        setStatus("Copy was blocked by the browser. Select and copy the address manually.", true);
      }
    });

    if (publicAddress) {
      showConnected(publicAddress);
      loadAccount(publicAddress).catch(error => {
        setStatus(error.message || "Could not load the saved public address.", true);
        byId("atm-stellar-updated").textContent = "Update failed";
      });
    }
  }
  function mount(container) {
    if (!container) {
      console.error("Wallet mount container is missing.");
      return;
    }

    if (!document.getElementById("atm-wallet-styles")) {
      const style = document.createElement("style");
      style.id = "atm-wallet-styles";
      style.textContent = styles;
      document.head.appendChild(style);
    }

    let section = container.querySelector("#atm-wallet");

    if (!section) {
      section = document.createElement("section");
      section.id = "atm-wallet";
      section.innerHTML = `
        <div id="atm-message" class="atm-message" hidden></div>
        <div id="atm-wallet-root"></div>
      `;
      container.appendChild(section);
    }

    render();
  }

  function showAuthentication(mode) {
    authMode = mode === "login" ? "login" : "register";
    render();
  }

  window.AfriTechMindWallet = {
    mount,
    mountStellar,
    mountNaira,
    showAuthentication
  };
})();
