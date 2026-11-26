"use strict";
const role = document.body.dataset.role;
const $ = id => document.getElementById(id);
const storeKey = "classroom-session-" + role;
const stages = {ready:"待開始", open:"搶答中", closed:"已結束"};
let session = null;
let current = null;
let generation = 0;
let refreshNumber = 0;
let polling = false;
let running = true;
let needPreview = false;
let lastPaint = "";

function message(text = "", error = false, kind = "") {
    const box = $("message");
    box.textContent = text;
    box.hidden = !text;
    box.classList.toggle("error", error);
    box.dataset.kind = kind;
}
function el(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = String(text);
    return node;
}
function save() { sessionStorage.setItem(storeKey, JSON.stringify(session)); }
function showLogin() {
    $("login").hidden = false;
    $("logout").hidden = true;
    $(role === "teacher" ? "dashboard" : "studentView").hidden = true;
}
function forget() {
    generation++;
    refreshNumber++;
    session = null;
    current = null;
    sessionStorage.removeItem(storeKey);
    // Reload clears any teacher-only state, saved text fields and pending prompts.
    window.location.replace("/" + role);
}
async function request(path, {method="GET", body, key=session?.key, timeout=20000} = {}) {
    const abort = new AbortController();
    const timer = setTimeout(() => abort.abort(), timeout);
    const headers = {};
    if (key) headers.Authorization = "Bearer " + key;
    if (body !== undefined) headers["Content-Type"] = "application/json";
    try {
        const res = await fetch(path, {method, headers, cache:"no-store", signal:abort.signal,
            body:body === undefined ? undefined : JSON.stringify(body)});
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
            const msg = typeof data.detail === "string" ? data.detail : "請檢查輸入內容後再試。";
            const err = new Error(msg);
            err.status = res.status;
            throw err;
        }
        return data;
    } catch (err) {
        if (err.name === "AbortError") throw new Error("連線逾時，請重新確認伺服器狀態。");
        if (err instanceof TypeError) throw new Error("無法連線至課堂伺服器，請確認本機服務已啟動。");
        throw err;
    } finally { clearTimeout(timer); }
}
async function action(button, fn) {
    if (button.disabled) return;
    button.disabled = true;
    try { await fn(); }
    catch (err) { message(err.message, true); }
    finally { button.disabled = false; }
}
function makeTable(target, headers, rows, description, empty) {
    const host = $(target);
    host.replaceChildren();
    if (!rows.length) {
        const note = el("p",empty);
        note.className = "empty";
        host.append(note);
        return;
    }
    const table = el("table");
    table.setAttribute("aria-label",description);
    const hRow = table.createTHead().insertRow();
    headers.forEach(text => { const th = el("th",text); th.scope = "col"; hRow.append(th); });
    const tb = table.createTBody();
    rows.forEach(values => {
        const row = tb.insertRow();
        values.forEach(value => {
            const td = row.insertCell();
            if (value instanceof Node) td.append(value);
            else td.textContent = value == null ? "" : String(value);
        });
    });
    host.append(table);
}
function resultTable(state) {
    const won = new Map(state.winners.map(w => [w.question_id,w]));
    const rows = state.questions.map(q => {
        const win = won.get(q.id);
        return ["第 " + q.id + " 題",win ? win.team : "無得勝組",win ? win.answer : "—"];
    });
    makeTable("winners", ["題目","得勝組","得勝答案"], rows, "逐題搶答結果", "尚無題目");
}
function stageBadge(stage) {
    const b = $("stage");
    b.textContent = stages[stage] || stage;
    b.className = "badge " + stage;
}
function resetDetail() {
    current = null;
    lastPaint = "";
    needPreview = false;
    generation++;
    refreshNumber++;
    if (role === "teacher") {
        ["activityDetail","sheetPreview","exportConfirm","endConfirm"].forEach(id => $(id).hidden = true);
        $("grid").replaceChildren();
    } else { $("answers").replaceChildren(); }
}
function activityPath(id=session?.activityId) { return "/api/activities/" + encodeURIComponent(id); }
function paint(state) {
    if (state.id !== session?.activityId) return;
    current = state;
    const sig = JSON.stringify(state);
    if (sig === lastPaint) return;
    lastPaint = sig;
    $("activityTitle").textContent = state.title;
    stageBadge(state.stage);
    $("resultsPanel").hidden = state.stage !== "closed";
    if (state.stage === "closed") resultTable(state);
    if (role === "teacher") renderTeacher(state);
    else renderStudent(state);
}
async function refresh() {
    if (!session?.activityId) return;
    const n = ++refreshNumber;
    const gen = generation;
    try {
        const state = await request(activityPath());
        if (gen !== generation || n !== refreshNumber) return;
        paint(state);
        if ($("message").dataset.kind === "sync") message();
    } catch (err) {
        if (gen === generation && n === refreshNumber) {
            if (err.status === 401) {
                sessionStorage.removeItem(storeKey);
                session = null;
                resetDetail();
                showLogin();
            }
            message(err.message,true,"sync");
        }
    }
}
async function poll() {
    if (!session?.activityId || polling || !running || document.hidden) return;
    polling = true;
    try { await refresh(); } finally { polling = false; }
}
async function listActivities() {
    const gen = generation;
    const list = (await request("/api/activities")).activities;
    if (gen !== generation) return;
    const sel = $("activities");
    sel.replaceChildren(new Option("選擇活動",""));
    list.forEach(a => sel.add(new Option(a.title + " · " + (stages[a.stage] || a.stage) + " · " + a.question_count + " 題",String(a.id))));
    $("listNote").textContent = list.length ? "" : "尚無活動，請先建立活動。";
    const selected = list.some(a => a.id === session.activityId) ? session.activityId : list[0]?.id;
    if (selected !== session.activityId) resetDetail();
    session.activityId = selected || null;
    save();
    sel.value = selected ? String(selected) : "";
    await refresh();
}
async function signedIn() {
    $("login").hidden = true;
    $("logout").hidden = false;
    $(role === "teacher" ? "dashboard" : "studentView").hidden = false;
    if (role === "teacher") await listActivities(); else await refresh();
}
function renderTeacher(s) {
    $("activityDetail").hidden = false;
    $("sheetInfo").textContent = (s.source === "google" ? "Google Sheets" : "本機練習表") + " · " + s.sheet_title + " · " + s.questions.length + " 題";
    $("start").hidden = s.stage !== "ready";
    $("end").hidden = s.stage !== "open";
    if (s.stage !== "open") $("endConfirm").hidden = true;
    makeTable("roster",["組別","登入碼"],s.teams.map(t => [t.name,el("code",t.code)]),"組別與登入碼","尚無組別");
    const orders = new Map();
    const submissions = [...s.submissions].sort((a,b) => a.sequence - b.sequence).map(x => {
        const rank = (orders.get(x.question_id) || 0) + 1;
        orders.set(x.question_id,rank);
        return ["第 " + x.question_id + " 題",x.team,x.answer,rank];
    });
    makeTable("submissions",["題目","組別","答案","該題順位"],submissions,"各組作答紀錄","尚未收到作答。");
    const option = Array.from($("activities").options).find(o => o.value === String(s.id));
    if (option) option.textContent = s.title + " · " + stages[s.stage] + " · " + s.questions.length + " 題";
}
function sheetColumn(index) {
    let n = index + 1, name = "";
    while (n) { n--; name = String.fromCharCode(65 + n % 26) + name; n = Math.floor(n / 26); }
    return name;
}
async function preview() {
    const gen = generation;
    const data = await request(activityPath() + "/worksheet",{timeout:45000});
    if (gen !== generation) return;
    const width = data.grid.reduce((n,row) => Math.max(n,row.length),0);
    makeTable("grid", ["列",...Array.from({length:width},(_,i) => sheetColumn(i))],
        data.grid.map((row,i) => [i+1,...Array.from({length:width},(_,j) => row[j] ?? "")]),"原學習單內容","工作表目前空白。");
    $("previewTitle").textContent = data.title + " · 原表內容";
    $("sheetPreview").hidden = false;
    needPreview = false;
}
function teacherBindings() {
    const create = $("createPanel");
    $("newActivity").onclick = () => { create.hidden = false; $("title").focus(); };
    $("cancelCreate").onclick = () => { create.hidden = true; $("newActivity").focus(); };
    const sourceChanged = () => {
        const isGoogle = $("source").value === "google";
        $("reference").required = isGoogle;
        $("urlField").hidden = !isGoogle;
    };
    $("source").onchange = sourceChanged;
    sourceChanged();
    $("createForm").onsubmit = ev => {
        ev.preventDefault();
        action(ev.submitter, async () => {
            const source = $("source").value;
            const teams = $("teams").value.split(/\r?\n/).map(t => t.trim()).filter(Boolean);
            if (!teams.length || teams.length !== new Set(teams).size) throw new Error("請輸入組別名稱，每行一組且不可重複。");
            const state = await request("/api/activities",{method:"POST", timeout:60000,body:{
                title:$("title").value.trim(),source:source === "google" ? "google" : "demo",
                reference:source === "google" ? $("reference").value.trim() : (source === "demo-basic" ? "basic":"shifted"),team_names:teams
            }});
            resetDetail();
            session.activityId = state.id; save();
            paint(state);
            create.hidden = true;
            message("成功匯入 " + state.questions.length + " 題，請將登入碼分別交給各組。");
            await listActivities();
        });
    };
    $("activities").onchange = () => {
        resetDetail(); message();
        session.activityId = Number($("activities").value) || null; save(); refresh();
    };
    const change = async (step,btn) => action(btn, async () => {
        const gen = generation;
        const state = await request(activityPath() + "/" + step,{method:"POST"});
        if (gen !== generation) return;
        refreshNumber++;
        paint(state);
        message(step === "start" ? "已開始搶答。" : "已結束搶答，學生可查看結果。");
    });
    $("start").onclick = () => change("start",$("start"));
    $("end").onclick = () => { $("endConfirm").hidden = false; $("endYes").focus(); };
    $("endNo").onclick = () => { $("endConfirm").hidden = true; $("end").focus(); };
    $("endYes").onclick = () => change("end",$("endYes"));
    $("preview").onclick = () => action($("preview"), async () => { await preview(); message("已重新讀取原學習單。"); });
    $("export").onclick = () => {
        if (needPreview) { message("請先按「預覽原學習單」核對實際資料，再重新寫回。",true); return; }
        $("exportConfirm").hidden = false; $("exportYes").focus();
    };
    $("exportNo").onclick = () => { $("exportConfirm").hidden = true; $("export").focus(); };
    $("exportYes").onclick = () => action($("exportYes"), async () => {
        const gen = generation;
        $("exportConfirm").hidden = true;
        try {
            const r = await request(activityPath() + "/export",{method:"POST",timeout:60000});
            if (gen !== generation) return;
            $("sheetPreview").hidden = true;
            message("回填完成，寫入 " + r.written + " 格，已有相同答案 " + r.unchanged + " 格。點選「預覽原學習單」可核對。");
        } catch (err) {
            if (gen !== generation) return;
            needPreview = true;
            throw new Error(err.message + " 請先重新預覽原學習單，再決定是否重試。");
        }
    });
}
function answerRow(id) {
    const item = el("div");
    item.className = "question";
    const head = el("span","第 " + id + " 題"); head.className = "qtitle";
    const detail = el("div");
    item.append(head,detail);
    return item;
}
function formFor(id) {
    const form = el("form"); form.className = "qform";
    const input = el("textarea"); input.required = true; input.rows = 1; input.autocomplete = "off";
    const label = el("label","第 " + id + " 題答案"); label.className = "visually-hidden";
    input.id = "ans-" + encodeURIComponent(id); label.htmlFor = input.id;
    input.placeholder = "輸入本組答案";
    const button = el("button","送出第 " + id + " 題"); button.className = "primary"; button.type = "submit";
    form.append(label,input,button);
    form.onsubmit = ev => {
        ev.preventDefault();
        action(button,async () => {
            const answer = input.value;
            if (!answer.trim()) { input.focus(); throw new Error("請先輸入答案。"); }
            const gen = generation;
            const receipt = await request(activityPath() + "/answers",{method:"POST",body:{question_id:id,answer}});
            if (gen !== generation) return;
            message("本組已送出第 " + receipt.question_id + " 題。");
            await refresh();
        });
    };
    return form;
}
function renderStudent(s) {
    $("teamInfo").textContent = s.team + " · 共 " + s.questions.length + " 題";
    $("stageHint").textContent = {ready:"等待老師開始搶答，畫面會自動更新。",open:"每組每題可送出一次。送出後會顯示本組收據。",closed:"搶答已結束，可在下方查看逐題得勝結果。"}[s.stage];
    const answers = $("answers");
    const existing = new Map(Array.from(answers.children,row => [row.dataset.qid,row]));
    const mine = new Map(s.mine.map(a => [a.question_id,a.answer]));
    for (const q of s.questions) {
        let row = existing.get(q.id);
        if (!row) { row = answerRow(q.id); row.dataset.qid = q.id; answers.append(row); }
        const cell = row.lastElementChild;
        if (mine.has(q.id)) {
            const receipt = el("p"); receipt.className = "receipt";
            receipt.append(el("b","本組已送出"),document.createTextNode(mine.get(q.id)));
            cell.replaceChildren(receipt);
        } else if (s.stage === "open") {
            if (!cell.firstElementChild?.matches("form")) cell.replaceChildren(formFor(q.id));
        } else {
            cell.replaceChildren(el("span",s.stage === "closed" ? "本組未作答" : "待開放"));
        }
        existing.delete(q.id);
    }
    existing.forEach(row => row.remove());
}
$("loginForm").onsubmit = ev => {
    ev.preventDefault();
    action(ev.submitter,async () => {
        const key = $("credential").value.trim();
        const teacher = role === "teacher";
        const r = await request(teacher ? "/api/teacher/login" : "/api/student/join",
            {method:"POST", body:teacher ? {key} : {code:key},key:null});
        session = {key,activityId:teacher ? null : r.activity_id}; save();
        $("credential").value = "";
        message();
        await signedIn();
    });
};
$("logout").onclick = forget;
if (role === "teacher") teacherBindings();
try { session = JSON.parse(sessionStorage.getItem(storeKey)); } catch { sessionStorage.removeItem(storeKey); }
if (session?.key) signedIn().catch(err => { session = null; sessionStorage.removeItem(storeKey); showLogin(); message(err.message,true); });
setInterval(poll,1000);
document.addEventListener("visibilitychange",() => { if (!document.hidden) poll(); });
window.addEventListener("pagehide",() => { running = false; });
window.addEventListener("pageshow",() => { running = true; poll(); });
