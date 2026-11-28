/* AfriTrade frontend (isolated AfriTechMind module).
 *
 * Security model (matches backend):
 * - Never asks for / stores Stellar secret keys. Only PUBLIC addresses + tx hashes.
 * - Reuses existing AfriTechMind auth (sessionStorage 'afritechmind_access_token').
 * - On-chain mutations are performed by the user's OWN wallet; this UI submits
 *   the resulting tx_hash to the backend, which re-verifies on-chain itself.
 * - Stellar TESTNET ONLY. Testnet tokens are not real money.
 */
"use strict";

const val = id => (document.getElementById(id).value || "").trim();
const api = () => val("api").replace(/\/$/, "");
const token = () => sessionStorage.getItem("afritechmind_access_token") || "";
const set = (id, txt) => { document.getElementById(id).textContent = txt; };

async function req(method, path, body) {
  const res = await fetch(api() + path, {
    method,
    headers: { "Content-Type": "application/json", ...(token() ? { Authorization: "Bearer " + token() } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : `HTTP ${res.status}`);
  return data;
}

async function checkAuth() {
  try {
    const me = await req("GET", "/api/auth/me");
    set("authStatus", "signed in: " + me.email);
  } catch (e) { set("authStatus", "not signed in: " + e.message); }
}

async function createOrder() {
  try {
    let milestones;
    try { milestones = JSON.parse(val("milestones")); }
    catch { throw new Error("Milestones must be valid JSON."); }
    const out = await req("POST", "/api/afritrade/orders", {
      title: val("title"),
      supplier_email: val("supplierEmail"),
      arbiter_email: val("arbiterEmail"),
      buyer_stellar_address: val("buyerPk") || null,
      supplier_stellar_address: val("supplierPk") || null,
      arbiter_stellar_address: val("arbiterPk") || null,
      asset_code: "XLM",
      asset_contract_id: val("asset"),
      total_amount: val("total"),
      milestones,
      network: "stellar-testnet",
    });
    document.getElementById("orderId").value = out.id;
    document.getElementById("createOut").textContent = JSON.stringify(out, null, 2);
    // Show the on-chain contract call the user's wallet must sign.
    document.getElementById("createOut").textContent +=
      "\n\n// On-chain: sign with buyer wallet, then Verify + link on-chain.\n" +
      "stellar contract invoke --id " + (val("contract") || "<CONTRACT_ID>") +
      " --source-account <buyer-identity> --network testnet -- create_order" +
      " --buyer " + (val("buyerPk") || "<buyer-G>") +
      " --supplier " + (val("supplierPk") || "<supplier-G>") +
      " --arbiter " + (val("arbiterPk") || "<arbiter-G>") +
      " --asset " + val("asset") +
      " --total_amount " + val("total") +
      " --milestones-file-path milestones.json";
  } catch (e) { document.getElementById("createOut").textContent = "Error: " + e.message; }
}

async function linkOnchain() {
  try {
    const out = await req("POST", `/api/afritrade/orders/${val("orderId")}/onchain`, {
      contract_id: val("contract"), onchain_order_id: Number(val("onchainId")), tx_hash: val("txHash"),
    });
    document.getElementById("opOut").textContent = JSON.stringify(out, null, 2);
  } catch (e) { document.getElementById("opOut").textContent = "Error: " + e.message; }
}

async function post(sub, body) {
  try {
    const out = await req("POST", `/api/afritrade/orders/${val("orderId")}/${sub}`, body || {});
    document.getElementById("opOut").textContent = JSON.stringify(out, null, 2);
  } catch (e) { document.getElementById("opOut").textContent = "Error: " + e.message; }
}

async function evidence() {
  try {
    const out = await req("POST",
      `/api/afritrade/orders/${val("orderId")}/milestones/${val("milestoneId")}/evidence`,
      { evidence: val("evidence"), tx_hash: val("txHash") });
    document.getElementById("opOut").textContent = JSON.stringify(out, null, 2);
  } catch (e) { document.getElementById("opOut").textContent = "Error: " + e.message; }
}

async function dispute() {
  try {
    const out = await req("POST", `/api/afritrade/orders/${val("orderId")}/disputes`,
      { reason: val("reason"), tx_hash: val("txHash") });
    document.getElementById("opOut").textContent = JSON.stringify(out, null, 2);
  } catch (e) { document.getElementById("opOut").textContent = "Error: " + e.message; }
}

async function loadOrder() {
  try {
    const order = (await req("GET", `/api/afritrade/orders/${val("orderId")}`)).order;
    document.getElementById("orderOut").textContent = JSON.stringify(order, null, 2);
    const tx = await req("GET", `/api/afritrade/orders/${val("orderId")}/transactions`);
    document.getElementById("txOut").textContent = JSON.stringify(tx.verified_events, null, 2);
  } catch (e) { document.getElementById("orderOut").textContent = "Error: " + e.message; }
}
