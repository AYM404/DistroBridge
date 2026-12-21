const test = require('node:test')
const assert = require('node:assert/strict')
const { plan, suggest, scriptFor, data } = require('./engine.cjs')
test('inventory target respects restore plans and refuses forged selections', () => {
  const {inventoryProfiles,inventoryPortable} = require('./engine.cjs')
  assert.equal(inventoryPortable('git','arch'),true)
  for (const id of ['base-files','base-passwd']) {
    assert.equal(inventoryPortable(id,'arch'),false)
    assert.throws(()=>inventoryProfiles([id],'arch'))
  }
})
test('bounded import rejects very long invalid strings and excess arrays', () => {
  const { parseInventory } = require('./engine.cjs')
  assert.throws(()=>parseInventory('"' + '\\"'.repeat(1000)), /Invalid inventory/)
  assert.throws(()=>parseInventory('['+'0,'.repeat(50001)+'0]'), /Invalid inventory/)
  assert.equal(data.stores.rpm.git,'git')
})
test('inventory accepts only validated records and local portable matches', () => {
  const { parseInventory, inventoryProfiles } = require('./engine.cjs')
  assert.equal(typeof parseInventory, 'function')
  const system = {id:'ubuntu',name:'Ubuntu',version:null,family:'debian',manager:'apt',
    flavor:null,variant_id:null,architecture:null,kernel:null,desktop:null,container:null,wsl:null}
  const record = {source:'apt',name:'git',version:'2.1',architecture:null,portable:'git',
    recognized:true,reason:'manual',category:'Development'}
  const doc = {kind:'distrobridge.inventory',version:1,system,sources:['apt'],warnings:[],packages:[record]}
  const raw = JSON.stringify(doc)
  assert.equal(parseInventory(raw).packages[0].portable, 'git')
  assert.throws(() => parseInventory(raw.replace('"name":"git"', '"name":"foo","name":"git"')))
  for(const change of [{name:'<img onerror=alert(1)>'},{portable:'steam'},{source:'constructor'},
    {reason:'run'},{source:'snap'},{name:'constructor'},{script:'bad'}])
    assert.throws(()=>parseInventory(JSON.stringify({...doc, packages:[{...record,...change}]})))
  for(const change of [{system:{...system,name:'<script>'}}, {version:2}, {apps:[]}, {warnings:['<svg>']}])
    assert.throws(()=>parseInventory(JSON.stringify({...doc,...change})))
  assert.throws(()=>parseInventory(' '.repeat(16777217)))
  const parts=inventoryProfiles(Object.keys(data.catalog).slice(0,513))
  assert.deepEqual(Array.from(parts,s=>JSON.parse(s).apps.length),[480,33])
  assert(parts.every(s=>Buffer.byteLength(s)<=65536))
  assert.throws(()=>inventoryProfiles(['unknown-not-in-catalog']))
})
test('bad suggestions', () => {
  for (const name of ['pip', 'libpq-dev', 'python3-venv'])
    assert.equal(suggest(name, data.reverse.apt), '')
  assert.equal(suggest('gti', data.reverse.apt), 'git')
})
test('privilege and upgrade', () => {
  const p = plan('sudo -E apt-get update && doas apt install git', 'arch')
  assert.equal(p.output, 'pacman -Syu git')
  assert.match(p.notes.join(' '), /full system upgrade/)
  assert.match(scriptFor(p, 'arch'), /# pacman -Syu/)
})
test('exact diagnostics', () => {
  assert.throws(
    () => plan('apt install --oops git', 'arch'),
    (e) => e.code === 'UNKNOWN_FLAG' && e.message.includes('--oops'),
  )
  assert.throws(
    () => plan('apk add git | sh', 'ubuntu'),
    (e) => e.code === 'UNSUPPORTED_SYNTAX' && e.message.includes('pipe'),
  )
  assert.throws(
    () => plan('apt install ' + 'git '.repeat(513), 'ubuntu'),
    (e) => e.code === 'LIMIT',
  )
})
test('interactive and chained output', () => {
  assert.equal(
    plan('dnf install git || apk add curl', 'ubuntu', true).output,
    'apt install git || apt install curl',
  )
  assert.equal(plan('apt install git ; apt install nonexistentpkg', 'ubuntu').output, '')
})
test('preview profiles and release names', () => {
  for (const [key, d] of Object.entries(data.rules.distros)) {
    const r = plan('apt install ' + (d.manager === 'flatpak' ? 'firefox' : 'git'), key)
    assert.equal(r.blocked, d.manager === 'special', key)
    if (d.manager === 'special') assert.equal(r.output, '')
  }
  assert.equal(plan('apt install mysql-server', 'debian-13').blocked, true)
  assert.equal(plan('apt install mysql-server', 'ubuntu-24.04').blocked, false)
  assert.equal(
    plan('apt install postgresql-client', 'arch').output,
    'pacman -S --needed postgresql-libs',
  )
  assert.equal(plan('apt remove transmission-daemon', 'arch').blocked, true)
  assert.throws(() => plan('apt search git || apt update && apt install git', 'arch'), /merged safely/)
})
test('a missing operation cannot fall through to another executable', () => {
  for (const [line,action] of [['xbps-install git','install'],['xbps-install -Su','update'],['xbps-query -Rs git','search'],['xbps-remove git','remove'],['urpmi git','install'],['urpme git','remove']]) {
    assert.equal(plan(line,'arch').action,action)
  }
  const forms=data.rules.direct.xbps
  const original=forms['xbps-install']
  try {
    delete forms['xbps-install']
    assert.throws(()=>plan('xbps-install git','arch'),/git/)
  } finally {forms['xbps-install']=original}
})
test('specific release checks stay separate from routine guidance', () => {
  for (const target of ['debian-13', 'ubuntu-24.04', 'alpine-3.25', 'fedora-44'])
    assert.equal(plan('apt install python3-pip sqlite3', target).messages.warn.length, 0)
  assert.equal(plan('apt install python3 python3-pip python3-virtualenv', 'tumbleweed').messages.warn.length, 1)
  assert.match(plan('apt install python3-pip', 'tumbleweed').messages.warn.join(' '), /python3.14/)
  assert.equal(plan('apt install nodejs', 'fedora-44').messages.warn.length, 0)
  assert.match(plan('apt install nodejs', 'fedora').messages.warn.join(' '), /Verify nodejs24/)
  assert.ok(plan('apt remove git', 'arch').messages.warn.length)
  assert.ok(plan('apt install git', 'ubuntu').messages.routine.length)
})
test('3.4 public previews and diagnostic reasons', () => {
  const preview=(line,target='arch')=>plan(line,target,false,true)
  assert.equal(preview('apt install git-ftp').reason,'not_in_catalog')
  assert.equal(preview('apt install cuda').reason,'third_party')
  assert.equal(preview('apt install mongodb-org').reason,'third_party')
  assert.equal(preview('apt install libreoffice-writer').output,'pacman -S --needed libreoffice-fresh')
  assert.equal(preview('apt install --purge git').output,'pacman -S --needed git')
  assert.equal(preview('apk add -U tzdata','ubuntu').output,'apt-get update && apt-get install tzdata')
  assert.throws(()=>preview('apt-get -o Dpkg::Options::="--force-confnew" install git'), /configuration overrides/)
  assert.throws(()=>preview('apt install libxml2:i386'), /multilib/)
  for(const [a,b] of [['purge git','-Rn git'],['remove --auto-remove git','-Rs git'],
    ['purge --auto-remove git','-Rns git'],['autoclean','-Sc'],['clean','-Scc']]){
    const forward=preview('apt-get '+a), reverse=preview('pacman '+b,'ubuntu')
    assert.equal(forward.output,'pacman '+b)
    assert.equal(reverse.output,'apt-get '+a)
    assert.ok(forward.messages.warn.length && reverse.messages.warn.length)
  }
  for(const dest of ['arch','fedora','ubuntu','alpine','tumbleweed']){
    const p=preview('apt-get --reinstall install git',dest)
    assert.equal(p.output,preview('apt-get install --reinstall git',dest).output)
    assert.doesNotMatch(p.notes.join(' '),/ignored|requested\./)
  }
  for(const op of ['install development-tools','remove development-tools','list'])
    assert.equal(preview('dnf group '+op,'fedora').output,preview('dnf group'+op,'fedora').output)
})
test('APT recommends to Fedora preserves the option and warns about Supplements', () => {
  const line = 'apt install --no-install-recommends git'
  const p = plan(line, 'fedora')
  assert.equal(p.output, 'dnf install --setopt=install_weak_deps=False git')
  assert.ok(p.messages.warn.includes('DNF weak dependencies are broader than APT Recommends. This option also disables Supplements.'))
  assert.doesNotMatch(plan(line, 'ubuntu').messages.warn.join(' '), /Supplements/)
})
test('Arch install routes preserve warnings and refuse incomplete or reverse operations', () => {
  for (const [name, pkg, warning] of [
    ['apt-transport-https mono-complete nuget', 'mono nuget', /HTTPS/],
    ['openvswitch-switch-dpdk', 'openvswitch', /DPDK/],
    ['qemu-utils-hwe', 'qemu-img', /HWE/],
  ]) {
    const p = plan('apt install ' + name, 'arch')
    assert.equal(p.output, 'pacman -S --needed ' + pkg)
    assert.match(p.messages.warn.join(' '), warning)
    assert.ok(plan('apt remove ' + name, 'arch').blocked)
    assert.ok(plan('apt install ' + name + ' unknown-app', 'arch').blocked)
  }
  assert.ok(plan('apt install apt-transport-https', 'arch').blocked)
  assert.ok(plan('apt install percona-xtrabackup', 'arch').blocked)
})

test('public install scope, metadata, vendor diagnostics and release providers', () => {
  const preview=(s,t='arch')=>plan(s,t,false,true)
  for (const p of ['apt --purge install git','apt-get install --purge git']) {
    assert.equal(preview(p).action, 'install')
    assert.ok(preview(p).messages.info.includes("--purge only affects packages removed during this transaction. No equivalent flag was added."))
  }
  const line='rm -rf /var/lib/apt/lists/*'
  for(const [target,out] of Object.entries({"arch":"","fedora":"dnf clean metadata","tumbleweed":"zypper clean --metadata","alpine":"","debian":"apt-get distclean"})){
    const p=preview(line,target)
    assert.equal(p.output,out)
    assert.equal(p.error_code,out?'':'NO_EQUIVALENT')
    assert.ok(p.messages.warn.length)
  }
  assert.equal(preview(line).reason,"This only removes APT index metadata. Pacman has no command that clears only its sync databases safely. `pacman -Scc` would also delete the package cache.")
  for(const name of ["google-chrome-stable","visual-studio-code","mongodb-org","spotify-client","cuda"]){
    const p=preview('apt install '+name)
    assert.ok(p.blocked)
    assert.ok(p.messages.info.includes("`"+name+"` is a vendor package. Check the publisher's install page for your distribution."))
  }
  for(const [s,t,out] of [
    ["apt install libseccomp-dev libcmocka-dev","fedora-44","dnf install libseccomp-devel libcmocka-devel"],
    ["apt-get install libusb-1.0-0-dev git","fedora-44","dnf install libusb1-devel git"],
    ["apt install git qemu-utils","tumbleweed","zypper install git qemu-tools"],
    ["dnf install ruby-devel nmap","debian-13","apt-get install ruby-dev nmap"],
    ["apt install git bridge-utils","alpine-3.25","apk add git bridge-utils"],
    ["apt remove tor git","arch","pacman -R tor git"],
    ["apt-get install nsis git","fedora-44","dnf install mingw32-nsis git"],
    ["apt install idle git","arch","pacman -S --needed python tk git"],
  ]) assert.equal(preview(s,t).output,out)
})

test('release-specific installs keep package scope and warnings', () => {
  for (const [input, target, expected] of [
    ["apk add supervisor librdkafka-dev","fedora-44","dnf install supervisor librdkafka-devel"],
    ["apt install nfs-kernel-server nfs-common qt5-qmake","fedora-44","dnf install nfs-utils qt5-qtbase-devel"],
    ["apt-get install libxml2-utils libldb-dev","fedora-44","dnf install libxml2 libldb-devel"],
    ["yum install php-mbstring php-intl php-soap httpd-devel","debian-13","apt-get install php-mbstring php-intl php-soap apache2-dev"],
    ["dnf install Xvfb tigervnc-server redis","debian-13","apt-get install xvfb tigervnc-standalone-server redis-server"],
    ["apt install docker-compose git","alpine-3.25","apk add docker-cli-compose git"],
    ["dnf install biber git","tumbleweed","zypper install texlive-biber git"],
  ]) assert.equal(plan(input,target,false,true).output,expected)
  assert.ok(plan('apt remove nfs-common','fedora-44',false,true).blocked)
  assert.ok(plan('apt install nfs-common not-a-real-app','fedora-44',false,true).blocked)
  assert.match(plan('apt install docker-compose','alpine-3.25',false,true).messages.warn.join(' '),/docker compose/)
})

test('AUR fixes remain separate from native plans', () => {
  for (const [app, note] of [['bacula-fd','OpenSSL 3'],['nagios-nrpe-plugin','NRPE'],
    ['mysql-server','full build'],['cpu-checker','revision 41']]) {
    const p = plan('apt install '+app,'arch',false,true)
    assert.ok(p.blocked && p.community && !p.output)
    assert.ok(p.messages.warn.join(' ').includes(note))
  }
})
