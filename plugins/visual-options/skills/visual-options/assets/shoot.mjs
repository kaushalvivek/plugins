// Screenshots of one option, or of the whole gallery, with a report of overflow and errors.
//
//   node shoot.mjs <standalone.html> <out-prefix>        desk, desk-end, dark, mobile
//   node shoot.mjs --gallery <gallery.html> <out-prefix>  1440 light, 1440 dark, 390
//
// Needs Node 20+ and the playwright package. Uses Playwright's Chromium, else an older
// Playwright build or an installed Chrome or Edge. BROWSER_PATH names another one.
import { chromium } from "playwright";
import { existsSync, readdirSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

function cachedBuilds() {
  const cache = process.env.PLAYWRIGHT_BROWSERS_PATH
    || (process.platform === "darwin" ? join(homedir(), "Library/Caches/ms-playwright")
      : process.platform === "win32" ? join(process.env.LOCALAPPDATA || "", "ms-playwright")
        : join(homedir(), ".cache/ms-playwright"));
  if (!existsSync(cache)) return [];
  const names = ["chrome-headless-shell", "chrome-headless-shell.exe", "headless_shell"];
  return readdirSync(cache)
    .filter((dir) => dir.startsWith("chromium_headless_shell-"))
    .sort((a, b) => Number(b.split("-")[1]) - Number(a.split("-")[1]))
    .flatMap((dir) => readdirSync(join(cache, dir))
      .map((sub) => join(cache, dir, sub))
      .filter((path) => statSync(path).isDirectory())
      .flatMap((path) => names.map((name) => join(path, name))))
    .filter((path) => existsSync(path));
}

async function launch() {
  const tries = process.env.BROWSER_PATH
    ? [{ executablePath: process.env.BROWSER_PATH }]
    : [{}, ...cachedBuilds().map((executablePath) => ({ executablePath })), { channel: "chrome" }, { channel: "msedge" }];
  let first;
  for (const options of tries) {
    try { return await chromium.launch(options); } catch (error) { first ??= error; }
  }
  // Report the first try, Playwright's own Chromium. The later ones only say that
  // another browser is not there either.
  const library = process.platform === "linux"
    && /loading shared libraries|shared object file|missing dependencies/i.test(first.message);
  const advice = library
    ? "A system library is missing. Run: npx playwright install-deps chromium (needs sudo)"
    : /Executable doesn't exist/i.test(first.message) ? "Run: npx playwright install chromium" : "The reason:";
  throw new Error(`No browser started. ${advice}\n${first.message}`);
}

const args = process.argv.slice(2);
const gallery = args[0] === "--gallery";
if (gallery) args.shift();
const [htmlPath, outPrefix, waitMs = "6000"] = args;
if (!htmlPath || !outPrefix) {
  console.error("usage: node shoot.mjs [--gallery] <file.html> <out-prefix>");
  process.exit(2);
}
const shots = gallery
  ? [["light", 1440, 900, "light", "reduce"], ["dark", 1440, 900, "dark", "reduce"], ["mobile", 390, 844, "light", "reduce"]]
  : [["desk", 1280, 900, "light", "no-preference"], ["desk-end", 1280, 900, "light", "reduce"], ["dark", 1280, 900, "dark", "reduce"], ["mobile", 390, 844, "light", "reduce"]];

const browser = await launch();
for (const [name, width, height, colorScheme, reducedMotion] of shots) {
  const page = await browser.newPage({ viewport: { width, height }, colorScheme, reducedMotion });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await page.goto(pathToFileURL(resolve(htmlPath)).href);
  await page.waitForTimeout(name === "desk" ? Number(waitMs) / 2 : 1200);
  let mounted = "";
  if (gallery) {
    // Each option mounts when it scrolls into view.
    for (const stage of await page.$$(".opt-mount")) {
      await stage.scrollIntoViewIfNeeded();
      await page.evaluate((node) => node.scrollIntoView({ block: "center" }), stage);
      await page.waitForTimeout(700);
    }
    await page.evaluate(() => scrollTo(0, 0));
    mounted = await page.evaluate(() => {
      const all = [...document.querySelectorAll(".opt-mount")];
      return ` mounted ${all.filter((n) => !n.querySelector(".opt-loading")).length} of ${all.length}`;
    });
  }
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  // A whole gallery is very tall and can take longer than the default 30 seconds.
  await page.screenshot({ path: `${outPrefix}-${name}.png`, fullPage: true, timeout: 180000 });
  console.log(`${name} overflow ${overflow}${mounted} errors ${JSON.stringify(errors)}`);
  await page.close();
}
await browser.close();
