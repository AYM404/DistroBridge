// Run the trusted planner source against the data embedded in the shipped page.
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const page = fs.readFileSync(path.join(__dirname, '../DistroBridge.html'), 'utf8').replaceAll('\r', '')
const source = fs.readFileSync(path.join(__dirname, 'planner.js'), 'utf8').replaceAll('\r', '').trimEnd()
if (!page.includes(source)) throw Error('Rebuild the offline page before testing.')
const data = JSON.parse(page.split('const data = ')[1].split('\n')[0])
const inventory = fs.readFileSync(path.join(__dirname, 'inventory.js'), 'utf8').replaceAll('\r', '').trimEnd()
if (!page.includes(inventory)) throw Error('Rebuild the offline inventory page before testing.')
const engine = vm.runInNewContext(source + '\n' + inventory + '\n;({plan,suggest,scriptFor,makePlan,data,parseInventory,inventoryProfiles,inventoryPortable})', { data, TextEncoder })
module.exports = engine
if (require.main === module) {
  const cases = JSON.parse(fs.readFileSync(0, 'utf8'))
  const results = cases.map(([line, target, reviewed = false]) => {
    try {
      const r = engine.plan(line, target, false, reviewed)
      return [
        r.output,
        r.error_code,
        r.blocked
          ? r.rows
              .filter((x) => !x.pkg)
              .map((x) => x.name)
              .join(',')
          : '',
        !!r.notes.length,
        r.action,
        r.actions || [r.action],
        r.messages.warn,
        r.community,
        r.notes,
      ]
    } catch (e) {
      if (!e.code) throw e
      return ['', e.code, e.message, false]
    }
  })
  process.stdout.write(JSON.stringify(results))
}
