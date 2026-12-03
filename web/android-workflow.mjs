// Run with one booted Android emulator. Tests the installed APK and its OS file picker.
import { chromium, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { readdirSync, mkdirSync, writeFileSync, readFileSync } from "node:fs";
import { setTimeout as pause } from "node:timers/promises";
import { join } from "node:path";
import assert from "node:assert/strict";

const pkg = "org.scribe.viewer";
const output = "android-workflow-evidence";
mkdirSync(output, {recursive:true});
const adb = (...args) => execFileSync("adb", args, {encoding:"utf8",timeout:30000}).trim();
const capture = name => writeFileSync(join(output,name+".png"), execFileSync("adb", ["exec-out","screencap","-p"]));
const root = "app/src-tauri/gen/android/app/build/outputs/apk";
const candidates = readdirSync(root, {recursive:true}).filter(p => p.endsWith(".apk") && p.includes("debug"));
const apk = candidates.find(p => p.toLowerCase().replaceAll("-","_").includes("x86_64")) ||
  candidates.find(p => p.includes("universal"));
assert(apk, "Missing x86_64 debug APK: "+candidates);
adb("install","-r",join(root,apk));
adb("shell","input","keyevent","KEYCODE_WAKEUP");
adb("shell","wm","dismiss-keyguard");
const launch = () => adb("shell","monkey","-p",pkg,"-c","android.intent.category.LAUNCHER","1");

async function webview() {
  for (let i=0;i<80;i++) {
    const socket = adb("shell","cat","/proc/net/unix").match(/@(webview_devtools_remote_\d+)/g)?.find(s => s.endsWith("_"+adb("shell","pidof",pkg)));
    if (socket) {
      adb("forward","tcp:9223","localabstract:"+socket.slice(1));
      try {
        const response = await fetch("http://127.0.0.1:9223/json/version");
        const info = await response.json();
        const browser = await chromium.connectOverCDP(info.webSocketDebuggerUrl.replace(/ws:\/\/[^/]+/, "ws://127.0.0.1:9223"));
        const page = browser.contexts()[0]?.pages()[0];
        if (page) { await expect(page.locator("#phone:not([inert])")).toBeVisible({timeout:30000}); return page; }
      } catch (e) { if (i===79) throw e; }
    }
    await pause(500);
  }
  throw Error("No debuggable SCRIBE WebView");
}
async function nativeTap(match) {
  for(let i=0;i<24;i++) {
    try {
      adb("shell","uiautomator","dump","/sdcard/window.xml");
      const xml = adb("shell","cat","/sdcard/window.xml");
      writeFileSync(join(output,"last-window.xml"),xml);
      const node = (xml.match(/<node\b[^>]*>/g)||[]).find(n => match.test(n));
      const box = node?.match(/bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/);
      if (box) {
        adb("shell","input","tap",String((+box[1]+ +box[3])>>1),String((+box[2]+ +box[4])>>1)); return;
      }
    } catch { /* DocumentsUI can still be transitioning. */ }
    await pause(350);
  }
  throw Error("Android picker control missing: "+match);
}

try {
  launch();
  let p = await webview();
  await p.locator("#newdoc").click();
  await p.locator("#choose-tool").click();
  await p.locator('[data-tool="text"]').click();
  await p.locator("#viewport svg").click({position:{x:55,y:48}});
  await p.locator("#object-text").fill("Field station 73");
  await p.getByRole("button",{name:"Apply",exact:true}).click();
  await p.locator('#destinations [data-go="Objects"]').click();
  await p.getByRole("button",{name:"Text · Field station 73"}).click();
  await expect(p.locator("#selection-name")).toHaveText("Text · Field station 73");
  capture("edit");
  await p.locator("#save").click();
  // Save in Downloads so the file can also be independently verified outside SCRIBE.
  await nativeTap(/content-desc="(?:Show roots|Open navigation drawer)"/i);
  await nativeTap(/text="Downloads"/);
  capture("android-save-picker");
  await nativeTap(/resource-id="[^"]*:id\/button1"|text="SAVE"/i);
  await expect(p.locator("#file-status")).toContainText("Saved drawing.sbrd",{timeout:20000});
  const saved = execFileSync("adb",["exec-out","cat","/sdcard/Download/drawing.sbrd"]);
  assert.equal(saved.subarray(0,8).toString("hex"),"89534352420d0a1a");
  writeFileSync(join(output,"drawing.sbrd"), saved);
  await p.locator("#save").click();
  await nativeTap(/class="android.widget.EditText"/);
  adb("shell","input","keyevent","KEYCODE_BACK");
  // A visible keyboard can consume Back first.
  await pause(400);
  if (!(await p.locator("#file-status").innerText()).includes("cancelled")) adb("shell","input","keyevent","KEYCODE_BACK");
  await expect(p.locator("#file-status")).toContainText("cancelled");
  adb("shell","am","force-stop",pkg);
  launch();
  p = await webview();
  await p.locator("#phone-open").click();
  await nativeTap(/text="drawing.sbrd"/);
  await expect(p.locator("#phone-doc")).toHaveText("drawing.sbrd",{timeout:15000});
  await p.locator('#destinations [data-go="Objects"]').click();
  await expect(p.getByRole("button",{name:"Text · Field station 73"})).toBeVisible();
  capture("objects-after-relaunch");
  await p.locator('#destinations [data-go="Send"]').click();
  await p.locator("#fm-call").fill("TEST");
  await p.locator("#fm-send").click();
  await expect(p.locator("#send-feedback")).toContainText("On the air");
  await p.locator('#destinations [data-go="Receive"]').click();
  await expect(p.locator("#receive-call")).toHaveValue("TEST");
  adb("shell","pm","grant",pkg,"android.permission.RECORD_AUDIO");
  adb("shell","pm","grant",pkg,"android.permission.POST_NOTIFICATIONS");
  await p.locator("#fm-listen").click();
  await expect(p.locator("#fm-listen")).toHaveText("Stop listening",{timeout:10000});
  capture("receive");
  await p.locator("#fm-listen").click();
  assert.deepEqual(execFileSync("adb",["exec-out","cat","/sdcard/Download/drawing.sbrd"]), readFileSync(join(output,"drawing.sbrd")));
  console.log("Verified create, select, Android save/cancel, cold reopen, send and listen.");
} catch (e) {
  capture("failure");
  writeFileSync(join(output,"logcat.txt"), adb("logcat","-d","-t","400"));
  throw e;
}
