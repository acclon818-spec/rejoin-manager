/* ============================================================
   REJOIN MANAGER - giao dien dieu khien
   ============================================================ */

let ACCOUNTS = [];
let POLL_TIMER = null;

const $ = (sel) => document.querySelector(sel);

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function timeAgo(ts) {
  if (!ts) return "chưa bao giờ";
  const d = Date.now() / 1000 - ts;
  if (d < 10) return "vừa xong";
  if (d < 60) return Math.floor(d) + " giây trước";
  if (d < 3600) return Math.floor(d / 60) + " phút trước";
  if (d < 86400) return Math.floor(d / 3600) + " giờ trước";
  return Math.floor(d / 86400) + " ngày trước";
}

function shortClock(ts) {
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  // het phien dang nhap -> dua ve trang login
  if (res.status === 401 && !path.includes("/api/login")) {
    location.href = "/login";
    throw new Error("Cần đăng nhập");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Lỗi không xác định");
  return data;
}

/* ------------------------------------------------------------ dang nhap web */
async function loadUsers() {
  try {
    const me = await api("/api/me").catch(() => null);
    if (me && me.username) $("#whoami").textContent = "👤 " + me.username;
    const data = await api("/api/users");
    renderUsers(data.users || []);
  } catch (_) { /* da bi day ve login neu het phien */ }
}

function renderUsers(users) {
  const box = $("#userList");
  box.innerHTML = users.map((u) => `
    <div class="user-row">
      <span class="user-name">👤 ${esc(u.username)}</span>
      <span class="user-actions">
        <button class="btn ghost small" onclick="changePwd(${u.id}, '${esc(u.username)}')">Đổi mật khẩu</button>
        <button class="btn danger small" onclick="delUser(${u.id}, '${esc(u.username)}')">Xoá</button>
      </span>
    </div>`).join("");
}

async function addUser() {
  const msg = $("#userMsg");
  const name = $("#newUserName").value.trim();
  const pwd = $("#newUserPwd").value;
  msg.textContent = "";
  try {
    await api("/api/users", {
      method: "POST",
      body: JSON.stringify({ username: name, password: pwd }),
    });
    $("#newUserName").value = "";
    $("#newUserPwd").value = "";
    msg.textContent = "✓ đã tạo";
    loadUsers();
  } catch (err) {
    msg.textContent = "✕ " + err.message;
  }
  setTimeout(() => { msg.textContent = ""; }, 4000);
}

async function delUser(id, name) {
  if (!confirm(`Xoá tài khoản đăng nhập "${name}"?`)) return;
  try {
    await api(`/api/users/${id}`, { method: "DELETE" });
    loadUsers();
  } catch (err) {
    alert("Lỗi: " + err.message);
  }
}

async function changePwd(id, name) {
  const pwd = prompt(`Mật khẩu mới cho "${name}" (từ 4 ký tự):`);
  if (pwd === null) return;
  try {
    await api(`/api/users/${id}/password`, {
      method: "POST",
      body: JSON.stringify({ password: pwd }),
    });
    alert("✓ Đã đổi mật khẩu. Nếu là tài khoản của chính mình, hãy đăng nhập lại.");
    if ((await api("/api/me").catch(() => null)) == null) location.href = "/login";
    loadUsers();
  } catch (err) {
    alert("Lỗi: " + err.message);
  }
}

$("#btnLogout").addEventListener("click", async () => {
  try { await api("/api/logout", { method: "POST" }); } catch (_) {}
  location.href = "/login";
});

$("#btnAddUser").addEventListener("click", addUser);

/* ------------------------------------------------------------ tai du lieu */
let SETTINGS = {};
let SETTINGS_DIRTY = false;

async function refresh() {
  try {
    const data = await api("/api/state");
    ACCOUNTS = data.accounts || [];
    SETTINGS = data.settings || {};
    renderDevices(data.devices || []);
    renderStats(data.stats || {});
    if (!SETTINGS_DIRTY) renderSettings(SETTINGS);
    renderTable();
    renderEvents(data.events || []);
    $("#staleSec").textContent = data.stale_seconds || 45;
    $("#liveDot").classList.add("on");
    $("#liveText").textContent = "trực tiếp";
  } catch (err) {
    $("#liveDot").classList.remove("on");
    $("#liveText").textContent = "mất kết nối";
  }
}

/* ------------------------------------------------------------ tai nguyen thiet bi */
function bar(pct, cls) {
  const v = Math.max(0, Math.min(100, Number(pct) || 0));
  return `<div class="meter"><div class="meter-fill ${cls}" style="width:${v.toFixed(1)}%"></div></div>`;
}

function level(pct) {
  if (pct >= 85) return "hot";
  if (pct >= 60) return "warm";
  return "cool";
}

function renderDevices(devices) {
  const sec = $("#deviceSection");
  if (!devices || !devices.length) {
    sec.classList.add("hidden");
    return;
  }
  sec.classList.remove("hidden");
  $("#deviceCount").textContent = `${devices.length} thiết bị`;

  $("#deviceGrid").innerHTML = devices.map((d) => {
    const ramGb = (d.ram_used_mb / 1024).toFixed(2);
    const ramTot = (d.ram_total_mb / 1024).toFixed(2);
    const gpuTxt = d.gpu_name ? `${d.gpu_name} · ${Math.round(d.gpu)}%` : "không đọc được";
    const tempTxt = d.gpu_temp ? `${Math.round(d.gpu_temp)}°C` : (d.cpu_temp ? `${Math.round(d.cpu_temp)}°C` : "—");
    return `
      <div class="device ${d.online ? "" : "down"}">
        <div class="device-head">
          <span class="device-name">${esc(d.name)}</span>
          <span class="device-mode">${esc(d.mode || "local")}</span>
          <span class="badge ${d.online ? "online" : "offline"}">${d.online ? "đang chạy" : "mất kết nối"}</span>
        </div>

        <div class="res">
          <div class="res-top"><span>CPU</span>
            <span class="mono">${Math.round(d.cpu)}%${d.cpu_freq ? ` · ${d.cpu_freq} MHz` : ""}${d.cpu_cores ? ` · ${d.cpu_cores} nhân` : ""}</span>
          </div>
          ${bar(d.cpu, level(d.cpu))}
        </div>

        <div class="res">
          <div class="res-top"><span>RAM</span>
            <span class="mono">${ramGb} / ${ramTot} GB · ${Math.round(d.ram_pct)}%</span>
          </div>
          ${bar(d.ram_pct, level(d.ram_pct))}
        </div>

        <div class="res">
          <div class="res-top"><span>GPU</span><span class="mono">${gpuTxt}</span></div>
          ${bar(d.gpu, level(d.gpu))}
        </div>

        <div class="device-foot">
          <span>🌡 ${tempTxt}</span>
          ${d.battery ? `<span>🔋 ${Math.round(d.battery)}%</span>` : ""}
          <span>${d.online ? timeAgo(d.last_seen) : "mất liên lạc"}</span>
        </div>
      </div>`;
  }).join("");
}

/* ------------------------------------------------------------ cai dat tu dong */
function renderSettings(s) {
  $("#setAuto").checked = s.auto_rejoin === "1";
  $("#setCooldown").value = s.auto_rejoin_cooldown || 60;

  // Discord
  $("#setNotifyOn").checked = s.notify_enabled === "1";
  $("#setWebhook").value = s.discord_webhook || "";
  $("#setHot").value = s.notify_hot || 90;
  $("#setNotifyCd").value = s.notify_cooldown || 60;
  const evs = (s.notify_events || "").split(",").map((x) => x.trim());
  ["evAuto", "evRejoin", "evOffline", "evOnline", "evHot"].forEach((id) => {
    const el = $("#" + id);
    el.checked = evs.includes(el.value);
  });
}

function collectNotifyEvents() {
  return ["evAuto", "evRejoin", "evOffline", "evOnline", "evHot"]
    .filter((id) => $("#" + id).checked)
    .map((id) => $("#" + id).value);
}

async function saveNotify() {
  $("#notifyMsg").textContent = "";
  try {
    const res = await api("/api/settings", {
      method: "POST",
      body: JSON.stringify({
        notify_enabled: $("#setNotifyOn").checked ? 1 : 0,
        discord_webhook: $("#setWebhook").value.trim(),
        notify_events: collectNotifyEvents().join(","),
        notify_hot: $("#setHot").value,
        notify_cooldown: $("#setNotifyCd").value,
      }),
    });
    SETTINGS = res.settings || SETTINGS;
    SETTINGS_DIRTY = false;
    renderSettings(SETTINGS);
    $("#notifyMsg").textContent = "✓ đã lưu";
    setTimeout(() => { $("#notifyMsg").textContent = ""; }, 2500);
  } catch (err) {
    $("#notifyMsg").textContent = "✕ " + err.message;
  }
}

["#setAuto", "#setCooldown", "#setNotifyOn", "#setWebhook",
 "#setHot", "#setNotifyCd", "#evAuto", "#evRejoin", "#evOffline", "#evOnline", "#evHot"].forEach((sel) => {
  $(sel).addEventListener("input", () => { SETTINGS_DIRTY = true; });
  $(sel).addEventListener("change", () => { SETTINGS_DIRTY = true; });
});

$("#btnSaveSettings").addEventListener("click", async () => {
  $("#setMsg").textContent = "";
  try {
    const res = await api("/api/settings", {
      method: "POST",
      body: JSON.stringify({
        auto_rejoin: $("#setAuto").checked ? 1 : 0,
        auto_rejoin_cooldown: $("#setCooldown").value,
      }),
    });
    SETTINGS = res.settings || SETTINGS;
    SETTINGS_DIRTY = false;
    renderSettings(SETTINGS);
    $("#setMsg").textContent = "✓ đã lưu";
    setTimeout(() => { $("#setMsg").textContent = ""; }, 2500);
    refresh();
  } catch (err) {
    $("#setMsg").textContent = "✕ " + err.message;
  }
});

async function toggleAuto(id, next) {
  try {
    await api(`/api/accounts/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ auto_rejoin: next }),
    });
    refresh();
  } catch (err) {
    alert("Lỗi: " + err.message);
  }
}

/* ------------------------------------------------------------ SO DEM CUON (GSAP-style, vanilla 0KB) */
/* Dem tu gia tri cu den gia tri moi trong 0.45s — chi chay khi SO DOI,
   khong co loop nao chay nen -> khong lag */
const _counters = new WeakMap();
function setCount(el, target) {
  const from = _counters.get(el) ?? 0;
  if (from === target) { el.textContent = target; return; }
  if (from > target || (from === 0 && target < 20)) { el.textContent = target; _counters.set(el, target); return; }
  if (el._raf) cancelAnimationFrame(el._raf);
  const t0 = performance.now();
  const dur = 450;
  const tick = (t) => {
    const p = Math.min(1, (t - t0) / dur);
    const eased = 1 - Math.pow(1 - p, 3);           // cubic out (easing GSAP hay dung)
    el.textContent = Math.round(from + (target - from) * eased);
    if (p < 1) el._raf = requestAnimationFrame(tick);
    else _counters.set(el, target);
  };
  el._raf = requestAnimationFrame(tick);
  _counters.set(el, target);
}

function renderStats(s) {
  setCount($("#stTotal"), s.total || 0);
  setCount($("#stOnline"), s.online || 0);
  setCount($("#stOffline"), s.offline || 0);
  setCount($("#stRejoining"), s.rejoining || 0);
  setCount($("#stToday"), s.rejoin_today || 0);
}

/* ------------------------------------------------------------ bang */
function renderTable() {
  const q = ($("#search").value || "").trim().toLowerCase();
  const rows = ACCOUNTS.filter((a) => {
    if (!q) return true;
    return [a.username, a.display_name, a.place_id, a.device, a.note]
      .join(" ").toLowerCase().includes(q);
  });

  const tbody = $("#tbody");
  renderCards(rows);
  if (!rows.length) {
    tbody.innerHTML = "";
    $("#emptyState").classList.toggle("hidden", ACCOUNTS.length > 0);
    $("#tableCount").textContent = ACCOUNTS.length ? "0 kết quả" : "";
    return;
  }
  $("#emptyState").classList.add("hidden");
  $("#tableCount").textContent = `${rows.length} / ${ACCOUNTS.length} tài khoản`;

  const badge = (st) => {
    const map = {
      online: ["online", "Đang treo"],
      offline: ["offline", "Rớt mạng"],
      rejoining: ["rejoining", "Đang rejoin"],
    };
    const [cls, label] = map[st] || map.offline;
    return `<span class="badge ${cls}">${label}</span>`;
  };

  tbody.innerHTML = rows.map((a) => {
    const rejoinDisabled = !a.place_id;
    return `
      <tr>
        <td>
          <div class="acc-name">${esc(a.username)}</div>
          ${a.display_name ? `<div class="acc-sub">${esc(a.display_name)}</div>` : ""}
          ${a.note ? `<div class="acc-sub">📝 ${esc(a.note)}</div>` : ""}
          ${a.auto_block ? `<div class="ac-block">⚠ ${esc(a.auto_block)}</div>` : ""}
        </td>
        <td class="mono">${a.place_id ? esc(a.place_id) : '<span style="color:#5f7285">—</span>'}</td>
        <td>${a.device ? esc(a.device) : '<span class="muted">—</span>'}</td>
        <td>${badge(a.status)}</td>
        <td class="muted small">${timeAgo(a.last_seen)}</td>
        <td class="num mono">${a.rejoin_count || 0}</td>
        <td class="num">
          <button class="toggle ${a.auto_rejoin ? "on" : ""}"
                  title="${a.auto_rejoin ? "Đang tự động rejoin — bấm để tắt" : "Đang tắt — bấm để bật tự động rejoin"}"
                  onclick="toggleAuto(${a.id}, ${a.auto_rejoin ? 0 : 1})">${a.auto_rejoin ? "Bật" : "Tắt"}</button>
        </td>
        <td>
          <div class="row-actions">
            <button class="btn primary small" ${rejoinDisabled ? 'disabled title="Chưa có Place ID"' : ""}
                    onclick="doRejoin(${a.id})">⟳ Rejoin</button>
            <button class="btn ghost small" onclick='openAccountModal(${a.id})'>Sửa</button>
            <button class="btn danger small" onclick="doDelete(${a.id})">Xoá</button>
          </div>
        </td>
      </tr>`;
  }).join("");
}

$("#search").addEventListener("input", renderTable);

/* --------------------------------------- giao diện kiểu APP (the card) */
let VIEW_MODE = localStorage.getItem("rejoin_view") ||
  (window.matchMedia("(max-width: 760px)").matches ? "app" : "table");

function applyView() {
  const isApp = VIEW_MODE === "app";
  $("#appCards").classList.toggle("hidden", !isApp);
  document.querySelector(".table-wrap").classList.toggle("hidden", isApp);
  $("#btnView").textContent = isApp ? "≡ Bảng" : "📱 App";
  localStorage.setItem("rejoin_view", VIEW_MODE);
}
$("#btnView").addEventListener("click", () => {
  VIEW_MODE = VIEW_MODE === "app" ? "table" : "app";
  applyView();
  renderTable();
});

function renderCards(rows) {
  const box = $("#appCards");
  if (!rows.length) {
    box.innerHTML = '<div class="empty small">Chưa có tài khoản — bấm “+ Thêm tài khoản”.</div>';
    return;
  }
  const stMap = {
    online:    ["ok",   "Đang chạy"],
    rejoining: ["warn", "Đang mở…"],
    offline:   ["bad",  "Rớt / chờ"],
  };
  box.innerHTML = rows.map((a) => {
    const [cls, label] = stMap[a.status] || stMap.offline;
    // Place ID: chi la so <=13 chu so; dai hon = DAI rac -> hien gon + do
    const pidOk = /^\d{1,13}$/.test((a.place_id || "").trim());
    const pidText = a.place_id
      ? (pidOk ? a.place_id : esc(a.place_id.slice(0, 12)) + "… SAI")
      : "chưa có ID";
    return `
    <div class="app-card ${cls}">
      <div class="ac-head">
        <span class="ac-dot ${cls}"></span>
        <div class="ac-name">${esc(a.username)}${a.display_name ? `<small>${esc(a.display_name)}</small>` : ""}</div>
        <span class="ac-status ${cls}">${label}</span>
      </div>
      <div class="ac-meta">
        <span class="ac-chip mono ${a.place_id && !pidOk ? "bad" : ""}" title="Place ID của game — Blox Fruits: 2753915549">🆔 ${pidText}</span>
        ${a.join_link ? '<span class="ac-chip" title="Acc luôn vào đúng server riêng này">🔗 server riêng</span>' : ""}
        ${a.auto_block ? `<div class="ac-block">⚠ ${esc(a.auto_block)}</div>` : ""}
        ${a.device ? `<span class="ac-chip">📱 ${esc(a.device)}</span>` : ""}
        <span class="ac-chip" title="Số lần đã tự rejoin">⟳ ${a.rejoin_count || 0}</span>
        <span class="ac-chip muted">${timeAgo(a.last_seen)}</span>
      </div>
      <div class="ac-foot">
        <label class="ac-auto" title="Bật/tắt tự động rejoin cho acc này">
          <input type="checkbox" ${a.auto_rejoin ? "checked" : ""}
                 onchange="toggleAuto(${a.id}, ${a.auto_rejoin ? 0 : 1})">
          <span>Tự động</span>
        </label>
        <div class="ac-btns">
          <button class="btn primary small" ${a.place_id ? "" : 'disabled title="Chưa có Place ID"'}
                  onclick="doRejoin(${a.id})">▶ Vào game</button>
          <button class="btn ghost small" title="Sửa acc" onclick='openAccountModal(${a.id})'>✎</button>
          <button class="btn danger small" title="Xoá acc" onclick="doDelete(${a.id})">🗑</button>
        </div>
      </div>
    </div>`;
  }).join("");
}
applyView();

/* ------------------------------------------------------------ nhat ky */
function renderEvents(events) {
  const box = $("#eventList");
  if (!events.length) {
    box.innerHTML = '<div class="empty small">Chưa có sự kiện nào.</div>';
    return;
  }
  box.innerHTML = events.map((e) => `
    <div class="event ${esc(e.type)}">
      <span class="dot"></span>
      <span class="msg">${esc(e.message)}</span>
      <span class="time">${shortClock(e.created_at)}</span>
    </div>`).join("");
}

/* ------------------------------------------------------------ modal tai khoan */
function openAccountModal(id) {
  $("#modalErr").textContent = "";
  const acc = id ? ACCOUNTS.find((a) => a.id === id) : null;
  $("#modalTitle").textContent = acc ? "Sửa tài khoản" : "Thêm tài khoản";
  $("#accId").value = acc ? acc.id : "";
  $("#accUsername").value = acc ? acc.username : "";
  $("#accDisplay").value = acc ? acc.display_name : "";
  $("#accPlace").value = acc ? acc.place_id : "";
  $("#accJob").value = acc ? acc.job_id : "";
  $("#accLink").value = acc ? (acc.join_link || "") : "";
  $("#accDevice").value = acc ? acc.device : "";
  $("#accNote").value = acc ? acc.note : "";
  $("#accAuto").checked = acc ? !!acc.auto_rejoin : true;
  $("#accountModal").classList.remove("hidden");
  setTimeout(() => $("#accUsername").focus(), 40);
}

function closeAccountModal() {
  $("#accountModal").classList.add("hidden");
}

/* Tách số / link game thành (place, job, link riêng) — giống menu Termux */
function parseGameLink(text) {
  const s = (text || "").trim();
  if (!s) return { place: "", job: "", link: "" };
  if (/^\d+$/.test(s)) return { place: s, job: "", link: "" };
  let place = "", job = "", link = "";
  let m = s.match(/placeId=(\d+)/);
  if (m) place = m[1];
  if (!place) { m = s.match(/\/games\/(\d+)/); if (m) place = m[1]; }
  m = s.match(/gameInstanceId=([\w-]+)/);
  if (m) job = m[1];
  if (s.includes("privateServerLinkId") || /^(https?:|roblox:)/.test(s)) link = s;
  return { place, job, link };
}

$("#accountForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("#modalErr").textContent = "";
  const id = $("#accId").value;
  // Place ID có thể dán LINK — tự tách; ô Link riêng cũng tự bộc place/job
  let placeRaw = $("#accPlace").value.trim();
  let jobRaw = $("#accJob").value.trim();
  let linkRaw = $("#accLink").value.trim();
  if (placeRaw && !/^\d+$/.test(placeRaw)) {
    const p = parseGameLink(placeRaw);
    placeRaw = p.place || placeRaw;
    jobRaw = jobRaw || p.job;
    linkRaw = linkRaw || p.link;
  }
  if (linkRaw) {
    const p = parseGameLink(linkRaw);
    if (!placeRaw) placeRaw = p.place;
    jobRaw = jobRaw || p.job;
  }
  const payload = {
    username: $("#accUsername").value.trim(),
    display_name: $("#accDisplay").value.trim(),
    place_id: placeRaw,
    job_id: jobRaw,
    join_link: linkRaw,
    device: $("#accDevice").value.trim(),
    note: $("#accNote").value.trim(),
    auto_rejoin: $("#accAuto").checked ? 1 : 0,
  };
  try {
    if (id) {
      await api(`/api/accounts/${id}`, { method: "PATCH", body: JSON.stringify(payload) });
    } else {
      await api("/api/accounts", { method: "POST", body: JSON.stringify(payload) });
    }
    closeAccountModal();
    refresh();
  } catch (err) {
    $("#modalErr").textContent = err.message;
  }
});

$("#btnAdd").addEventListener("click", () => openAccountModal());

/* ------------------------------------------------------------ hanh dong */
async function doRejoin(id) {
  const acc = ACCOUNTS.find((a) => a.id === id);
  if (!acc) return;
  if (!confirm(`Gửi lệnh rejoin cho "${acc.username}"?`)) return;
  try {
    const res = await api(`/api/accounts/${id}/rejoin`, { method: "POST" });
    $("#rejoinMsg").textContent = res.warning ||
      `Lệnh rejoin cho "${acc.username}" đã được gửi tới agent.`;
    $("#rejoinDeeplink").href = res.deeplink || "#";
    $("#rejoinDeeplink").style.display = res.deeplink ? "" : "none";
    $("#rejoinWeb").href = res.url || "#";
    $("#rejoinWeb").style.display = res.url ? "" : "none";
    $("#rejoinModal").classList.remove("hidden");
    refresh();
  } catch (err) {
    alert("Lỗi: " + err.message);
  }
}

async function doDelete(id) {
  const acc = ACCOUNTS.find((a) => a.id === id);
  if (!acc) return;
  if (!confirm(`Xoá tài khoản "${acc.username}" khỏi danh sách?`)) return;
  try {
    await api(`/api/accounts/${id}`, { method: "DELETE" });
    refresh();
  } catch (err) {
    alert("Lỗi: " + err.message);
  }
}

$("#btnSaveNotify").addEventListener("click", saveNotify);

$("#btnTestNotify").addEventListener("click", async () => {
  const btn = $("#btnTestNotify");
  const msg = $("#notifyMsg");
  msg.textContent = "đang gửi…";
  btn.disabled = true;
  try {
    const res = await api("/api/notify/test", {
      method: "POST",
      body: JSON.stringify({ webhook: $("#setWebhook").value.trim() }),
    });
    msg.textContent = res.ok
      ? "✓ đã gửi — kiểm tra kênh Discord"
      : "✕ " + (res.detail || "gửi thất bại");
  } catch (err) {
    msg.textContent = "✕ " + err.message;
  } finally {
    btn.disabled = false;
    setTimeout(() => { msg.textContent = ""; }, 6000);
  }
});

$("#btnRejoinAll").addEventListener("click", async () => {
  if (!confirm("Rejoin tất cả tài khoản đang rớt mạng?")) return;
  try {
    const res = await api("/api/rejoin-all", { method: "POST" });
    alert(`Đã gửi lệnh rejoin cho ${res.count} tài khoản.`);
    refresh();
  } catch (err) {
    alert("Lỗi: " + err.message);
  }
});

/* ------------------------------------------------------------ khoi dong */
refresh();
loadUsers();
POLL_TIMER = setInterval(refresh, 4000);

// Dong modal bang phim ESC
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    closeAccountModal();
    $("#rejoinModal").classList.add("hidden");
  }
});
