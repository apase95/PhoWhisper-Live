// Run with desktop Chrome installed, the local Live server and static app running.
// Output may include private transcript text in PNGs: keep it out of Git.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright-core');

async function main() {
  const [audio, seconds, output] = process.argv.slice(2);
  if (!audio || !output || !Number.isFinite(+seconds) || +seconds <= 0) throw Error('Usage: node real-e2e.cjs <mic.wav> <PCM seconds before Stop> <private output directory>');
  fs.mkdirSync(output, {recursive:true,mode:0o700});
  const ui = process.env.LIVE_UI_URL || 'http://127.0.0.1:3000';
  const browser = await chromium.launch({executablePath:process.env.CHROME_BIN || '/usr/bin/google-chrome',args:['--use-fake-device-for-media-stream',`--use-file-for-fake-audio-capture=${path.resolve(audio)}`]});
  try {
    const viewport = process.env.LIVE_E2E_MOBILE === "1" ? {width:390,height:844} : {width:1536,height:1024};
    const context = await browser.newContext({permissions:['microphone'], viewport});
    await context.addInitScript(() => {
      window.e2e = {pcm:0, firstPcm:null, partial:null, final:null, stop:null, completed:null};
      const NativeSocket = window.WebSocket;
      window.WebSocket = class extends NativeSocket {
        constructor(...args){ super(...args); window.e2eSocket = this; }
        send(data) {
          if (data instanceof ArrayBuffer) { window.e2e.firstPcm ??= performance.now(); window.e2e.pcm += data.byteLength; }
          else if (typeof data === 'string' && JSON.parse(data).type === 'stop') window.e2e.stop = performance.now();
          return super.send(data);
        }
      };
      new MutationObserver(() => {
        if (document.querySelector('[data-kind=partial]')) window.e2e.partial ??= performance.now();
        if (document.querySelector('[data-kind=final]')) window.e2e.final ??= performance.now();
        if (document.querySelector('[role=status]')?.textContent === 'Completed') window.e2e.completed ??= performance.now();
      }).observe(document,{subtree:true,childList:true,characterData:true});
    });
    const page = await context.newPage();
    const image = name => page.screenshot({path:path.join(output,name),animations:"disabled",fullPage:true});
    await page.goto(ui);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'Page must not overflow horizontally');
    await page.getByRole('status').filter({hasText:'Ready'}).waitFor();
    assert.equal(await page.locator('html').getAttribute('lang'),'en');
    await image('01-ready.png');
    await page.getByRole('button',{name:'Start'}).click();
    await page.getByText('Recording',{exact:true}).waitFor({timeout:10000});
    await page.locator('[data-kind=partial]').first().waitFor({timeout:30000});
    await page.locator('[data-kind=partial]').getByText('Draft',{exact:true}).first().waitFor();
    await image('02-partial.png');
    await page.locator('[data-kind=final]').first().waitFor({timeout:45000});
    await image('03-final.png');
    await page.waitForFunction(n=>window.e2e.pcm>=n,+seconds*32000,{timeout:(+seconds+30)*1000});
    await page.getByRole('button',{name:'Stop'}).click();
    await page.getByText('Completed',{exact:true}).waitFor({timeout:15000});
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'Transcript must not overflow horizontally');
    await image('04-completed.png');
    await page.getByRole('region',{name:'Transcript'}).screenshot({path:path.join(output,'05-transcript.png'),animations:'disabled'});
    const result = await page.evaluate(() => ({...window.e2e, finals:document.querySelectorAll('[data-kind=final]').length}));
    assert(result.completed > result.stop && result.partial > result.firstPcm && result.finals > 0);
    assert.equal(await page.locator('[data-kind=final] [lang=vi][translate=no]').count(),result.finals,'Only transcript content should be marked Vietnamese');
    assert.equal(await page.locator('[data-kind=partial]').count(),0,'A completed session must have no unfinished draft');
    const metrics = {pcm_seconds:result.pcm / 32000, first_pcm_to_visible_partial_ms:result.partial-result.firstPcm,first_pcm_to_visible_final_ms:result.final-result.firstPcm,stop_to_visible_completed_ms:result.completed-result.stop,final_segments:result.finals,chrome:browser.version()};
    await page.getByRole('button',{name:'Start'}).click();
    await page.getByText('Recording',{exact:true}).waitFor({timeout:10000});
    await page.close();
    const denied = await browser.newContext();
    const blocked = await denied.newPage();
    await blocked.addInitScript(()=>Object.defineProperty(navigator.mediaDevices,'getUserMedia',{value:()=>Promise.reject(new DOMException('Denied','NotAllowedError'))}));
    await blocked.goto(ui); await blocked.getByRole('button',{name:'Start'}).click();
    await blocked.getByText(/Cannot access the microphone/).waitFor({timeout:6000});
    const reconnect = await context.newPage();
    await reconnect.goto(ui); await reconnect.getByRole('button',{name:'Start'}).click();
    await reconnect.getByText('Recording',{exact:true}).waitFor({timeout:10000});
    await reconnect.evaluate(()=>window.e2eSocket.close());
    await reconnect.getByText(/Session interrupted/).waitFor({timeout:6000});
    metrics.failure_cases = ['restart','tab_close','simulated_permission_denied','socket_close'];
    fs.writeFileSync(path.join(output,'chrome-e2e.json'),JSON.stringify(metrics,null,2)+'\n',{mode:0o600});
    console.log(JSON.stringify(metrics));
  } finally { await browser.close(); }
}
main().catch(error=>{console.error(error.message);process.exitCode=1;});
