// An isolated FastAPI server and three Chromium sessions per worksheet layout.
const assert = require("node:assert/strict");
const { randomBytes } = require("node:crypto");
const fs = require("node:fs");
const net = require("node:net");
const os = require("node:os");
const path = require("node:path");
const { spawn } = require("node:child_process");
const { setTimeout: delay } = require("node:timers/promises");
const { performance } = require("node:perf_hooks");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "../..");
let phase = "準備瀏覽器與本機服務";

async function freePort() {
  const server = net.createServer();
  await new Promise((resolve, reject) => server.once("error", reject).listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  await new Promise((resolve) => server.close(resolve));
  return port;
}

async function waitForServer(base, processHandle) {
  for (let attempt = 0; attempt < 100; attempt++) {
    if (processHandle.exitCode !== null || processHandle.signalCode) throw Error("server stopped");
    try {
      if ((await fetch(base, { signal: AbortSignal.timeout(1000) })).ok) return;
    } catch {
      // Uvicorn may still be importing the application.
    }
    await delay(200);
  }
  throw Error("server unavailable");
}

function button(page, name) {
  return page.getByRole("button", { name, exact: true });
}

async function waitStage(pages, value) {
  await Promise.all(pages.map((page) =>
    page.locator("#stage").filter({ hasText: value }).waitFor({ timeout: 3000 })
  ));
}

async function sendAnswer(page, id, answer) {
  await page.getByLabel(`第 ${id} 題答案`, { exact: true }).fill(answer);
  await button(page, `送出第 ${id} 題`).click();
  await page.locator("#answers .receipt").filter({ hasText: answer.trim() }).waitFor();
}

async function readGrid(teacher) {
  const table = teacher.getByRole("table", { name: "原學習單內容" });
  await table.waitFor();
  return table.locator("tbody tr").evaluateAll((rows) =>
    rows.map((row) => Array.from(row.cells, (cell) => cell.textContent).slice(1))
  );
}

async function runLayout(browser, base, teacherKey, sample) {
  phase = sample.layout + "：匯入及登入";
  const contexts = await Promise.all([0, 1, 2].map(() => browser.newContext()));
  try {
    const pages = await Promise.all(contexts.map((context) => context.newPage()));
    const [teacher, a, b] = pages;
    for (const page of pages) page.setDefaultTimeout(6000);
    await Promise.all(pages.map((page) => page.goto(base)));
    await teacher.getByRole("link", { name: "老師控台" }).click();
    await Promise.all([a, b].map((page) => page.getByRole("link", { name: "學生作答" }).click()));
    await teacher.getByLabel("老師金鑰").fill(teacherKey);
    await button(teacher, "登入控台").click();
    await button(teacher, "建立活動").click();
    await teacher.getByLabel("活動名稱").fill("課堂驗收");
    await teacher.getByLabel("學習單來源").selectOption("demo-" + sample.layout);
    await teacher.getByLabel("組別名稱").fill("甲組\n乙組");
    await button(teacher, "匯入並建立活動").click();
    for (const [student, name] of [[a, "甲組"], [b, "乙組"]]) {
      const row = teacher.locator("#roster tr").filter({ has: teacher.getByText(name, { exact: true }) });
      const code = await row.getByRole("cell").last().innerText();
      await student.getByLabel("組別登入碼").fill(code.trim());
      await button(student, "加入活動").click();
    }
    await waitStage(pages, "待開始");
    phase = sample.layout + "：三方同步與練習中隔離";
    const startTime = performance.now();
    await button(teacher, "開始搶答").click();
    await waitStage(pages, "搶答中");
    const openedMs = Math.round(performance.now() - startTime);
    assert.ok(openedMs <= 3000);
    await b.reload();
    await waitStage([b], "搶答中");
    const [q1, q2] = sample.ids;
    const answerA = "=1+2";
    const loser = "同題較晚送出的答案";
    const answerB = "  第二題的答案  ";
    await sendAnswer(a, q1, answerA);
    await teacher.locator("#submissions").getByText(answerA, { exact: true }).waitFor({ timeout: 3000 });
    // Let B complete a fresh ordinary state request after A's submission.
    const polled = await b.waitForResponse((r) => /\/api\/activities\/\d+$/.test(r.url()) && r.request().method() === "GET");
    const visible = await polled.json();
    assert.deepEqual(Object.keys(visible).sort(), ["id", "mine", "questions", "stage", "team", "title", "winners"]);
    assert.deepEqual(visible.mine, []);
    assert.deepEqual(visible.winners, []);
    assert.ok(!JSON.stringify(visible).includes(answerA) && !JSON.stringify(visible).includes("甲組"));
    const bPage = await b.locator("body").innerText();
    assert.ok(!bPage.includes(answerA) && !bPage.includes("甲組"));
    await sendAnswer(b, q1, loser);
    await sendAnswer(b, q2, answerB);
    await teacher.locator("#submissions").getByText(answerB.trim(), { exact: true }).waitFor({ timeout: 3000 });
    assert.equal(await teacher.locator("#submissions tbody tr").count(), 3);

    phase = sample.layout + "：結束與逐題得勝";
    await button(teacher, "結束搶答").click();
    const endTime = performance.now();
    await button(teacher, "確認結束").click();
    await waitStage(pages, "已結束");
    const closedMs = Math.round(performance.now() - endTime);
    assert.ok(closedMs <= 3000);
    for (const page of pages) {
      const results = page.locator("#winners");
      await results.getByText(answerA, { exact: true }).waitFor();
      await results.getByText(answerB.trim(), { exact: true }).waitFor();
      const firstRow = results.locator("tr").filter({ hasText: answerA });
      assert.ok((await firstRow.innerText()).includes("甲組"));
      const secondRow = results.locator("tr").filter({ hasText: answerB.trim() });
      assert.ok((await secondRow.innerText()).includes("乙組"));
      assert.ok(!(await results.innerText()).includes(loser));
    }
    phase = sample.layout + "：回填格位與重試";
    await button(teacher, "預覽原學習單").click();
    const expected = await readGrid(teacher);
    assert.equal(expected[sample.rows[0]][sample.col], "");
    assert.equal(expected[sample.rows[1]][sample.col], "");
    expected[sample.rows[0]][sample.col] = answerA;
    expected[sample.rows[1]][sample.col] = answerB;
    for (const written of [2, 0]) {
      await button(teacher, "寫回得勝答案").click();
      const exported = teacher.waitForResponse((r) => r.url().endsWith("/export"));
      await button(teacher, "確認寫回").click();
      assert.deepEqual(await (await exported).json(), { written, unchanged: 2 - written });
      await teacher.getByText(/回填完成/).waitFor();
      await button(teacher, "預覽原學習單").click();
      assert.deepEqual(await readGrid(teacher), expected);
    }
    console.log(`PASS ${sample.layout} | 3 sessions | open ${openedMs} ms | close ${closedMs} ms | ${sample.targets} | checked entire grid twice`);
  } finally {
    await Promise.all(contexts.map((context) => context.close()));
  }
}

async function main() {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "classroom-browser-"));
  const port = await freePort();
  const base = `http://127.0.0.1:${port}/`;
  const teacherKey = randomBytes(24).toString("hex");
  const python = process.env.CLASSROOM_TEST_PYTHON || path.join(root, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  let browser;
  const server = spawn(python, ["run.py", "--port", String(port)], {
    cwd: root, stdio: "ignore", windowsHide: true,
    env: { ...process.env, CLASSROOM_DATA_DIR: path.join(directory, "data"),
      CLASSROOM_SECRETS_DIR: path.join(directory, "secrets"), CLASSROOM_TEACHER_KEY: teacherKey },
  });
  const stopped = new Promise((resolve) => server.once("close", resolve));
  try {
    await Promise.race([waitForServer(base, server), new Promise((_, reject) => server.once("error", reject))]);
    phase = "啟動 Chromium 瀏覽器";
    browser = await chromium.launch({ headless: true, executablePath: process.env.CLASSROOM_TEST_BROWSER || undefined });
    console.log(`Chromium ${browser.version()}`);
    await runLayout(browser, base, teacherKey, { layout: "basic", ids: ["1", "2"], rows: [4, 6], col: 6, targets: "G5,G7" });
    await runLayout(browser, base, teacherKey, { layout: "shifted", ids: ["A", "B"], rows: [6, 9], col: 1, targets: "B7,B10" });
  } finally {
    if (browser) await browser.close();
    server.kill();
    await stopped;
    fs.rmSync(directory, { recursive: true, force: true });
  }
}

main().catch((error) => {
  // Locator call logs can include input values. Keep the output safe for an evidence log.
  console.error(`FAIL ${phase} (${error.name})`);
  process.exitCode = 1;
});
