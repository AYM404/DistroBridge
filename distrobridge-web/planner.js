function unpack(data) {
  const families = Object.keys(data.reverse)
  data.catalog=Object.create(null)
  for (const [app,mask,...other] of data.rows){
    const names={}
    for (let i=0;i<families.length;i++)if(mask&(1<<i))names[families[i]]=app
    for(let n=0;n<other.length;n+=2) names[families[other[n]]]=other[n+1]
    data.catalog[app]=names
    for (const [manager,name] of Object.entries(names))
      if(!Object.hasOwn(data.reverse[manager],name))data.reverse[manager][name]=app
  }
  const key=i=>data.rows[i][0]
  data.matched=data.matched.map(key)
  for(const release of Object.values(data.releases))release.missing=release.missing.map(key)
  data.commands=data.rules.commands
  data.verbs=data.rules.verbs
  data.popularity=data.popularity.map(key)
  delete data.rows
}
unpack(data)
const managers = data.rules.managers
const families = ['ubuntu', 'fedora', 'arch', 'tumbleweed', 'alpine']
const has = (o, k) => Object.hasOwn(o, k)
const valid = (s) => typeof s === 'string' && /^[a-z0-9][a-z0-9+._-]{0,126}$/i.test(s)
const matched = new Set(data.matched)
const snapshots = Object.fromEntries(
  Object.entries(data.releases).map(([k, v]) => [k, { ...v, missing: new Set(v.missing) }]),
)
function snapshot(target) {
  return snapshots[rules.verifiedAliases[target] || target]
}
function installRoute(app, target, action) {
  if (!['install', 'upgrade-install'].includes(action)) return null
  if (['arch','pacman'].includes(target)) return get(rules.installRoutes.pacman, app)
  if (['ubuntu', 'ubuntu-24.04'].includes(target)) return get(rules.installRoutes.ubuntu, app)
  return null
}
function native(app, target, action = 'install') {
  if (!has(data.catalog, app)) return null
  const manager = data.targets[target],
    release = snapshot(target)
  const provider = installRoute(app, target, action)
  if (provider) return provider[0]
  const collection=rules.installSets[manager]?.[app]
  if(collection)return ['install','upgrade-install'].includes(action)?collection.join(' '):null
  const bundle = rules.bundles[manager]?.[app]
  if (bundle) return ['install', 'upgrade-install', 'info'].includes(action) ? bundle : null
  if (rules.extra[manager]) return rules.extra[manager][app] || null
  if (release?.missing.has(app)) return null
  if (app === 'build-essential' && manager === 'dnf') return rules.groupDNF
  return (
    rules.aliasPackages[manager]?.[app] ||
    release?.overrides[app] ||
    data.variants[target]?.[app] ||
    data.catalog[app][manager] ||
    null
  )
}
function suggest(name, source) {
  if (name.length > 48) return ''
  for (let i = 1; i < name.length; i++) {
    const swapped = name.slice(0, i - 1) + name[i] + name[i - 1] + name.slice(i + 1)
    if (swapped !== name && has(source, swapped)) return swapped
  }
  if (name.length >= 5)
    for (const candidate of Object.keys(source)) {
      if (
        !candidate.startsWith(name.slice(0, 4)) ||
        Math.abs(candidate.length - name.length) > 1 ||
        candidate === name
      )
        continue
      const [short, long] = [candidate, name].sort((a, b) => a.length - b.length)
      if (short.length === long.length && [...short].filter((v, i) => v !== long[i]).length === 1)
        return candidate
      for (let i = 4; i < long.length; i++)
        if (long.slice(0, i) + long.slice(i + 1) === short) return candidate
    }
  return ''
}
const rules = data.rules
const get = (obj, key) => (obj && has(obj, key) ? obj[key] : undefined)
function fail(code, token) {
  throw Object.assign(new Error(rules.errors[code] + ': ' + token), { code })
}
function tokenize(line) {
  if (line.length > 8192) fail('LIMIT', '8192 characters')
  const tokens = []
  let word = '',
    quote = ''
  line = line.trim().replace(/\\\r?\n/g,'').replace(/^run[ \t]+/i,'')
  for (let i = 0; i < line.length; i++) {
    const c = line[i]
    if (/[\r\n]/.test(c)) fail('UNSUPPORTED_SYNTAX', 'multiple lines need backslash continuations')
    if (/[$\x60\\<>()]/.test(c))
      fail(
        'UNSUPPORTED_SYNTAX',
        ({
          '<': 'redirect or heredoc',
          '>': 'redirect',
          $: 'variable or substitution',
          '\x60': 'backtick',
          '\\': 'escape',
        }[c] || 'subshell') +
          ' ' +
          c,
      )
    if (quote) {
      if (c === quote) quote = ''
      else word += c
    } else if (c === '"' || c === "'") {
      if (['-o','--option'].includes(tokens.at(-1)) && word.endsWith('='))
        fail('NO_EQUIVALENT',tokens.at(-1)+' '+rules.refuseFlags.apt['-o'])
      if (word || line[i + 1] === c) fail('UNSUPPORTED_SYNTAX', 'embedded or empty quotes')
      quote = c
    } else if (/[;&|\s]/.test(c)) {
      if (word) tokens.push(word)
      word = ''
      if (c === ';') tokens.push(c)
      else if (c === '&' || c === '|') {
        if (line[++i] !== c) fail('UNSUPPORTED_SYNTAX', c === '|' ? 'pipe |' : 'background &')
        tokens.push(c + c)
      }
    } else word += c
  }
  if (quote) fail('UNSUPPORTED_SYNTAX', 'unclosed quote ' + quote)
  if (word) tokens.push(word)
  return tokens
}
function parseSegment(words, manager, before, reviewed) {
  const notes = [],
    flags = [],
    options = [],
    names = []
  if (['sudo', 'doas'].includes(words[0]?.toLowerCase())) {
    notes.push(words.shift() + ' omitted. Administrative privileges may be required.')
    while (words[0]?.startsWith('-')) {
      const option = words.shift()
      if (rules.wrapperValues.includes(option)) {
        if (!words.length || !/^[\w.-]+$/.test(words.shift()))
          fail('INVALID_ARGUMENT', option + ' needs a user or group')
      } else if (!rules.wrapperOptions.includes(option)) fail('UNKNOWN_FLAG', option)
    }
  }
  if (!words.length) fail('INVALID_ARGUMENT', 'missing command after ' + (before || 'prompt'))
  const binary = words.shift().toLowerCase(),
    source = get(rules.aliases, binary) || binary
  const extraNote=get(rules.sourceNotes,binary+' '+words[0])
  if(extraNote)notes.push(extraNote)
  if(binary==='rm'){
    if(words.length===2 && words[0]==='-rf' && words[1]==='/var/lib/apt/lists/*') {
      if(reviewed || !before || manager!=='apk')
        return {source:'apt',action:'index-clean',names,notes:[rules.notes['index-'+manager] || rules.notes['index-other']],options,before}
      notes.push(rules.notes['index-clean'])
    }
    if(words.length===2&&words[0]==='-rf'&&has(rules.cleanupPaths,words[1]))
      return {source:rules.cleanupPaths[words[1]],action:'clean-cache',names,notes,options,before}
    fail('UNKNOWN_MANAGER','rm (only documented cache directories are recognized)')
  }
  for (const [family, forms] of Object.entries(rules.direct)) {
    if(!has(forms,binary) && !Object.keys(forms).some(x=>x.startsWith(binary+' ')))continue
    if (binary === 'xbps-install' && words.some(x => ['-y','--yes'].includes(x))) {
      words = words.filter(x => !['-y','--yes'].includes(x))
      notes.push('Automatic confirmation omitted. Review prompts at the destination.')
    }
    const key=binary+' '+words[0]
    let op=get(forms,binary)
    if(has(forms,key)){op=forms[key]; words.shift()}
    if(!op)fail(words[0]?.startsWith('-')?'UNKNOWN_FLAG':'UNKNOWN_OPERATION',binary+' '+(words[0]||'(missing operation)'))
    const lookup=Object.fromEntries(Object.entries(rules.extra[family]).map(([k,v])=>[v.toLowerCase(),k]))
    for(const arg of words){
      if (!has(lookup,arg.toLowerCase())) {
        const hint = manager === 'apt' && get(rules.installHints, arg.toLowerCase())
        fail(arg.startsWith('-')?'UNKNOWN_FLAG':'UNKNOWN_PACKAGE',hint ? arg+' '+hint : arg)
      }
      names.push(lookup[arg.toLowerCase()])
    }
    return {source:family,action:op,names,notes,options,before}
  }
  const verbs = get(rules.verbs, source)
  if(!verbs&&!rules.recognised.includes(binary))fail('UNKNOWN_MANAGER',binary)
  if (!verbs)
    fail(
      rules.recognised.includes(binary) ? 'UNSUPPORTED_MANAGER' : 'UNKNOWN_MANAGER',
      binary +
        (['pip', 'pip3', 'npm', 'gem', 'yarn', 'cargo'].includes(binary)
          ? '. This is not a system package manager'
          : '') +
        '. Use APT, DNF, Pacman, Zypper or APK.',
    )
  const pair=words.slice(0,2).join(' ').toLowerCase()
  if(source==='dnf' && has(rules.groupForms,pair)) words.splice(0,2,rules.groupForms[pair])
  else if(words.length>=2&&has(verbs,pair))words.splice(0,2,pair)
  let action = ''
  for (const word of words) {
    const key = source === 'pacman' ? word : word.toLowerCase()
    if (!action && has(verbs, key)) {
      if (
        (binary === 'apt-cache' && !['show', 'search'].includes(key)) ||
        (binary === 'apt-get' && ['show', 'search', 'list'].includes(key))
      )
        fail('UNKNOWN_OPERATION', binary + ' ' + word)
      action = verbs[key]
    } else if(source==='apt' && manager==='pacman' && ['-f','--fix-broken'].includes(word))
      fail('NO_EQUIVALENT',word+' '+rules.notes.repair)
    else if (get(rules.refuseFlags[source],word))fail('NO_EQUIVALENT',word+' '+rules.refuseFlags[source][word])
    else if (has(rules.flags[source], word)) flags.push(word)
    else if (word.startsWith('-')) {
      const flag = word === '--update' && words.includes('--snapshot') ? '--snapshot' : word
      const hint = source === 'apt' && get(rules.flagHints, flag)
      fail('UNKNOWN_FLAG', hint ? word+' '+hint : word)
    }
    else if (!action) fail('UNKNOWN_OPERATION', binary + ' ' + word)
    else if (source==='apk' && action==='remove' && /^\.[a-z]/i.test(word))
      fail('NO_EQUIVALENT',word+' '+rules.notes['apk-virtual'])
    else if (action==='group-remove') {
      if(manager!=='dnf'||!rules.groupNames.includes(word.toLowerCase())||names.length)
        fail('NO_EQUIVALENT',binary+' group remove '+word+'. '+rules.notes.groupOnly)
      names.push('development-tools')
    }
    else if (source==='apt' && word.endsWith(':i386')) fail('NO_EQUIVALENT',word+' '+rules.notes.multiarch)
    else if (word.includes('*')) fail('INVALID_ARGUMENT',word+' '+rules.notes.wildcard)
    else if (/^(\.{0,2}\/)|\.(deb|rpm|apk|pkg\.tar\.zst)$/.test(word)) fail('LOCAL_FILE', word)
    else if (/[=<>]|-\d+\.\d/.test(word) && !rules.literalVersions?.includes(word.toLowerCase()))
    {
      const vendor = Object.keys(rules.vendors).find(k=>word.startsWith(k+'=')||word.startsWith(k+'-'))
      fail('VERSION_PIN',word+(vendor?' '+rules.notes.versionVendor+' '+rules.vendors[vendor]:''))
    }
    else if (word.startsWith('@') || word.includes(' ') || action === 'group-install') {
      if (
        source !== 'dnf' ||
        !rules.groupNames.includes(
          word.toLowerCase(),
        ) ||
        !['install', 'group-install'].includes(action)
      )
        fail('GROUP', word)
      action = 'group-install'
      names.push('build-essential')
    } else if (!valid(word)) fail('INVALID_ARGUMENT', word)
    else names.push(word.toLowerCase())
  }
  if (!action) fail('UNKNOWN_OPERATION', binary + ' needs an operation')
  let refreshFirst = false
  if (action==='group-remove') {
    if(!names.length) fail('NO_EQUIVALENT',rules.notes.groupOnly)
    names.length=0
  }
  if (source==='apk' && action==='update' && names.length) fail('NO_EQUIVALENT',rules.notes['apk-upgrade'])
  if (source==='apt') {
    if (flags.includes('--purge')) {
      if (action==='remove') action='purge'
      else if(action==='install' && reviewed) notes.push(rules.notes['purge-install'],rules.notes['purge-scope'])
      else if(action!=='purge') fail('UNKNOWN_FLAG','--purge')
    }
    if(flags.includes('--auto-remove') || flags.includes('--autoremove')) {
      if(!['remove','purge'].includes(action)) fail('NO_EQUIVALENT',rules.notes.removalOnly)
      action=action==='purge'?'recursive-remove':'remove-deps'
    }
  }
  for (const word of flags) {
    if(source==='apt' && ['--purge','--auto-remove','--autoremove'].includes(word)) continue
    const flag = rules.flags[source][word]
    if (flag.action && flag.action !== action) fail('UNKNOWN_FLAG', word)
    if (flag.replace) {
      action = flag.replace
      continue
    }
    if (flag.managers && !flag.managers.includes(manager))
      fail('NO_EQUIVALENT', word+' requires matching refresh or upgrade behavior.')
    if (source==='apk' && word==='--no-network' && manager!=='apk') {
      notes.push(rules.notes['offline-remove'])
      continue
    }
    if (manager === 'apt' && source === 'apk' && ['--update','--upgrade','-U'].includes(word)) {
      refreshFirst ||= word !== '--upgrade'
      notes.push('Verify the APT install policy. '+flag.note)
      continue
    }
    const warning = flag.warnings?.[manager]
    if (warning) notes.push(rules.notes[warning])
    const option = flag.emit?.[manager]
    if (option && !options.includes(option)) options.push(option)
    notes.push(word + (option ? ' mapped to ' + option : ' ignored. ' + flag.note))
  }
  if (action === 'unsafe') fail('UNSAFE_REFRESH', 'pacman -Sy')
  if(action==='reinstall' && manager==='pacman') notes.push(rules.notes['arch-reinstall'])
  if(action==='clean-cache' && manager==='pacman') notes.push(rules.notes['pacman-cache'])
  if (action==='bare-list') fail('NO_EQUIVALENT', rules.notes[action])
  if (action === 'group-install' && names.length !== 1) fail('GROUP', 'use one development group')
  return { source, action, names, notes, options, before, refreshFirst }
}
const communityWarnings = new Set(Object.values(rules.aurCautions))
const levels=Object.fromEntries(Object.entries(rules.severity).flatMap(([level,keys])=>keys.map(k=>[rules.notes[k],level])))
function messages(notes,target){
  const tiers={warn:[],info:[],routine:[]}
  for(const s of new Set(notes)){
    if(s===rules.notes['purge-install']) continue
    let level=get(levels,s)||'info'
    if(s===rules.matched||s===rules.distros[target]?.note)level='routine'
    if(communityWarnings.has(s)||/^(Verify |Interpreting )|bundled in| is not in this tool| is absent from /.test(s)||s===rules.bundleNote)level='warn'
    tiers[level].push(s)
  }
  return tiers
}
function targetError(target){
  const family=target.split('-')[0]
  const releases=Object.keys(data.targets).filter(k=>k.startsWith(family+'-')&&/\d/.test(k[family.length+1]))
  return target+' is not a supported destination. Valid releases include '+(releases.length?releases:Object.keys(data.releases)).sort().join(', ')+'.'
}
function plan(line, target, interactive = false, reviewed = false) {
  const manager = get(data.targets, target)
  if (!manager) throw Object.assign(new Error(targetError(target)),{code:'UNSUPPORTED_TARGET'})
  let words = [],
    before = '',
    count = 0
  const parts = []
  for (const word of [...tokenize(line), '']) {
    if (!['&&', ';', '||', ''].includes(word)) {
      words.push(word)
      continue
    }
    const seg = parseSegment(words, manager, before, reviewed)
    if(rules.refreshIncluded.includes(manager)&&parts.at(-1)?.action==='refresh'&&before==='&&'&&['update','full'].includes(seg.action)&&parts.at(-1).before!=='||'){
      const prev=parts.pop()
      seg.before=prev.before
      seg.notes.unshift(...prev.notes)
    }
    count += seg.names.length
    if (count > 512) fail('LIMIT', '512 packages')
    if (
      manager === 'pacman' &&
      parts.at(-1)?.action === 'refresh' &&
      seg.action === 'install' &&
      ['&&', ';'].includes(before)
    ) {
      if (parts.at(-1).before === '||')
        fail('NO_EQUIVALENT', 'conditional refresh after || cannot be merged safely')
      const prev = parts.pop()
      seg.action = 'upgrade-install'
      seg.before = prev.before
      seg.notes.unshift(...prev.notes)
    }
    parts.push(seg)
    words = []
    before = word
  }
  const cleanup = parts.find(s=>s.action==='index-clean')
  if(cleanup && !data.commands[manager]['index-clean']){
    const {notes,source,action}=cleanup
    return {source,action,actions:parts.map(s=>s.action),manager,notes,messages:messages(notes,target),
      output:'',rows:[],community:'',blocked:true,error_code:'NO_EQUIVALENT',reason:notes[0]}
  }
  const results = parts.map(({ action, names, source, notes, options }) =>
    makePlan(
      action,
      names,
      action === 'group-install' ? 'apt' : source,
      target,
      notes,
      options,
      interactive, reviewed, line,
    ),
  )
  if (parts.some(seg => seg.refreshFirst)) {
    if (parts.length !== 1) fail('UNSUPPORTED_SYNTAX', 'Use an explicit refresh in a chain.')
    if (results[0].output)
      results[0].output = (interactive ? 'apt' : 'apt-get') + ' update && ' + results[0].output
  }
  const blocked = results.find((p) => p.blocked)
  const output = blocked
    ? ''
    : results
        .map((p, i) => {
          const chunk =
            (line.includes('&&')||parts.length>1) && p.output.includes('\n')
              ? parts[i].before==='||'?'( ' + p.output.replaceAll('\n', ' && ') + ' )':p.output.replaceAll('\n',' && ')
              : p.output
          return (i ? ' ' + parts[i].before + ' ' : '') + chunk
        })
        .join('')
  return {
    community: parts.length === 1 ? results[0].community : '',
    source: parts[0].source,
    actions:parts.map(seg=>seg.action),
    messages:messages(results.flatMap(p=>p.notes),target),
    manager,
    output,
    blocked: !!blocked,
    reason: blocked?.rows.find(r=>!r.pkg)?.reason || '',
    error_code: blocked?.error_code || '',
    action: parts.length === 1 ? parts[0].action : 'chain',
    rows: results.flatMap((p) => p.rows),
    notes: [...new Set(results.flatMap((p) => p.notes))],
  }
}
function makePlan(action, names, source, target, notes = [], options = [], interactive = false, reviewed = false, typed = 'This command') {
  const manager = data.targets[target]
  let steps = data.commands[manager][action]
  const approximation = rules.reviewed[manager]?.[action]
  if (!steps && reviewed && approximation) steps = [approximation]
  const guidance = rules.distros[target]?.note || ''
  if (manager === 'special' && action === 'install') steps = []
  if (!steps || rules.limits[target]?.includes(action))
    fail(
      'NO_EQUIVALENT',
      typed +
        ' has no exact equivalent on ' +
        target +
        '. ' +
        (action === 'refresh' && manager === 'pacman'
          ? 'Standalone refresh on Arch risks a partial upgrade.'
          : (rules.notes[action] || 'No supported target operation.')),
    )
  if (!snapshot(target)) notes.push(guidance || rules.matched)
  if (['update', 'full'].includes(action) && ['tumbleweed', 'opensuse-tumbleweed'].includes(target))
    steps = ['zypper refresh', 'zypper dup']
  if (action!=='index-clean' && rules.notes[action]) notes.push(rules.notes[action])
  if (rules.requiresNames.includes(action) && !names.length)
    fail('INVALID_ARGUMENT', 'This command needs a package such as git')
  if (action === 'search' && names.length !== 1) fail('INVALID_ARGUMENT', 'Search takes one keyword.')
  if (rules.noArgs.includes(action) && names.length)
    fail('INVALID_ARGUMENT', 'This command does not take ' + names[0])
  if (names.length > 512 || !names.every(valid))
    fail('INVALID_ARGUMENT', 'Use up to 512 plain package names.')
  const lookup = data.reverse[source] || data.catalog
  const series = (rules.verifiedAliases[target] || target).split('-')[0]
  const checks = rules.variableNames[snapshot(target) ? series : manager]
  const unique = new Set(names.map((n) => n.toLowerCase()))
  if (source === 'apt' && ['arch', 'pacman'].includes(target) && action === 'install' &&
      unique.size > 1 && unique.delete('apt-transport-https')) {
    notes.push(rules.archHttps)
  }
  const rows = [...unique].map((name) => {
    const alias = ['install','upgrade-install'].includes(action) && get(rules.installAliases[source],name)
    if(alias) notes.push('Interpreting '+name+'. '+alias[1])
    let app = alias ? alias[0] : has(lookup, name) ? (data.reverse[source] ? lookup[name] : name) : null
    let pkg = app ? native(app, target, action) : null
    const key = source === 'apk' && name === 'mandoc' ? 'apk:mandoc' : app
    const route = app && installRoute(key, target, action)
    if (route) pkg = route[0]
    if (route && rules.providerNotes[route[1]])
      notes.push('Verify '+pkg+'. '+rules.providerNotes[route[1]])
    if (action === 'install' || action === 'remove') {
      const routes = action === 'install' ? rules.releaseInstalls : rules.releaseRemovals
      const provider = get(routes[rules.verifiedAliases[target] || target]?.[source], name)
      if (provider) {
        app ||= name
        pkg = provider
        const check = get(rules.routeChecks, provider)
        if (check) notes.push('Verify '+provider+'. '+check)
      }
    }
    if (action === 'search' && rules.extra[manager]) pkg = name
    if (!pkg && action === 'search') {
      pkg = name
      notes.push('Using the original search term. No equivalent package was identified.')
    }
    if(!pkg && app && rules.gaps[manager]?.[app]) notes.push(name+' · '+rules.gaps[manager][app])
    if(!pkg && rules.installSets[manager]?.[app]) notes.push('This collection is split. Select individual packages explicitly.')
    if (rules.bundles[manager]?.[app])
      notes.push(pkg ? name + ' is bundled in ' + pkg + '.' : rules.bundleNote)
    if (manager !== 'special' && (matched.has(app) || !snapshot(target))) notes.push(rules.matched)
    const scope = get(rules.scopeChecks[manager],app)
    if(scope && pkg && ['install','upgrade-install','reinstall'].includes(action)) notes.push(rules.notes[scope])
    if (app && has(rules.notes, app) && ['install','upgrade-install','reinstall'].includes(action)) notes.push(rules.notes[app])
    if (app === 'build-essential' && manager === 'dnf' && !['install', 'group-install'].includes(action))
      fail('NO_EQUIVALENT', 'DNF development group requires explicit group operations.')
    if (['firefox', 'chromium'].includes(app) && target === 'ubuntu')
      notes.push('On Ubuntu this package may install a Snap.')
    if (name === 'firefox-esr' && pkg === 'firefox')
      notes.push('Verify the Firefox release channel. The destination package may not provide extended support.')
    if (app === 'firefox' && target === 'debian')
      notes.push('Debian uses the extended support release of Firefox.')
    if (name === 'docker' && source === 'apt') {
      if (['remove','purge','remove-deps','recursive-remove'].includes(action))
        fail(
          'AMBIGUOUS_PACKAGE',
          'Specify docker.io to remove Docker Engine. The name docker is ambiguous.',
        )
      notes.push('Interpreting docker as Docker Engine (docker.io). Check the original package name.')
    }
    if (!pkg && app && snapshot(target)?.missing.has(app))
      notes.push(name + ' is absent from the ' + target + ' repository snapshot.')
    if (name==='code' && app)notes.push('Interpreting code as '+app+'. Check the publisher.')
    if (app === 'obs-studio' && name === 'obs') notes.push('Interpreting obs as OBS Studio.')
    const hintText = !pkg && ['arch','ubuntu','ubuntu-24.04'].includes(target) && get(rules.installHints, name)
    let reason = '', suggestion = '', url = ''
    if (!pkg) {
      url = !app && get(rules.vendors,name) || ''
      reason = url ? 'third_party' : !app ? 'not_in_catalog' :
        snapshot(target)?.missing.has(app) ? 'absent_from_snapshot' : ''
      const guidance = hintText || get(rules.diagnostics,name)
      const recipe = target === 'arch' && action === 'install' && get(rules.aur, name)
      if (recipe) notes.push(name + ' · ' + rules.aurOnly + ': ' + recipe + '.')
      else if (url) notes.push(rules.catalogMessages.third_party.replace('{name}',name))
      else if (guidance) {
        notes.push(guidance)
        if (source === 'apt' && action === 'install' && name === 'build-essentials')
          suggestion = 'build-essential'
      }
      else if (!app) {
        if (/^(?:openjdk-[679]-|php5|python3\.[0-9]|nvidia-\d|oracle-java)/.test(name))
          notes.push(name+' · '+rules.catalogMessages.obsolete)
        else {
          suggestion = suggest(name, lookup)
          notes.push(name+' '+rules.catalogMessages.not_in_catalog.replace('{manager}',managers[source] || 'the source repository')+
            (suggestion?' Did you mean '+suggestion+'?':''))
        }
      }
    }
    return { name, app, pkg, reason, suggestion, url }
  })
  const versions = [...new Set(rows.filter(r => r.pkg && checks?.includes(r.app)).map(r => r.pkg))]
  if (versions.length) {
    const detail = versions.every(name => name.startsWith('python314'))
      ? '. Use python3.14 for these modules. The default python3 may differ.'
      : ' against the selected release.'
    notes.push('Verify ' + versions.join(', ') + detail)
  }
  const args = [...new Set(rows.flatMap((r) => r.pkg?.split(' ')||[]))]
  const blocked = rows.some((r) => !r.pkg)
  const output = blocked
    ? ''
    : steps
        .map((s) => {
          if (interactive)
            s = s.replace(/^apt-(get|cache) /, 'apt ').replace(/^apt dist-upgrade/, 'apt full-upgrade')
          return [
            s,
            ...options.filter((x) => !s.split(' ').includes(x)),
            ...args.map((x) => (x.includes('#') ? "'" + x + "'" : x)),
          ].join(' ')
        })
        .join('\n')
  const error_code = blocked ? (rows.find((x) => !x.pkg).app ? 'NO_EQUIVALENT' : 'UNKNOWN_PACKAGE') : ''
  let community = ''
  if (target === 'arch' && action === 'install' && blocked) {
    const alternatives = rows.map(row => row.pkg || get(rules.aur, row.name))
    if (alternatives.includes('msodbcsql17') && alternatives.includes('mssql-tools'))
      alternatives.splice(alternatives.indexOf('msodbcsql17') + 1, 0, 'msodbcsql')
    if (alternatives.every(Boolean))
      community = 'paru -S ' + [...new Set(alternatives.flatMap(pkg => pkg.split(' ')))].join(' ')
  }
  if (community) {
    for (const row of rows) {
      const caution = get(rules.aurCautions, row.name)
      if (caution) notes.push(caution)
    }
  }
  return { community, messages:messages(notes,target), error_code, rows, source, manager, action, blocked, output, notes: [...new Set(notes)] }
}
function profile(text) {
  if (new TextEncoder().encode(text).length > 65536) throw Error('Profile exceeds 64 KiB.')
  const doc = JSON.parse(text)
  if (
    !doc ||
    doc.version !== 1 ||
    !Array.isArray(doc.apps) ||
    !doc.apps.length ||
    doc.apps.length > 512 ||
    !doc.apps.every(valid) ||
    (has(doc, 'source') && !valid(doc.source)) ||
    Object.keys(doc).some((k) => !['version', 'apps', 'source'].includes(k)) ||
    [...text.matchAll(/"(?:[^"\\]|\\.)*"\s*:/g)].length !== Object.keys(doc).length
  )
    throw Error('Select a version 1 JSON profile with 1–512 package names and no custom fields.')
  return [...new Set(doc.apps.map((name) => name.toLowerCase()))]
}
function scriptFor(p, target) {
  if (!p.output) throw Error('Resolve missing packages first.')
  const manual = p.output.includes(' && ') || !['install', 'search', 'info', 'list-installed', 'refresh'].includes(p.action)
  return [
    '#!/bin/sh',
    'set -eu',
    '# DistroBridge · ' + target,
    '# Check this target and its repositories before running.',
    ...(manual ? [] : ['command -v ' + p.output.split(' ')[0] + ' >/dev/null || exit 1']),
    ...(manual
      ? ['# Review required. These changes are disabled.', ...p.output.split('\n').map((x) => '# ' + x)]
      : [p.output]),
    '',
  ].join('\n')
}
