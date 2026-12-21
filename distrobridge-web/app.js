const $ = (id) => document.getElementById(id),
  all = (s) => [...document.querySelectorAll(s)]
const input = $('line'),
  target = $('target'),
  out = $('output'),
  drawer = $('drawer'),
  root = document.documentElement
const labels = {
  arch: 'Arch Linux',
  ubuntu: 'Ubuntu',
  debian: 'Debian',
  linuxmint: 'Linux Mint',
  opensuse: 'openSUSE',
  'opensuse-leap': 'openSUSE Leap',
  'opensuse-tumbleweed': 'openSUSE Tumbleweed',
  tumbleweed: 'Tumbleweed',
  leap: 'Leap',
  rhel: 'RHEL',
  centos: 'CentOS',
  pop: 'Pop!_OS',
  almalinux: 'AlmaLinux',
  ol: 'Oracle Linux',
  alpine: 'Alpine Linux',
  endeavouros: 'EndeavourOS',
  cachyos: 'CachyOS',
  rocky: 'Rocky Linux',
}
const title = (s) => s.charAt(0).toUpperCase() + s.slice(1)
const label = (k) => rules.distros[k]?.name || labels[k] || managers[k] || title(k.replace('-', ' '))
const text = (id, s) => ($(id).textContent = s)
function el(tag, value, cls) {
  const e = document.createElement(tag)
  if (value != null) e.textContent = value
  if (cls) e.className = cls
  return e
}
function button(s, action, symbol, cls) {
  const b = el('button', symbol ? null : s, cls)
  if (symbol) {
    b.dataset.icon = symbol
    b.append(icon(symbol))
    b.title = s
    b.setAttribute('aria-label', s)
  }
  b.onclick = action
  return b
}
function read(key, otherwise) {
  try {
    return JSON.parse(localStorage.getItem('db2.' + key)) ?? otherwise
  } catch {
    return otherwise
  }
}
function save(key, v) {
  try {
    localStorage.setItem('db2.' + key, JSON.stringify(v))
  } catch {}
}
let view = 'translator',
  last,
  list = [],
  page = 0,
  expanded = false,
  guideCompare = false,
  drag = null,
  toastTimer,
  copyTimer
let recent = read('history', [])
if (!Array.isArray(recent)) recent = []
recent = recent
  .filter((x) => x && has(data.targets, x.target) && typeof x.line === 'string')
  .slice(0, 20)
const noMotion = () =>
  matchMedia('(prefers-reduced-motion:reduce)').matches || root.classList.contains('keys')
document.addEventListener('keydown', (e) => {
  root.classList.add('keys')
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && !drawer.open && view === 'translator') {
    e.preventDefault()
    $('copy').click()
  }
})
document.addEventListener('pointerdown', () => root.classList.remove('keys'), true)
function enter(node, x = 0, y = 6) {
  if (!node || noMotion()) return
  const from = node.getAnimations().length
    ? getComputedStyle(node).transform
    : 'translate(' + x + 'px,' + y + 'px)'
  node.getAnimations().forEach((a) => a.cancel())
  node.animate(
    [
      { transform: from, opacity: 0.42 },
      { transform: 'none', opacity: 1 },
    ],
    { duration: 200, easing: 'cubic-bezier(.23,1,.32,1)' },
  )
}
function notify(s, undo) {
  const toast = $('toast')
  clearTimeout(toastTimer)
  if (drawer.open) drawer.append(toast)
  else document.body.append(toast)
  text('message', s)
  toast.hidden = false
  $('undo').hidden = !undo
  $('undo').onclick = () => {
    toast.hidden = true
    undo?.()
    enter(drawer.open ? $('contents') : $(view), -10, 0)
  }
  if (!undo) toastTimer = setTimeout(() => (toast.hidden = true), 3600)
  enter($('message'))
}
$('hide').onclick = () => ($('toast').hidden = true)
function toggleTheme(dark) {
  root.classList.toggle('dark', dark)
  $('theme').replaceChildren(icon(dark ? 'sun' : 'moon'))
  document.querySelector('meta[name=theme-color]').content = dark ? '#121315' : '#f5f5f3'
}
all('[data-icon]').forEach((b) => b.prepend(icon(b.dataset.icon)))
$('theme').onclick = () => {
  const dark = !root.classList.contains('dark')
  toggleTheme(dark)
  save('dark', dark)
  enter($('theme').firstChild, 0, 0)
}
const systemTheme = matchMedia('(prefers-color-scheme: dark)')
toggleTheme(read('dark', systemTheme.matches))
systemTheme.onchange = () => toggleTheme(read('dark', systemTheme.matches))
if (/Mac|iPhone|iPad|iPod/i.test(navigator.platform))
  document.querySelector('#copy kbd').textContent = '⌘ ↵'
const interactive = () => $('aptStyle').value === 'interactive'
$('aptStyle').value = read('style', 'script')
$('aptStyle').onchange = () => {
  save('style', $('aptStyle').value)
  update()
}
const releases = {
  ubuntu: ['ubuntu-22.04', 'ubuntu-24.04'],
  debian: ['debian-12', 'debian-13'],
  fedora: ['fedora-44'],
  alpine: ['alpine-3.25'],
  rhel: ['rhel-9'],
}
function releaseOptions(k) {
  const base = Object.keys(releases).find((x) => x === k || releases[x].includes(k))
  $('releaseLabel').hidden = !base
  if (base) {
    $('release').replaceChildren(
      new Option('Generic', base),
      ...releases[base].map((v) => new Option(v.slice(base.length + 1), v)),
    )
    $('release').value = k
  }
  const snap = snapshot(k)
  text(
    'validation',
    snap
      ? 'Names validated against ' + label(k) + ' on ' + snap.checked
      : rules.extra[data.targets[k]]
        ? 'Limited preview · see Guide'
        : 'Name-matched only · check repositories',
  )
  $('validation').className = snap ? 'verified' : 'unverified'
}
$('release').onchange = () => setTarget($('release').value)
function storedTargets(key) {
  const v = read(key, [])
  return Array.isArray(v) ? v.filter((x) => has(data.targets, x)) : []
}
let comparisons = storedTargets('compare'),
  columns = storedTargets('columns')
function selectedTargets(picks, dest) {
  if (picks.length) return [...new Set([dest, ...picks])]
  const base = families.map((k) => (data.targets[k] === data.targets[dest] ? dest : k))
  return base.includes(dest) ? base : [dest, ...base]
}
function chooseTargets(catalogOnly = false) {
  openDrawer(catalogOnly ? 'Catalog columns' : 'Compare distributions')
  const picks = new Set(selectedTargets(catalogOnly ? columns : comparisons, target.value))
  const c = $('contents'),
    box = el('div', null, 'targetChoices')
  const search = el('input')
  search.type = 'search'
  search.placeholder = 'Filter distributions'
  search.setAttribute('aria-label', search.placeholder)
  const finish = (items) => {
    if (catalogOnly) {
      columns = items
      save('columns', items)
      catalog()
    } else {
      comparisons = items
      save('compare', items)
      update()
      if (view === 'guide') {
        guideCompare = true
        guide()
      }
    }
    drawer.close()
  }
  const actions = el('div', null, 'tools')
  actions.append(
    button('Defaults', () => finish([])),
    button('Apply', () => finish([...picks]), null, 'primary'),
  )
  c.append(el('p', 'The current destination is always included.'), search, actions, box)
  for (const key of Object.keys(data.targets).sort((a, b) => label(a).localeCompare(label(b)))) {
    const item = choice(label(key), picks.has(key), (on) => (on ? picks.add(key) : picks.delete(key)))
    item.firstChild.disabled = key === target.value
    box.append(item)
  }
  search.oninput = () => {
    for (const item of box.children)
      item.hidden = !item.textContent.toLowerCase().includes(search.value.toLowerCase())
  }
  search.focus()
}
$('chooseCompare').onclick = $('guideChoose').onclick = () => chooseTargets()
$('chooseColumns').onclick = () => chooseTargets(true)
function mark(manager) {
  const index = Object.keys(managers).indexOf(manager)
  const b = el('span', ['A', 'D', 'P', 'Z', 'A'][index] || title(manager)[0], 'badge')
  b.style.setProperty(
    '--logo',
    ['#b9311b', '#265790', '#076ba2', '#397126', '#355375'][index] || '#425465',
  )
  b.setAttribute('aria-hidden', 'true')
  if (manager === 'pacman' || manager === 'apt') {
    const svg = icon('box'),
      path = svg.firstChild
    path.setAttribute(
      'd',
      manager === 'pacman'
        ? 'M12 1 2 22 9 18Q12 9 15 18L22 22Z'
        : 'M10 4a2 2 0 1 1 4 0 2 2 0 1 1-4 0M3 17a2 2 0 1 1 4 0 2 2 0 1 1-4 0M17 17a2 2 0 1 1 4 0 2 2 0 1 1-4 0M5 13Q4 8 9 6L10 9Q7 10 8 13ZM15 6Q20 8 19 13H16Q17 10 14 9ZM8 18Q12 21 16 18L14 15Q12 17 10 15Z',
    )
    path.setAttribute('fill', 'white')
    path.setAttribute('stroke', 'none')
    b.replaceChildren(svg)
    b.style.borderRadius = manager === 'pacman' ? '6px' : '50%'
  }
  return b
}
function populate(select) {
  for (const [id, name] of Object.entries(managers)) {
    const group = el('optgroup')
    group.label = name
    for (const [k, m] of Object.entries(data.targets))
      if (m === id) group.append(new Option(k === id ? name + ' (generic)' : label(k), k))
    select.append(group)
  }
  select.value = target.value
  select.onchange = () => setTarget(select.value)
}
function setTarget(k, remember = true) {
  if (!has(data.targets, k)) k = 'arch'
  for (const select of [target, ...all('.destination')]) select.value = k
  if (remember) save('target', k)
  releaseOptions(k)
  if (remember && view === 'guide') changeRoute(view, true)
  $('mark').replaceChildren(mark(data.targets[k]))
  update()
  if (view === 'presets') kits()
  if (view === 'catalog') catalog()
  if (view === 'guide') guide()
  if (drawer.open && $('listTarget')) basket()
}
for (const s of [target, ...all('.destination')]) populate(s)
function fallback(container, name, manager) {
  const block = el('div', null, 'operations')
  block.append(el('small', 'Look up ' + name + ' on'))
  const q = encodeURIComponent(name === 'vscode' ? 'Visual Studio Code' : name)
  for (const [caption, url] of [
    ['Flatpak', 'https://flathub.org/apps/search?q=' + q],
    ['Snap', 'https://snapcraft.io/search?q=' + q],
    ...(manager === 'pacman' ? [['AUR', 'https://aur.archlinux.org/packages?K=' + q]] : []),
  ]) {
    const link = el('a', caption)
    link.href = url
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    block.append(link)
  }
  container.append(block)
  if (has(rules.alternatives, name)) {
    if (name === 'vscode')
      container.append(
        el(
          'p',
          'Snap uses classic confinement. The Flatpak is community packaged. Check the publisher before installing.',
        ),
      )
    for (const cmd of rules.alternatives[name]) {
      const line = el('div', null, 'cmd')
      line.append(el('code', cmd), copyBtn(cmd))
      container.append(line)
    }
  }
}
function isRisk(message) {
  return !message.endsWith(' against the selected release.') &&
    !message.includes('Use python3.14 for these modules.') &&
    !message.includes(' is bundled in ')
}
function notices(node, p) {
  node.replaceChildren()
  node.hidden = !p.notes.length && !p.blocked
  const {warn,info,routine}=p.messages
  node.className=p.blocked||warn.some(isRisk)?'warning':'info'
  for(const s of warn)node.append(el('div',s,'riskNote'))
  for(const s of info){
    const row=el('small',s,'infoNote')
    const vendor=s.match(/^`([^`]+)`( is a vendor package\..*)$/)
    if(vendor)row.replaceChildren(el('code',vendor[1]),vendor[2])
    node.append(row)
  }
  if(routine.length){
    const checks=el('div',null,'generalChecks')
    checks.hidden=true
    checks.append(...routine.map(s=>el('div',s)))
    const reveal=button('General checks',()=>{
      checks.hidden=!checks.hidden
      reveal.setAttribute('aria-expanded',String(!checks.hidden))
    },null,'disclose')
    reveal.setAttribute('aria-expanded','false')
    node.append(reveal,checks)
  }
  if (p.community) {
    const review = el('details')
    review.append(el('summary', 'Review AUR alternative'), el('p', rules.aurNote), el('code', p.community))
    node.append(review)
  }
  const absent = p.rows.filter((r) => !r.pkg)
  if (absent.length) {
    if(absent.some(row=>!row.url)) node.prepend(
      el(
        'div',
        (p.community ? 'Community review required for ' : 'No match for ') +
          absent.map((r) => r.name).join(', ') +
          (p.community ? '. Copy and export are disabled.' : '. Review these packages before copying.'),
      ),
    )
    for (const row of absent) {
      if (row.url) {
        const link = el('a', 'Publisher instructions for '+row.name)
        link.href = row.url
        link.target = '_blank'
        link.rel = 'noopener noreferrer'
        node.append(link)
      }
      if (row.suggestion && node === $('notice')) {
        node.append(button('Use this instead · '+row.suggestion, () => {
          const old = input.value
          fill(old.replace(/[a-z0-9+._-]+/gi, token => token.toLowerCase() === row.name ? row.suggestion : token))
          notify('Updated '+row.name, () => fill(old))
        }))
      }
    }
    if (p.action === 'install' && p.manager !== 'special')
      for (const row of absent.filter(r=>!r.url).slice(0, 6)) fallback(node, row.app || row.name, p.manager)
  }
}
function copyBtn(s) {
  return button('Copy ' + s, () => copy(s), 'copy')
}
async function copy(s, main = false) {
  if (!s) return
  try {
    await navigator.clipboard.writeText(s)
  } catch {
    const t = el('textarea')
    t.value = s
    ;(drawer.open ? drawer : document.body).append(t)
    t.select()
    const ok = document.execCommand('copy')
    t.remove()
    if (!ok) {
      window.prompt('Select the text and copy it', s)
      return
    }
  }
  if (main && out.textContent === s) {
    clearTimeout(copyTimer)
    text('copyText', 'Copied')
    $('copy').classList.add('done')
    copyTimer = setTimeout(resetCopy, 1500)
    const item = { target: target.value, line: input.value }
    recent = [item, ...recent.filter((x) => x.line !== item.line || x.target !== item.target)].slice(
      0,
      20,
    )
    save('history', recent)
  } else notify('Copied to clipboard')
}
function resetCopy() {
  text('copyText', 'Copy command')
  $('copy').classList.remove('done')
}
function download(name, content) {
  const a = el('a')
  a.download = name
  a.href = URL.createObjectURL(new Blob([content], { type: 'text/plain;charset=utf-8' }))
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}
function script(p) {
  download('distrobridge-' + target.value + '.sh', scriptFor(p, target.value))
  notify(
    !['install', 'search', 'info', 'list-installed', 'refresh'].includes(p.action)
      ? 'Script saved with system changes commented out'
      : 'Script saved. Review it before running.',
  )
}
function update() {
  last = null
  resetCopy()
  out.textContent = ''
  $('rows').replaceChildren()
  $('comparison').replaceChildren()
  $('notice').hidden = $('mapping').hidden = $('compare').hidden = true
  for (const k of ['copy', 'script', 'swap', 'share']) $(k).disabled = true
  $('swap').title = 'Enter a supported command to reverse'
  text('detected', input.value.trim() ? 'Unrecognized' : 'Waiting for input')
  $('detected').classList.toggle('problem', !!input.value.trim())
  if (!input.value.trim()) {
    out.textContent = 'Your command will appear here'
    return
  }
  try {
    last = plan(input.value, target.value, interactive(), true)
  } catch (e) {
    text('notice', (e.code ? e.code + ' · ' : '') + e.message)
    $('notice').hidden = false
    $('notice').className = 'warning'
    out.textContent = 'Check the source command'
    return
  }
  const p = last
  $('detected').classList.remove('problem')
  text('detected', managers[p.source] + ' detected')
  out.textContent = p.output || (p.action==='index-clean' ? 'No safe metadata-only equivalent' : p.manager === 'special' ? 'No direct host install · see Guide' : 'Resolve missing packages first')
  for (const k of ['copy', 'script', 'share']) $(k).disabled = p.blocked
  let reversible = false
  if (p.output && p.action !== 'chain' && has(data.targets, p.source) && !p.output.includes('\n'))
    try {
      const back = plan(p.output, p.source)
      reversible =
        !back.blocked &&
        back.action === p.action &&
        JSON.stringify(back.rows.map((r) => r.app)) === JSON.stringify(p.rows.map((r) => r.app))
    } catch {}
  $('swap').disabled = false
  $('swap').setAttribute('aria-disabled', String(!reversible))
  $('swap').title = reversible
    ? 'Reverse translation'
    : 'Reverse needs one command with the same package identities in both directions.'
  notices($('notice'), p)
  $('mapping').hidden = !p.rows.length
  text('from', 'Source · ' + managers[p.source])
  text('to', 'Target · ' + managers[p.manager])
  const n = p.rows.filter((r) => r.app && r.pkg).length
  text('count', n + ' of ' + p.rows.length + ' mapped')
  $('count').classList.toggle('problem', n !== p.rows.length)
  for (const r of p.rows) {
    const row = $('rows').insertRow()
    for (const v of [r.name, r.app, r.pkg]) {
      const td = row.insertCell()
      if (v) td.textContent = v
      else td.append(el('span', 'No match', 'missing'))
    }
  }
  $('explain').replaceChildren(
    el('span', 'A portable name identifies the same app across distributions.'),
  )
  const apps = p.rows.map((r) => r.app).filter(Boolean)
  if (apps.length && p.action === 'install' && p.manager !== 'special')
    $('explain').append(button('Add to list', () => change([...list, ...apps], 'Added packages')))
  $('compare').hidden = false
  for (const key of selectedTargets(comparisons, target.value)) {
    const row = el('div', null, 'compareRow' + (key === target.value ? ' activeRow' : ''))
    const who = el('span', null, 'distro')
    who.append(mark(data.targets[key]), label(key))
    row.append(who)
    try {
      const alt = plan(input.value, key, interactive(), true)
      row.append(
        el(
          'code',
          alt.output || (alt.action==='index-clean' && alt.reason) ||
            'Missing ' +
              alt.rows
                .filter((x) => !x.pkg)
                .map((x) => x.name)
                .join(', '),
        ),
      )
      if(alt.output){
        for(const s of alt.messages.warn)row.lastChild.append(el('small',s,isRisk(s)?'versionNote':'infoNote'))
        row.append(copyBtn(alt.output))
      }
    } catch (e) {
      row.append(el('small', e.message))
    }
    $('comparison').append(row)
  }
}
function fill(s) {
  input.value = s
  update()
  input.focus()
}
input.oninput = update
$('clear').onclick = () => {
  const old = input.value
  fill('')
  if (old) notify('Command cleared', () => fill(old))
}
$('copy').onclick = () => copy(last.output, true)
$('script').onclick = () => script(last)
$('swap').onclick = () => {
  if ($('swap').getAttribute('aria-disabled') === 'true') return notify($('swap').title)
  const previous = input.value,
    dest = target.value,
    p = last
  input.value = p.output
  setTarget(p.source)
  notify('Direction reversed', () => {
    input.value = previous
    setTarget(dest)
  })
}
$('expand').onclick = () => {
  expanded = !expanded
  document.querySelector('.below').classList.toggle('wide', expanded)
  $('expand').title = expanded ? 'Collapse comparison' : 'Expand comparison'
  $('expand').setAttribute('aria-label', $('expand').title)
  enter($('compare'))
}
for (const b of all('[data-example]')) b.onclick = () => fill(b.dataset.example)
$('share').onclick = () => {
  const url = new URL(location.href)
  url.hash = new URLSearchParams({
    cmd: input.value,
    target: target.value,
    ...(interactive() ? { style: 'apt' } : {}),
  })
  if (url.protocol === 'file:' || ['localhost', '127.0.0.1'].includes(url.hostname)) {
    const fragment = url.hash
    openDrawer('Share a command')
    const c = $('contents')
    c.append(
      el(
        'p',
        'This copy is local. Send this fragment to someone with DistroBridge. They can paste it into the source box.',
      ),
      el('code', fragment),
      button('Copy share fragment', () => copy(fragment)),
    )
    if (url.protocol !== 'file:') c.append(button('Copy link for this device', () => copy(url.href)))
  } else copy(url.href)
}
function restoreHash(h) {
  const params = new URLSearchParams(h.slice(1)),
    cmd = params.get('cmd'),
    dest = params.get('target')
  if (!cmd || cmd.length>8192 || !dest)return false
  if(!has(data.targets,dest)){invalidDestination(dest);return true}
  input.value = cmd
  $('aptStyle').value = params.get('style') === 'apt' ? 'interactive' : 'script'
  setTarget(dest, false)
  show('translator', false)
  return true
}
input.onpaste = (e) => {
  const s = e.clipboardData.getData('text/plain').trim()
  if (s.startsWith('#') && restoreHash(s)) e.preventDefault()
}
function invalidDestination(key){
  show('translator',false)
  input.value=''
  update()
  text('notice',targetError(key))
  $('notice').className='warning'
  $('notice').hidden=false
}
function route() {
  if (restoreHash(location.hash)) return
  const [path, query] = location.hash.slice(2).split('?')
  const landing = !location.hash && location.pathname.endsWith('/inventory/') ? 'inventory' : 'translator'
  const pageName = path && has(pages, path) ? path : landing
  const args = new URLSearchParams(query)
  if (pageName === 'guide') $('searchGuide').value = args.get('q') || ''
  if(args.has('target')&&!has(data.targets,args.get('target')))return invalidDestination(args.get('target'))
  if (has(data.targets, args.get('target'))) setTarget(args.get('target'), false)
  show(pageName, false)
}
window.onhashchange = route
function changeRoute(name, replace = false) {
  const path = name === 'translator' ? 'translate' : name
  const params = new URLSearchParams()
  if (name === 'guide') {
    if ($('searchGuide').value) params.set('q', $('searchGuide').value)
    params.set('target', target.value)
  }
  const hash = '#/' + path + (params.size ? '?' + params : '')
  if (location.hash !== hash) history[replace ? 'replaceState' : 'pushState'](null, '', hash)
}
function choice(app, checked, onchange) {
  const label = el('label', null, 'choice'),
    box = el('input')
  box.type = 'checkbox'
  box.checked = checked
  box.onchange = () => onchange(box.checked)
  label.append(box, app)
  return label
}
function count() {
  const node = $('qty'),
    from = Number(node.textContent),
    to = list.length
  if (node.frame) cancelAnimationFrame(node.frame)
  if (noMotion() || Math.abs(to - from) <= 1) {
    node.textContent = to
    return
  }
  const start = performance.now()
  function tick(t) {
    const k = Math.min(1, Math.max(0, (t - start) / 180))
    node.textContent = Math.round(from + (to - from) * k)
    if (k < 1) node.frame = requestAnimationFrame(tick)
  }
  node.frame = requestAnimationFrame(tick)
}
function paintList(refresh = true) {
  count()
  if (view === 'catalog')
    for (const b of all('#all input')) b.checked = list.includes(b.parentNode.textContent)
  if (refresh && drawer.open && $('listTarget')) basket()
}
function change(next, message, refresh = true) {
  const previous = list
  const unique = [...new Set(next)]
  if (
    new TextEncoder().encode(JSON.stringify({ version: 1, source: 'manual', apps: unique }, null, 2))
      .length > 65536
  ) {
    notify('A profile can hold 64 KiB.')
    paintList()
    return
  }
  if (unique.length > 512) {
    notify('A profile can hold 512 apps.')
    paintList()
    return
  }
  list = unique
  paintList(refresh)
  notify(message, () => {
    list = previous
    paintList()
  })
}
function category(name) {
  if (name.startsWith('libreoffice')) return 'Desktop'
  if (/^lib|(-libs|-common)$/.test(name)) return 'Libraries'
  if (
    /^python|^git|^gcc|^clang|^ruby|^cargo|^rust|^node|^jdk|^openjdk|^cmake|^make|^pip|^npm|^go-|^build|-dev$/.test(
      name,
    )
  )
    return 'Development'
  if (
    /^gnome|^kde|^xfce|^font|^firefox|^chromium|^vlc|^obs|^steam|^vscode|^gimp|^inkscape|^libreoffice|^plasma|^xorg|^gtk|^qt/.test(
      name,
    )
  )
    return 'Desktop'
  if (/^postgres|^maria|^mysql|^redis|^nginx|^apache|^openssh|^docker|^podman|server/.test(name))
    return 'Server'
  return 'System & tools'
}
// Curate the visible app set separately from the data-driven installation ranking.
const popularApps = new Set(`
git python pip node npm go rust cargo ruby make cmake sqlite nginx podman curl wget rsync
jq ripgrep fd bat fzf tree htop btop tmux screen fish zsh vim neovim nano emacs zip unzip tar
imagemagick ffmpeg vlc gimp inkscape blender krita thunderbird firefox chromium flatpak docker
vscode steam wireshark audacity audacious mpv obs-studio kdenlive shotcut darktable libreoffice
libreoffice-writer libreoffice-calc libreoffice-impress okular calibre geany kate gedit micro
filezilla qbittorrent deluge syncthing rclone keepassxc terminator tilix alacritty kitty xterm
rofi thunar ranger asciinema gparted hexchat telegram-desktop remmina file-roller gradle maven
docker-compose virt-manager timeshift openssh-server postgresql mariadb-server libreoffice-draw gnome-terminal
`.trim().split(/\s+/))
$('showAll').onchange = () => {
  $('kind').selectedIndex = 0
  page = 0
  catalog()
}
$('kind').onchange = $('unmapped').onchange = () => {
  page = 0
  catalog()
}
$('jump').onchange = () => {
  page = Math.max(0, Math.trunc(Number($('jump').value) || 1) - 1)
  catalog()
}
function catalog() {
  const dest = target.value,
    manager = data.targets[dest],
    query = $('filter').value.trim().toLowerCase()
  const visible = selectedTargets(columns, dest)
  const showAll = $('showAll').checked
  $('kind').options[0].textContent = showAll ? 'All categories' : 'Popular apps'
  $('kind').options[2].disabled = !showAll
  const results = data.popularity
    .filter(
      (k) =>
        (showAll || popularApps.has(k)) &&
        (!$('kind').value || category(k) === $('kind').value) &&
        (!$('unmapped').checked || !native(k, dest)),
    )
    .filter((k) =>
      [
        k,
        ...Object.values(data.catalog[k]),
        native(k, dest),
        ...Object.values(rules.extra).map((x) => x[k]),
        ...Object.values(data.releases).map((x) => x.overrides[k]),
        ...Object.values(data.variants).map((v) => v[k]),
        k === 'vscode' ? 'vs code visual studio code' : '',
      ].some((x) => x?.toLowerCase().includes(query)),
    )
  if ($('sort').value !== 'popular') results.sort()
  if ($('sort').value === 'za') results.reverse()
  page = Math.max(0, Math.min(page, Math.ceil(results.length / 12) - 1))
  text('matches', results.length + (results.length === 1 ? ' package' : ' packages'))
  $('columns').replaceChildren()
  const row = $('columns').insertRow()
  row.append(el('th', 'App'))
  $('jump').value = page + 1
  $('jump').max = Math.max(1, Math.ceil(results.length / 12))
  for (const k of visible) row.append(el('th', label(k), k === dest ? 'selected' : ''))
  $('all').replaceChildren()
  for (const app of results.slice(page * 12, page * 12 + 12)) {
    const tr = $('all').insertRow()
    tr.insertCell().append(
      choice(app, list.includes(app), (v) =>
        change(v ? [...list, app] : list.filter((x) => x !== app), app + (v ? ' added' : ' removed')),
      ),
    )
    for (const k of visible) {
      const m = data.targets[k]
      const cell = tr.insertCell(),
        nativePkg = native(app, k)
      if (k === dest) cell.className = 'selected'
      if (nativePkg) cell.textContent = nativePkg
      else
        cell.append(
          button(
            'No match',
            () => {
              openDrawer('Find ' + app)
              $('contents').append(
                el(
                  'p',
                  'No native mapping for ' +
                    managers[m] +
                    '. Check the publisher, release and source before installing.',
                ),
              )
              if (m !== 'special') fallback($('contents'), app, m)
              else $('contents').append(el('p', rules.distros[k].note))
            },
            null,
            'missing',
          ),
        )
    }
  }
  if (!results.length) {
    const cell = $('all').insertRow().insertCell()
    cell.colSpan = visible.length + 1
    cell.textContent = showAll ? 'No package found. Try another spelling.' : 'No popular app found. Tick Show all to include libraries and other packages.'
    if (valid(query) && manager !== 'special') fallback(cell, query, manager)
  }
  $('prev').disabled = !page
  $('next').disabled = (page + 1) * 12 >= results.length
  text('pagination', page + 1 + ' / ' + Math.max(1, Math.ceil(results.length / 12)))
}
$('filter').oninput = () => {
  page = 0
  catalog()
}
$('sort').onchange = () => {
  const old = new Map(
    all('#all tr').map((row) => [row.firstChild.textContent, row.getBoundingClientRect().top]),
  )
  page = 0
  catalog()
  if (!noMotion())
    for (const row of all('#all tr')) {
      const top = old.get(row.firstChild.textContent)
      enter(row, 0, top == null ? ($('sort').value === 'za' ? 8 : -8) : top - row.getBoundingClientRect().top)
    }
}
for (const id of ['prev', 'next'])
  $(id).onclick = () => {
    page += id === 'prev' ? -1 : 1
    catalog()
    $('filter').focus()
    enter($('all'), id === 'prev' ? -10 : 10, 0)
  }
const selections = structuredClone(data.presets)
function kits() {
  $('kits').replaceChildren()
  for (const [name, apps] of Object.entries(data.presets)) {
    const kit = el('div', null, 'kit panel'),
      line = el('div', null, 'line'),
      command = el('code'),
      notes = el('div')
    const cp = button('Copy command', () => copy(command.textContent), 'copy')
    const details = el('details')
    const summary = el('summary')
    details.append(summary)
    details.ontoggle = () => {
      if (details.open) enter(details, 0, 4)
    }
    line.append(el('h2', title(name)), cp)
    kit.append(line)
    const add = button('Add to list', () =>
      change([...list, ...selections[name]], 'Added ' + name + ' selection'),
    )
    function preview() {
      const selected = selections[name]
      summary.textContent = 'Customize · ' + selected.length + ' of ' + apps.length + ' apps'
      cp.disabled = add.disabled = !selected.length
      notes.hidden = true
      if (!selected.length) {
        command.textContent = 'Select an app to preview'
        return
      }
      const p = makePlan('install', selected, null, target.value, [], [], interactive())
      cp.disabled = p.blocked
      command.textContent = p.output || 'Review unmapped packages'
      notices(notes, p)
    }
    for (const app of apps)
      details.append(
        choice(app, selections[name].includes(app), (v) => {
          selections[name] = v ? [...selections[name], app] : selections[name].filter((a) => a !== app)
          preview()
        }),
      )
    kit.append(command, notes, details, add)
    preview()
    $('kits').append(kit)
  }
}
function openDrawer(name) {
  if (!drawer.open) {
    $('toast').hidden = true
    drawer.showModal()
    enter($('contents'))
  }
  text('drawerTitle', name)
  $('contents').replaceChildren()
}
$('dismiss').onclick = () => drawer.close()
drawer.addEventListener('close', () => {
  if (drawer.contains($('toast'))) {
    $('toast').hidden = true
    document.body.append($('toast'))
  }
})
drawer.onclick = (e) => {
  if (e.target === drawer) {
    const r = drawer.getBoundingClientRect()
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      drawer.close()
  }
}
$('history').onclick = () => {
  openDrawer('Command history')
  const c = $('contents')
  c.append(el('p', 'The last 20 commands copied from Translate stay in this browser.'))
  if (!recent.length) c.append(el('p', 'Copy a translation to start your history.'))
  for (const item of recent) {
    const pair = el('div', null, 'pair')
    pair.append(
      button(
        item.line,
        () => {
          drawer.close()
          show('translator')
          input.value = item.line
          setTarget(item.target)
        },
        null,
        'grow',
      ),
      el('small', label(item.target)),
    )
    c.append(pair)
  }
  if (recent.length)
    c.append(
      button('Clear history', () => {
        const old = recent
        recent = []
        save('history', recent)
        $('history').onclick()
        notify('History cleared', () => {
          recent = old
          save('history', recent)
          $('history').onclick()
        })
      }),
    )
}
function move(i, j) {
  if (i === j || j < 0 || j >= list.length) return
  const next = list.slice()
  next.splice(j, 0, next.splice(i, 1)[0])
  change(next, 'List reordered')
  const r = all('.stack .pair')[j]
  enter(r, 0, i > j ? 8 : -8)
  r?.querySelector('button')?.focus({ preventScroll: true })
}
function handle(row, i) {
  const b = button('Drag ' + list[i] + ' to reorder', () => {}, 'grip', 'handle')
  b.onkeydown = (e) => {
    if (['ArrowUp', 'ArrowDown'].includes(e.key)) {
      e.preventDefault()
      move(i, i + (e.key === 'ArrowUp' ? -1 : 1))
    }
  }
  b.onpointerdown = (e) => {
    if (!e.isPrimary || e.button !== 0) return
    b.setPointerCapture(e.pointerId)
    const rects = all('.stack .pair').map((x) => x.getBoundingClientRect())
    drag = { id: e.pointerId, y: e.clientY, rects }
  }
  b.onpointermove = (e) => {
    if (drag?.id !== e.pointerId) return
    const delta = e.clientY - drag.y
    row.classList.add('dragging')
    row.style.transform = 'translateY(' + delta + 'px)'
  }
  b.onlostpointercapture = b.onpointercancel = () => {
    drag = null
    row.classList.remove('dragging')
    row.style.transform = ''
  }
  b.onpointerup = (e) => {
    if (drag?.id !== e.pointerId) return
    const dest = drag.rects.findIndex((r) => e.clientY < r.bottom)
    b.onpointercancel()
    move(i, dest < 0 ? list.length - 1 : dest)
  }
  return b
}
function basket() {
  openDrawer('My list')
  const c = $('contents'),
    dest = el('select')
  dest.id = 'listTarget'
  dest.setAttribute('aria-label', 'List target')
  populate(dest)
  const top = el('div', null, 'line controls')
  top.append(
    dest,
    button('Import JSON', () => $('upload').click()),
    button('Catalog', () => {
      drawer.close()
      show('catalog')
    }),
  )
  c.append(top)
  if (!list.length) {
    c.append(
      el('p', 'Tick apps in Catalog or add a preset. You can also import a DistroBridge JSON profile.'),
    )
    return
  }
  const p = makePlan('install', list, null, target.value, [], [], interactive())
  const preview = el('code', p.output || 'Check the missing packages below', 'preview')
  const notes = el('div')
  notices(notes, p)
  c.append(preview, notes)
  const actions = el('div', null, 'operations'),
    cp = button('Copy command', () => copy(p.output), null, 'primary'),
    sh = button('Save script', () => script(p))
  sh.disabled = cp.disabled = p.blocked
  actions.append(
    cp,
    sh,
    button('Export JSON', () =>
      download('apps.json', JSON.stringify({ version: 1, source: 'manual', apps: list }, null, 2)),
    ),
    button('Clear', () => change([], 'List cleared')),
  )
  const stack = el('div', null, 'stack')
  c.append(actions, stack)
  list.forEach((app, i) => {
    const row = el('div', null, 'pair'),
      up = button('Move ' + app + ' up', () => move(i, i - 1), 'up'),
      down = button('Move ' + app + ' down', () => move(i, i + 1), 'down')
    up.disabled = i === 0
    down.disabled = i === list.length - 1
    row.append(
      handle(row, i),
      el('code', app),
      up,
      down,
      button(
        'Remove ' + app,
        () =>
          change(
            list.filter((x) => x !== app),
            app + ' removed',
          ),
        'close',
      ),
    )
    stack.append(row)
  })
}
$('upload').onchange = async (e) => {
  const file = e.target.files[0]
  if (!file) return
  try {
    if (file.size > 65536) throw Error('Profile exceeds 64 KiB.')
    const items = profile(await file.text())
    change(items, 'Profile loaded')
  } catch (err) {
    notify(err instanceof SyntaxError ? 'Invalid JSON. Choose a DistroBridge profile.' : err.message)
  }
  e.target.value = ''
}
$('basket').onclick = $('openList').onclick = basket
const topics = ['All topics', 'Package management', 'Services', ...Object.keys(general)]
for (const topic of topics) $('category').append(new Option(topic, topic))
function guide() {
  const dest = target.value,
    m = data.targets[dest],
    idx = Object.keys(managers).indexOf(m),
    destinations = guideCompare ? selectedTargets(comparisons, dest) : [dest],
    profile = rules.distros[dest]
  const query = $('searchGuide').value.toLowerCase().trim()
  text('compareGuide', guideCompare ? 'Show ' + label(dest) : 'Compare all')
  text(
    'guidance',
    (profile?.note || guideHelp[m] || rules.matched) +
      ' Examples assume standard tools and service names. Check optional utilities, privileges and paths before running commands.',
  )
  $('inspect').replaceChildren()
  if (profile?.inspect) example($('inspect'), 'Inspect first', profile.inspect)
  const editions = { qubes: ['qubes-debian', 'qubes-fedora'], slax: ['slax-debian', 'slax-slackware'] }[
    dest
  ]
  for (const k of editions || []) $('inspect').append(button(label(k), () => setTarget(k)))
  if (m === 'special')
    $('inspect').append(
      el(
        'p',
        'Host package conversion is unavailable here. Compare a supported guest, container or edition with Choose.',
      ),
    )
  if (idx >= 5 && m !== 'special')
    $('inspect').append(
      el(
        'p',
        'Supported examples include ' +
          Object.keys(rules.extra[m]).slice(0, 8).join(', ') +
          '. Check the destination’s package index before using these previews.',
      ),
    )
  const lessons = $('lessons')
  lessons.replaceChildren()
  const groups = new Map()
  $('topicLinks').replaceChildren()
  let count = 0
  function example(container, name, command) {
    const line = el('div', null, 'cmd')
    if (name) line.append(el('small', name))
    if (command) line.append(el('code', command), copyBtn(command))
    else line.append(el('span', 'No direct equivalent. Check the distribution notes.', 'missing'))
    container.append(line)
  }
  const guideRows = guides.map(([name, ...commands], i) => {
    const byTarget = destinations.map((key) => {
      const family = data.targets[key],
        index = Object.keys(managers).indexOf(family)
      const op = ['install', 'remove', 'search', 'refresh', 'update', 'info', 'list-installed'][i]
      if (rules.limits[key]?.includes(op)) return ''
      if (i === 4 && ['tumbleweed', 'opensuse-tumbleweed'].includes(key))
        return 'zypper refresh && zypper dup'
      if (index < 5) {
        if (
          i >= 18 &&
          [
            'antix',
            'devuan',
            'artix',
            'mx',
            'tails',
            'qubes-debian',
            'qubes-fedora',
            'peppermint',
          ].includes(key)
        )
          return ''
        return commands[index]
      }
      if (!op) return ''
      const desktop = family === 'flatpak',
        app = desktop ? 'firefox' : 'git'
      const cmd = data.commands[family][op]?.[0]
      if (!cmd) return ''
      const pkg = op === 'search' ? app : native(app, key, op)
      return ['refresh', 'update', 'list-installed'].includes(op) ? cmd : pkg ? cmd + ' ' + pkg : ''
    })
    return [i < 18 ? 'Package management' : 'Services', name, byTarget, true]
  })
  for (const [topic, task, commands, specific, help] of [
    ...guideRows,
    ...Object.entries(general).flatMap(([key, entries]) =>
      entries.map(([task, cmd, help]) => [key, task, [cmd], false, help]),
    ),
  ]) {
    if ($('category').selectedIndex && $('category').value !== topic) continue
    if (
      specific &&
      !commands.some(Boolean) &&
      (idx >= 5 ||
        [
          'antix',
          'devuan',
          'artix',
          'mx',
          'tails',
          'qubes-debian',
          'qubes-fedora',
          'peppermint',
          'neon',
          'nobara',
          'parrot',
        ].includes(dest))
    )
      continue
    if (!specific && m === 'special') continue
    if (![topic, task, help, ...commands].join(' ').toLowerCase().includes(query)) continue
    const d = el('details')
    d.append(el('summary', task))
    d.open = ++count <= 2
    if (!specific) {
      d.append(
        el(
          'small',
          help || (topic === 'Additional package tools'
            ? 'Requires the named tool or distribution.'
            : topic === 'Systemd and logs'
              ? 'Requires a systemd host. Alpine usually uses OpenRC.'
              : 'Shared Linux example. Availability and flags vary by tool.'),
        ),
      )
      example(d, '', commands[0])
    } else {
      for (const [i, k] of destinations.entries()) example(d, label(k), commands[i])
      if (topic === 'Services')
        d.append(
          el(
            'small',
            'Uses SSH as an example. Verify the local service name. Stopping or restarting SSH can interrupt remote access.',
          ),
        )
      if ([1, 4, 16].includes(guides.findIndex((r) => r[0] === task)))
        d.append(
          el(
            'small',
            'Changes installed software. Check the package source and review dependencies first.',
          ),
        )
    }
    if (!groups.has(topic)) {
      const group = el('details', null, 'guideGroup')
      group.append(el('summary', topic))
      group.open = !!query || !!$('category').selectedIndex
      lessons.append(group)
      groups.set(topic, group)
    }
    groups.get(topic).append(d)
  }
  for (const [topic, group] of groups) {
    const heading = group.firstChild
    heading.textContent = topic + ' · ' + (group.childElementCount - 1)
    if (groups.size > 1) $('topicLinks').append(button(topic, () => {
      group.open = true
      heading.focus({ preventScroll: true })
      heading.scrollIntoView({ block: 'start' })
    }))
  }
  text(
    'guideTitle',
    m === 'special' && !guideCompare
      ? label(dest) + ' · Platform guide'
      : count + ' tasks · ' + label(dest),
  )
  if (!count && m !== 'special')
    lessons.append(el('p', 'Try a shorter search or choose All topics.', 'note'))
}
$('compareGuide').onclick = () => {
  guideCompare = !guideCompare
  guide()
}
$('searchGuide').oninput = () => {
  changeRoute('guide', true)
  guide()
}
$('category').onchange = guide

function setupInventory() {
  let report, matches = [], offset = 0, revision = 0
  const selected = new Set(), size = 30
  const source = $('inventorySource'), filter = $('inventoryMatch'), search = $('inventorySearch')
  const rows = $('inventoryRows'), parts = $('inventoryParts')
  const destination = $('inventoryTarget'), sort = $('inventorySort')
  populate(destination)
  destination.prepend(new Option('Any destination', ''))
  destination.value = ''
  const eligible = new Set()
  function updateDestination() {
    if (!report) return
    eligible.clear()
    const known = new Set(report.packages.filter(r => r.recognized).map(r => r.portable))
    for (const id of known) if (inventoryPortable(id,destination.value)) eligible.add(id)
    for (const id of selected) if (!eligible.has(id)) selected.delete(id)
    const count = report.packages.filter(r => eligible.has(r.portable)).length
    text('inventoryPortability', destination.value
      ? count+' of '+report.packages.length+' records mapped to '+label(destination.value)+' · '+eligible.size+' unique IDs'
      : 'Choose a destination to check portability before exporting.')
    filterRows()
  }
  destination.onchange = updateDestination
  sort.onchange = filterRows
  function selection() {
    parts.replaceChildren()
    $('inventoryExport').disabled = $('inventoryNone').disabled = !selected.size
    text('inventoryExport', 'Export profile · ' + selected.size)
    for (const box of rows.querySelectorAll('input:enabled')) box.checked = selected.has(box.value)
  }
  function render() {
    rows.replaceChildren()
    const slice = matches.slice(offset, offset + size)
    for (const r of slice) {
      const row = el('label'), box = el('input')
      box.type = 'checkbox'
      box.disabled = !eligible.has(r.portable)
      box.value = r.portable || ''
      box.onchange = () => {
        if (box.checked) selected.add(r.portable)
        else selected.delete(r.portable)
        selection()
      }
      const item = el('span')
      item.append(el('strong', r.name), el('small', [r.version || 'Version unknown', r.architecture, r.source].filter(Boolean).join(' · ')))
      const detail = el('span')
      detail.append(el('span', r.category), el('small', 'Install reason · ' + r.reason))
      row.append(box, item, detail, el('code', !r.recognized ? 'Unmapped' : box.disabled ? r.portable+' · No target match' : r.portable))
      rows.append(row)
    }
    if (!matches.length) rows.append(el('p', 'No matches. Try a different source or search.'))
    text('inventoryCount', matches.length ? (offset+1) + '–' + (offset+slice.length) + ' of ' + matches.length : '0 packages')
    $('inventoryBack').disabled = !offset
    $('inventoryNext').disabled = offset + size >= matches.length
    $('inventorySelect').disabled = !matches.some(r => eligible.has(r.portable))
    selection()
  }
  function filterRows() {
    if (!report) return
    const query = search.value.trim().toLowerCase()
    matches = report.packages.filter(r =>
      (!source.value || r.source === source.value) &&
      (filter.value === 'all' || r.recognized === (filter.value === 'recognized')) &&
      [r.name, r.portable, r.category].join(' ').toLowerCase().includes(query))
    if (sort.value !== 'original') {
      const key = sort.value
      matches.sort((a,b) => a[key].localeCompare(b[key]) || a.name.localeCompare(b.name))
    }
    offset = 0
    render()
  }
  function clear() {
    revision++
    report = null
    matches = []
    selected.clear()
    rows.replaceChildren()
    parts.replaceChildren()
    source.replaceChildren(new Option('All sources', ''))
    filter.value = 'all'
    eligible.clear()
    text('inventoryPortability','')
    search.value = ''
    for (const id of ['inventoryFacts','inventorySystem','inventoryMessage','inventoryWarnings','inventoryCount']) text(id,'')
    $('inventoryClear').hidden = $('inventoryResults').hidden = true
    selection()
  }
  $('copyScan').onclick = () => copy($('scanExample').textContent)
  $('inventoryOpen').onclick = () => $('inventoryFile').click()
  $('inventoryClear').onclick = clear
  $('inventoryFile').onchange = async e => {
    const file = e.target.files[0]
    e.target.value = ''
    if (!file) return
    clear()
    const current = revision
    try {
      if (file.size > inventoryLimit) return text('inventoryMessage','Inventory exceeds 16 MiB. Scan one manager at a time.')
      const bytes = await file.arrayBuffer()
      if (current !== revision) return
      report = parseInventory(new TextDecoder('utf-8',{fatal:true}).decode(bytes))
    } catch {
      if (current === revision) text('inventoryMessage','Invalid inventory. Open a JSON inventory created by the CLI.')
      return
    }
    const sys = report.system
    text('inventorySystem',[sys.name || sys.id || 'Unknown system', sys.version, sys.flavor, sys.architecture].filter(Boolean).join(' · '))
    for (const [k,v] of Object.entries(sys)) {
      $('inventoryFacts').append(el('dt', k.replace('_',' ')),el('dd', String(v ?? 'Unknown')))
    }
    for (const warning of report.warnings) $('inventoryWarnings').append(el('li',warning))
    for (const key of report.sources) source.add(new Option(key,key))
    const count = report.packages.filter(r => r.recognized).length
    text('inventoryMessage', count + ' recognized · ' + (report.packages.length-count) +
      ' unmapped · ' + report.warnings.length + (report.warnings.length === 1 ? ' warning.' : ' warnings.') +
      (report.warnings.some(w=>w.includes('duplicate')) ? ' Review duplicate records in scan warnings.' : ' Only recognized IDs can be exported.'))
    $('inventoryClear').hidden = $('inventoryResults').hidden = false
    updateDestination()
  }
  source.onchange = filter.onchange = search.oninput = filterRows
  $('inventoryBack').onclick = () => { offset -= size; render() }
  $('inventoryNext').onclick = () => { offset += size; render() }
  $('inventorySelect').onclick = () => {
    for (const r of matches) if (eligible.has(r.portable)) selected.add(r.portable)
    selection()
  }
  $('inventoryNone').onclick = () => { selected.clear(); selection() }
  $('inventoryExport').onclick = () => {
    const docs = inventoryProfiles(selected,destination.value)
    if (docs.length === 1) return download('apps.json',docs[0])
    parts.replaceChildren(el('p','Download each profile separately.'))
    docs.forEach((body,i) => {
      const name = i ? 'apps.part'+String(i+1).padStart(3,'0')+'.json' : 'apps.json'
      parts.append(button(name, () => download(name,body)))
    })
  }
}
setupInventory()

const pages = {
  translator: ['Package translator', 'Translate Linux package commands across distributions.'],
  catalog: ['Package catalog', 'Select apps to build a portable installation list.'],
  presets: ['Starter presets', 'Pick a distribution and customize the apps in each kit.'],
  guide: ['Command guide', 'Find a Linux task and compare commands across distributions.'],
  inventory: ['System inventory', 'Review installed software and choose apps to take to another PC.'],
}
function indicate() {
  const b = document.querySelector('nav [aria-pressed=true]')
  if (!b) return
  const indicator = $('indicator')
  indicator.style.width = '100px'
  indicator.style.transform = 'translateX(' + b.offsetLeft + 'px) scaleX(' + b.offsetWidth / 100 + ')'
  indicator.style.transformOrigin = 'left'
}
function show(name, navigate = true) {
  if (navigate) changeRoute(name)
  document.title = pages[name][0] + ' · DistroBridge'
  const delta = Object.keys(pages).indexOf(name) - Object.keys(pages).indexOf(view)
  view = name
  for (const key of Object.keys(pages)) $(key).hidden = key !== name
  for (const b of all('nav button')) b.setAttribute('aria-pressed', String(b.dataset.view === name))
  document.querySelector('h1').textContent = pages[name][0]
  text('subtitle', pages[name][1])
  $('openInventory').hidden = name !== 'translator'
  if (name === 'catalog') catalog()
  if (name === 'presets') kits()
  if (name === 'guide') guide()
  if (name === 'translator') update()
  indicate()
  if (delta) {
    window.scrollTo(0, 0)
    enter($(name), Math.sign(delta) * 12, 0)
  }
}
for (const b of all('nav button')) {
  b.prepend(icon(b.dataset.view))
  b.onclick = () => show(b.dataset.view)
}
window.onresize = indicate
document.fonts.ready.then(indicate)
const fine = matchMedia('(hover:hover) and (pointer:fine)')
document.addEventListener('pointermove', (e) => {
  if (!fine.matches || noMotion()) return
  const card = e.target.closest('.kit')
  if (card) {
    const r = card.getBoundingClientRect()
    card.style.setProperty('--x', e.clientX - r.left + 'px')
    card.style.setProperty('--y', e.clientY - r.top + 'px')
  }
})
const magnetic = $('copy')
magnetic.onpointermove = (e) => {
  if (!fine.matches || noMotion() || magnetic.disabled) return
  const r = magnetic.getBoundingClientRect()
  magnetic.style.translate =
    (e.clientX - r.left - r.width / 2) * 0.035 + 'px ' + (e.clientY - r.top - r.height / 2) * 0.08 + 'px'
}
magnetic.onpointerleave = () => (magnetic.style.translate = '')
landscape()
setTarget(read('target', 'arch'), false)
route()
