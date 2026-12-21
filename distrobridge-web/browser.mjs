import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright'
import assert from 'node:assert/strict'
import axe from 'axe-core'
import { mkdir, readFile } from 'node:fs/promises'
const browser = await chromium.launch(
  process.env.CI ? { headless: true } : { channel: 'msedge', headless: true },
)
const snap = new URL('../screens/', import.meta.url)
await mkdir(snap, { recursive: true })
const file = new URL('../DistroBridge.html', import.meta.url).href
const urls = [file, ...process.argv.slice(2)]
try {
  // Serve the real bundle at the same path used by GitHub Pages, without a server.
  const direct = await browser.newPage({viewport:{width:1360,height:840},reducedMotion:'reduce'})
  await direct.route('**/*', route => route.fulfill({path:fileURLToPath(file), contentType:'text/html'}))
  await direct.goto('https://distrobridge.test/DistroBridge/inventory/')
  assert.equal(await direct.locator('#inventoryOpen').isVisible(),true)
  // Reproduce a delayed resize callback while the indicator still has desktop coordinates.
  await direct.evaluate(() => {window.onresize = null})
  await direct.setViewportSize({width:320,height:840})
  assert(await direct.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
  await direct.locator('[data-view=translator]').click()
  await direct.locator('#openInventory').click({timeout:3000})
  await direct.locator('#inventoryOpen').waitFor({state:'visible',timeout:4200})
  assert.equal(await direct.locator('#inventoryOpen').isVisible(),true)
  await direct.close()
  for (const url of urls) {
    const p = await browser.newPage({ viewport: { width: 1360, height: 940 }, reducedMotion: 'reduce' })
    p.setDefaultTimeout(4200)
    const errors = []
    p.on('pageerror', (e) => {
      errors.push(e.message)
      console.error(e.message)
    })
    p.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(msg.text().slice(0, 120))
    })
    p.on('request', (r) => {
      if (r.url() !== url && !r.url().startsWith('blob:')) errors.push(r.url())
    })
    if (url === file) await p.context().setOffline(true)
    await p.emulateMedia({ colorScheme: 'dark' })
    await p.goto(url)
    assert(await p.locator('html').evaluate((n) => n.classList.contains('dark')))
    await p.emulateMedia({ colorScheme: 'light' })
    await p.waitForFunction(() => !document.documentElement.classList.contains('dark'))
    const $ = (s) => p.locator(s),
      click = (s) => $(s).first().click(),
      value = (s) => $(s).innerText()
    const tab = (s) => click('[data-view=' + s + ']')
    const snapPage = async (name) => {
      if (url === file)
        await p.screenshot({
          path: decodeURIComponent(new URL(name + '.png', snap).pathname.replace(/^\/(\w:)/, '$1')),
        })
    }
    await p.waitForFunction(
      () => document.querySelector('#output').textContent === 'pacman -S --needed python-pip fd sqlite',
    )
    await p.evaluate(() => document.fonts.ready)
    // Run the audit from the test harness. The app permits only its hashed script.
    await p.evaluate(axe.source)
    async function check() {
      assert(
        await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
        'viewport overflow',
      )
      if (url === file) {
        const findings = await p.evaluate(async () =>
          (
            await window.axe.run({ runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] })
          ).violations.map((v) => [v.id, v.nodes.slice(0, 3).map((n) => n.target)]),
        )
        if (findings.length) console.log(JSON.stringify(findings))
        assert.deepEqual(findings, [])
      }
    }
    await snapPage('translator')
    assert.match(await value('#comparison'),/Verify python314-pip/)
    assert.doesNotMatch(await value('#comparison'), /Verify (sqlite3|python3-pip|py3-pip) /)
    await $('#line').fill('RUN apt-get update && apt-get install -y git')
    assert.equal(await value('#output'),'pacman -Syu git')
    await $('#line').fill('xbps-install git')
    assert.equal(await value('#output'),'pacman -S --needed git')
    await $('#line').fill('apt install krb5-user libkrb5-dev python3-dev')
    assert.equal(await value('#output'), 'pacman -S --needed krb5 python')
    await $('#line').fill('apt install xserver-xorg-core-dbgsym')
    assert.equal(await value('#output'), 'pacman -S --needed xorg-server-debug')
    assert.match(await value('#notice'), /extra-debug/)
    await $('#line').fill('apt install msodbcsql17 mssql-tools')
    assert(await $('#copy').isDisabled())
    assert.match(await value('#notice'), /Driver 18/)
    await $('#line').fill('apt install bacula')
    assert.match(await value('#notice'), /PostgreSQL/)
    assert(await $('#copy').isDisabled())
    await $('#line').fill('apt install build-essentials')
    assert(await $('#copy').isDisabled())
    await p.getByText('Use this instead · build-essential', {exact:true}).click()
    assert.equal(await value('#output'), 'pacman -S --needed base-devel')
    for (const [line, expected, warning] of [
      ['apt-get install --no-install-recommends apt-transport-https mono-complete nuget', 'mono nuget', /HTTPS/],
      ['sudo apt-get install openvswitch-switch-dpdk', 'openvswitch', /DPDK/],
      ['apt install qemu-utils-hwe', 'qemu-img', /HWE/],
    ]) {
      await $('#line').fill(line)
      assert.equal(await value('#output'), 'pacman -S --needed ' + expected)
      assert.match(await value('#notice'), warning)
    }
    await $('#line').fill('apt install byobu')
    assert.match(await value('#notice'), /Community review required/)
    assert(await $('#copy').isDisabled())
    await $('#notice summary').click()
    assert.match(await value('#notice'), /paru -S byobu/)
    await check()
    await $('#line').fill('apt install <img src=x onerror=alert(1)>')
    assert.equal(await $('#notice img').count(),0)
    assert(await $('#copy').isDisabled())
    await $('#line').fill('apt install python3-pip fd-find sqlite3')
    await check()
    await click('#swap')
    assert.equal(await value('#output'), 'apt-get install python3-pip fd-find sqlite3')
    await click('#undo')
    await $('#line').fill('sudo apt install -y Git')
    assert.equal(await value('#output'), 'pacman -S --needed git')
    assert.match(await value('#notice'), /-y ignored/)
    await $('#line').fill('apt install python3-dev')
    assert.equal(await value('#output'), 'pacman -S --needed python')
    await $('#line').fill('apt remove python3-dev')
    assert(await $('#copy').isDisabled())
    await $('#line').fill('pip install requests')
    assert.match(await value('#notice'), /system package manager/)
    await $('#line').fill('apt install gti')
    assert.match(await value('#notice'), /git/i)
    await p.getByText('Use this instead · git', {exact:true}).click()
    assert.equal(await $('#line').inputValue(), 'apt install git')
    await $('#line').fill('apt-get --purge install git')
    assert.equal(await value('#output'),'pacman -S --needed git')
    assert.match(await value('#notice'), /--purge only affects packages removed/)
    await $('#line').fill('rm -rf /var/lib/apt/lists/*')
    assert(await $('#copy').isDisabled())
    assert.doesNotMatch(await value('#output'), /-Scc/)
    assert.equal(await value('#output'), 'No safe metadata-only equivalent')
    assert.match(await value('#notice'), /only removes APT index metadata/)
    await $('#line').fill('apt install mongodb-org')
    assert.equal(await value('#notice code'), 'mongodb-org')
    assert.match(await value('#notice'), /^mongodb-org is a vendor package\./)
    assert.match(await $('#notice a').first().getAttribute('href'),/^https:\/\/www.mongodb.com\//)
    await $('#line').fill('apt install code')
    assert.match(await value('#notice'), /com.visualstudio.code/)
    await $('#line').fill('apt install python-dev')
    assert.equal(await value('#output'), 'pacman -S --needed python')
    await $('#line').fill('apt remove docker')
    assert(await $('#copy').isDisabled())
    await $('#line').fill('apt install --yes -q Git')
    assert.equal(await value('#output'), 'pacman -S --needed git')
    await $('#line').fill('apt remove git')
    const removal = p.waitForEvent('download')
    await click('#script')
    const contents = await readFile(await (await removal).path(), 'utf8')
    assert.match(contents, /^# pacman -R git/m)
    assert.doesNotMatch(contents, /^pacman -R/m)
    for (const s of [
      'apt install git\ncurl',
      'apt install --force git',
      'apt install git && true',
      'apt install __proto__',
      'apt install constructor',
      'apt install <script>',
    ]) {
      await $('#line').fill(s)
      assert(await $('#copy').isDisabled(), s)
    }
    await $('#line').fill('apt install git')
    await $('#target').selectOption('fedora')
    await $('#line').fill('apt install --no-install-recommends git')
    assert.equal(await value('#output'), 'dnf install --setopt=install_weak_deps=False git')
    assert.match(await value('#notice'), /DNF weak dependencies are broader than APT Recommends\. This option also disables Supplements\./)
    await $('#line').fill('apt install git')
    assert.equal(await value('#output'), 'dnf install git')
    await p.evaluate(() =>
      Object.defineProperty(navigator, 'clipboard', {
        value: { writeText: async (s) => (window.copied = s) },
      }),
    )
    await p.keyboard.press('Control+Enter')
    assert.equal(await p.evaluate(() => window.copied), 'dnf install git')
    await click('#history')
    assert.match(await value('#contents'), /apt install git/)
    await click('#dismiss')
    await click('#share')
    assert.match(await value('#contents'), /target=fedora/)
    await click('#dismiss')
    await click('#theme')
    await check()
    await click('#theme')
    for (const width of [1024, 768, 390, 320]) {
      await p.setViewportSize({ width, height: 844 })
      await tab('translator')
      await check()
      await tab('catalog')
      assert.equal(await $('#showAll').isChecked(), false)
      assert.equal(await $('#sort').inputValue(), 'popular')
      assert.doesNotMatch(await value('#all'), /0ad|accountsservice/)
      assert((await $('#sort').boundingBox()).width >= 118)
      assert((await $('#jump').boundingBox()).height >= 44)
      await click('#showAll')
      assert.match(await value('#matches'), /2158/)
      await $('#sort').selectOption('az')
      assert.match(await value('#all'), /0ad/)
      await $('#sort').selectOption('popular')
      await $('#filter').fill('python-dev')
      assert.equal(await $('#all tr').count(), 1)
      if (width < 700) {
        assert.equal(await $('#all td:visible').count(), 2)
        assert.equal(await value('#all td.selected'), 'python3-devel')
      }
      await $('#filter').fill('')
      await click('#showAll')
      await $('input:focus').evaluateAll((nodes) => nodes.forEach((n) => n.blur()))
      if (width === 390) {
        await snapPage('mobile-catalog')
        await $('#jump').fill('9')
        await $('#jump').press('Tab')
        const lastRow = $('#all tr').last()
        await lastRow.scrollIntoViewIfNeeded()
        const rect = await lastRow.boundingBox()
        assert(rect.y >= 0 && rect.y + rect.height <= 844)
        await $('#jump').fill('1')
        await $('#jump').press('Tab')
        await $('#filter').scrollIntoViewIfNeeded()
      }
      await check()
    }
    await $('#filter').fill('git')
    await click('#all input')
    await click('#basket')
    await click('#contents .stack [data-icon=close]')
    await click('#undo')
    assert.equal(await $('.stack .pair').count(), 1)
    await $('#upload').setInputFiles({
      name: 'invalid.json',
      mimeType: 'application/json',
      buffer: Buffer.from('{"version":1,"apps":["git; echo bad"]}'),
    })
    await p.waitForFunction(() => document.querySelector('#message').textContent.includes('version 1'))
    assert.equal(await $('.stack .pair').count(), 1)
    await $('#upload').setInputFiles({
      name: 'apps.json',
      mimeType: 'application/json',
      buffer: Buffer.from('{"version":1,"apps":["git","curl"]}'),
    })
    await p.waitForFunction(() => document.querySelectorAll('.stack .pair').length === 2)
    await click('[aria-label="Move curl up"]')
    assert.match(await value('.preview'), /curl git/)
    const download = async (name) => {
      let wait = p.waitForEvent('download')
      await p.getByText(name, { exact: true }).first().click()
      return readFile(await (await wait).path(), 'utf8')
    }
    assert.deepEqual(JSON.parse(await download('Export JSON')).apps, ['curl', 'git'])
    assert.match(await download('Save script'), /dnf install curl git/)
    await click('#dismiss')
    await tab('presets')
    await $('#presetTarget').selectOption('alpine')
    assert.match(await $('.kit code').first().textContent(), /apk add git python3 py3-pip/)
    await click('.kit summary')
    await click('.kit input')
    assert.doesNotMatch(await $('.kit code').first().textContent(), /add git/)
    await check()
    await tab('guide')
    await click('#compareGuide')
    assert.equal(await $('.guideGroup[open]').count(), 0)
    await click('#topicLinks button')
    assert.equal(await $('.guideGroup[open]').count(), 1)
    assert.equal(await $('.guideGroup details').first().locator('.cmd').count(), 5)
    assert.equal(await $('.guideGroup details').count(), 300)
    await $('#searchGuide').fill('Troubleshooting')
    assert.equal(await $('.guideGroup details').count(), 21)
    await $('#searchGuide').fill('cached paths')
    assert.match(await value('#lessons'), /hash -r && command -v tree/)
    await $('#searchGuide').fill('Supplements')
    assert.match(await value('#lessons'), /install_weak_deps=False/)
    await $('#searchGuide').fill('pacman -Syu')
    assert((await $('.guideGroup details').count()) > 0)
    await check()
    await tab('translator')
    await click('#clear')
    await click('#undo')
    assert.equal(await $('#line').inputValue(), 'apt install git')
    await p.evaluate(() => {
      location.hash = 'cmd=apt+install+Git&target=fedora'
    })
    await p.waitForFunction(() => document.querySelector('#output').textContent === 'dnf install git')
    await p.emulateMedia({ reducedMotion: 'no-preference' })
    await p.setViewportSize({ width: 1180, height: 820 })
    await tab('catalog')
    await tab('guide')
    await tab('presets')
    await tab('translator')
    await click('#basket')
    const handle = $('.handle').first()
    const from = await handle.boundingBox(),
      to = await $('.handle').last().boundingBox()
    await p.mouse.move(from.x + 15, from.y + 15)
    await p.mouse.down()
    await p.mouse.move(to.x + 15, to.y + 20, { steps: 5 })
    await p.mouse.up()
    assert.match(await value('.preview'), /git curl/)
    await click('#undo')
    assert.match(await value('.preview'), /curl git/)
    await click('#dismiss')
    await p.emulateMedia({ reducedMotion: 'reduce' })
    await p.setViewportSize({ width: 390, height: 844 })
    for (const dark of [false, true]) {
      if ((await p.evaluate(() => document.documentElement.classList.contains('dark'))) !== dark)
        await click('#theme')
      for (const view of ['catalog', 'presets', 'guide', 'translator']) {
        await tab(view)
        if (view === 'guide') await $('#searchGuide').fill('')
        await check()
        const tiny = await p.evaluate(() =>
          [...document.querySelectorAll('button,input,select,textarea,summary,a')]
            .filter((el) => {
              const { width, height } = el.getBoundingClientRect()
              return width > 0 && height > 0 && (width < 43.95 || height < 43.95)
            })
            .map((e) => e.id || e.outerHTML.slice(0, 75)),
        )
        assert.deepEqual([...new Set(tiny)].slice(0, 6), [], view + ' touch targets')
      }
    }
    await $('#target').selectOption('ubuntu')
    await $('#release').selectOption('ubuntu-24.04')
    assert.match(await value('#validation'), /24.04/)
    await $('#aptStyle').selectOption('interactive')
    assert.equal(await value('#output'), 'apt install git')
    await $('#target').selectOption('gentoo')
    assert.equal(await value('#output'), 'emerge --ask dev-vcs/git')
    await $('#target').selectOption('talos')
    assert(await $('#copy').isDisabled())
    await tab('guide')
    assert.match(await value('#inspect'), /talosctl version/)
    await tab('catalog')
    await $('#filter').fill('')
    await $('#jump').fill('3')
    await $('#jump').press('Tab')
    assert.match(await value('#pagination'), /^3 /)
    await click('#unmapped')
    await click('#showAll')
    await $('#kind').selectOption('Libraries')
    await p.goBack()
    await p.waitForFunction(() => document.title.startsWith('Command guide'))
    await p.evaluate(() => (location.hash = '/guide?q=install&target=void'))
    await p.waitForFunction(() => document.querySelector('#searchGuide').value === 'install')
    assert.match(await value('#lessons'), /xbps-install/)
    await click('#guideChoose')
    await $('#contents input[type=search]').fill('Gentoo')
    await click('#contents .targetChoices input:visible')
    await p.getByRole('button', { name: 'Apply', exact: true }).click()
    assert.match(await value('#lessons'), /dev-vcs/)
    await p.setViewportSize({ width: 1360, height: 940 })
    await $('#searchGuide').fill('')
    await check()
    await snapPage('guide')
    await tab('catalog')
    await click('#chooseColumns')
    await $('#contents input[type=search]').fill('Tiny Core')
    await click('#contents .targetChoices input:visible')
    await p.getByRole('button', { name: 'Apply', exact: true }).click()
    assert.match(await value('#columns'), /Tiny Core Linux/)
    await tab('inventory')
    const inventory = {kind:'distrobridge.inventory', version:1, system:{name:'Example',id:'example',
      version:null,architecture:null,manager:'apt',family:null,variant_id:null,flavor:null,
      container:null,wsl:null,desktop:null,kernel:null},sources:['apt'],warnings:[],packages:[
      {source:'apt',name:'git',version:'1',architecture:null,reason:'manual',portable:'git',recognized:true,category:'Development'},
      {source:'apt',name:'private-test-app',version:'2',architecture:null,reason:'unknown',portable:null,recognized:false,category:'Other or unknown'}]}
    const uploadInventory = doc => $('#inventoryFile').setInputFiles({
      name:'report.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(doc))})
    await uploadInventory(inventory)
    await $('#inventoryRows input:enabled').first().check()
    await $('#inventoryMatch').selectOption('unmapped')
    assert.equal(await $('#inventoryRows input:enabled').count(),0)
    assert.match(await value('#inventoryRows'),/private-test-app/)
    await $('#inventorySearch').fill('absent')
    assert.match(await value('#inventoryRows'),/No matches/)
    await $('#inventorySearch').fill('')
    for(const width of [1360,390,320]){
      await p.setViewportSize({width,height:840})
      await check()
      await click('#theme')
      await check()
      await click('#theme')
    }
    const fileReady = p.waitForEvent('download')
    await click('#inventoryExport')
    const saved = await fileReady
    assert.deepEqual(JSON.parse(await readFile(await saved.path(),'utf8')), {version:1,source:'inventory',apps:['git']})
    assert(!await p.evaluate(()=>JSON.stringify(localStorage).includes('private-test-app')))
    await uploadInventory({...inventory, warnings:['<img src=x>']})
    await p.waitForFunction(()=>document.querySelector('#inventoryMessage').textContent.includes('Invalid'))
    assert.equal(await $('#inventoryResults').isVisible(),false)
    const [git, unknown] = inventory.packages
    const large = {...inventory, sources:['apt','snap'], packages:[
      git, {...git,name:'base-files',portable:'base-files',category:'Other or unknown'},
      ...Array.from({length:4998},(_,i)=>({...unknown,source:'snap',name:'tool-'+i}))]}
    const start = performance.now()
    await uploadInventory(large)
    await p.waitForFunction(()=>document.querySelector('#inventoryCount').textContent.includes('5000'))
    const imported = performance.now()
    await $('#inventorySearch').fill('tool-4997')
    await p.waitForFunction(()=>document.querySelector('#inventoryRows').textContent.includes('tool-4997'))
    const searched = performance.now()
    await $('#inventorySearch').fill('')
    await $('#inventorySource').selectOption('apt')
    assert.equal(await $('#inventoryRows label').count(),2)
    console.log('5000 rows ms import/search/reset+filter',Math.round(imported-start),Math.round(searched-imported),Math.round(performance.now()-searched))
    await $('#inventorySource').selectOption('')
    await click('#inventoryNext')
    assert.match(await value('#inventoryCount'),/31–60/)
    await click('#inventoryBack')
    await click('#inventorySelect')
    assert.match(await value('#inventoryExport'),/2$/)
    await $('#inventoryTarget').selectOption('arch')
    assert.match(await value('#inventoryPortability'),/1 of 5000/)
    assert.match(await value('#inventoryExport'),/1$/)
    await click('#inventoryNone')
    assert.equal(await $('#inventoryExport').isDisabled(),true)
    await $('#inventorySort').selectOption('name')
    assert.match(await value('#inventoryRows label:first-child'),/base-files/)
    await $('#inventorySelect').focus()
    await p.keyboard.press('Enter')
    const ready = p.waitForEvent('download')
    await click('#inventoryExport')
    assert.deepEqual(JSON.parse(await readFile(await (await ready).path(),'utf8')).apps,['git'])
    await uploadInventory({...inventory,packages:[]})
    await p.waitForFunction(()=>document.querySelector('#inventoryCount').textContent==='0 packages')
    assert.equal(await $('#inventorySelect').isDisabled(),true)
    for (const body of ['{',JSON.stringify({...inventory,version:9})]) {
      await $('#inventoryFile').setInputFiles({name:'bad.json',mimeType:'application/json',buffer:Buffer.from(body)})
      await p.waitForFunction(()=>document.querySelector('#inventoryMessage').textContent.includes('Invalid'))
      assert.equal(await $('#inventoryResults').isVisible(),false)
    }
    await uploadInventory({...inventory,packages:[git,git]})
    await p.waitForFunction(()=>document.querySelector('#inventoryCount').textContent.includes('of 1'))
    assert.match(await value('#inventoryMessage'),/duplicate/i)
    assert.deepEqual(errors, [])
    console.log('Browser passed', url)
    await p.close()
  }
} finally {
  await browser.close()
}
