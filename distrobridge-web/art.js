// A single engraved landscape. Lines follow the bridge deck into the distance.
function landscape() {
  const canvas = document.getElementById('wave'),
    c = canvas.getContext('2d')
  c.setTransform(2, 0, 0, 2, 0, 0)
  c.clearRect(0, 0, 900, 250)
  const ramp = (g, ...colors) => {
    colors.forEach((v, i) => g.addColorStop(i / (colors.length - 1), v))
    return g
  }
  c.fillStyle = ramp(
    c.createRadialGradient(556, 109, 10, 556, 109, 327),
    '#d6d6d4',
    '#e6e6e4',
    '#f5f5f3',
  )
  c.fillRect(0, 0, 900, 250)
  function ribbon(path, n, a, b, opacity) {
    for (let i = 0; i < n; i++) {
      const t = i / (n - 1),
        value = Math.round(a + (b - a) * t)
      c.beginPath()
      c.moveTo(0, 220)
      for (let x = 0; x <= 900; x += 3) c.lineTo(x, path(x, t))
      c.lineWidth = 0.65
      c.strokeStyle = 'rgba(' + [value, value, value + 2, opacity].join(',') + ')'
      c.stroke()
    }
  }
  const hill = (x, m, w) => Math.exp(-(((x - m) / w) ** 2))
  ribbon(
    (x, t) => 125 + 45 * t + 25 * Math.sin(x / 83 + t * 1.8) - 100 * hill(x, 750 + t * 120, 125),
    70,
    255,
    124,
    0.48,
  )
  c.fillStyle = ramp(
    c.createRadialGradient(493, 49, 2, 517, 110, 117),
    '#fff',
    '#f6f6f4',
    '#c4c4c2',
    '#747578',
    '#25262a',
  )
  c.beginPath()
  c.arc(544, 133, 104, 0, Math.PI * 2)
  c.fill()
  ribbon(
    (x, t) => 170 + 60 * t + 27 * Math.sin(x / 92 - t * 3) - 68 * hill(x, 366 + 170 * t, 103),
    92,
    255,
    74,
    0.75,
  )
  for (let i = 0; i < 120; i++) {
    const t = i / 120
    c.beginPath()
    c.moveTo(-10, 180 + 30 * t)
    c.bezierCurveTo(220, 80 + 100 * t, 415, 249 - 212 * t, 543, 149 + 70 * t)
    c.bezierCurveTo(695, 36 + 218 * t, 700, 180 - 150 * t, 919, 24 + 181 * t)
    c.strokeStyle = 'rgba(26,28,30,' + (0.13 + 0.67 * t) + ')'
    c.lineWidth = 0.75
    c.stroke()
  }
  // Towers and cables span the light gap between ribbons.
  c.save()
  c.translate(260, 59)
  function line(x, y, u, v, w, color) {
    c.strokeStyle = color
    c.lineWidth = w
    c.beginPath()
    c.moveTo(x, y)
    c.lineTo(u, v)
    c.stroke()
  }
  for (const [x, h] of [
    [116, 29],
    [344, 3],
  ]) {
    for (let i = 1; i < 18; i++) {
      const length = 6.5 * i
      for (const side of [-1, 1])
        line(x + side * length, 98 - (x + side * length) * 0.036, x, h + i * 0.86, 0.75, '#505154')
    }
    line(x, h - 4, x - 3, 115, 4, '#343539')
    line(x + 1, h - 4, x - 1, 108, 1, '#fdfdfd')
  }
  line(-20, 99, 560, 78, 4, '#37383c')
  line(-20, 96, 560, 75, 1.5, '#fdfdfd')
  c.restore()
  for (let i = 0; i < 112; i++) {
    const t = i / 112
    c.beginPath()
    c.moveTo(0, 212)
    c.bezierCurveTo(105, 220, 233, 65 + t * 147, 393, 160 + t * 67)
    c.bezierCurveTo(570, 260 - t * 97, 676, 143 + t * 160, 900, 50 + t * 180)
    c.lineTo(900, 251)
    c.lineTo(0, 251)
    c.closePath()
    const v = Math.floor(245 - 198 * Math.pow(Math.sin(t * 2.84), 1.8))
    c.fillStyle = 'rgb(' + [v, v, v + 1].join(',') + ')'
    c.fill()
    c.lineWidth = 0.72
    c.strokeStyle = 'rgba(255,255,255,.75)'
    c.stroke()
  }
  for (let y = 0; y < 250; y += 5)
    for (let x = 90; x < 880; x += 5) {
      c.fillStyle = 'rgba(30,31,33,' + 0.11 * hill(x, 300, 90) * hill(y, 103, 45) + ')'
      c.fillRect(x, y, 1, 1)
    }
}
const paths = {
  moon: 'M21 13A9 9 0 0 1 11 3a9 9 0 1 0 10 10Z',
  sun: 'M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5',
  history: 'M3 4v6h6M3 10a9 9 0 1 1 2 8M12 7v5l3 2',
  copy: 'M9 9h12v12H9zM15 5V3H3v12h2',
  check: 'm4 12 5 5L20 6',
  swap: 'M3 8h17l-5-5M21 16H4l5 5',
  close: 'M6 6l12 12M6 18 18 6',
  download: 'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
  link: 'M10 13a5 5 0 0 0 7 0l4-4a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7 0l-4 4a5 5 0 0 0 7 7l2-2',
  box: 'm12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M7 5l9 5',
  shield: 'M12 2 4 5v6q0 7 8 11 8-4 8-11V5zM8 12l3 3 5-6',
  expand: 'M14 4h6v6m0-6-7 7m-3 9H4v-6m0 6 7-7',
  up: 'M5 15l7-7 7 7',
  down: 'M5 9l7 7 7-7',
  grip: 'M9 5h.1M15 5h.1M9 12h.1M15 12h.1M9 19h.1M15 19h.1',
  translator: 'm4 6 6 6-6 6m9 0h7',
  catalog: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  presets: 'm12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
  guide: 'M12 6q-5-4-10-2v15q5-2 10 2 5-4 10-2V4q-5-2-10 2v15',
  inventory: 'M3 4h18v12H3zM8 20h8m-4-4v4M7 8h5m-5 4h9',
}
function icon(key) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.setAttribute('viewBox', '0 0 24 24')
  svg.setAttribute('aria-hidden', 'true')
  svg.classList.add('icon')
  const path = document.createElementNS(svg.namespaceURI, 'path')
  path.setAttribute('d', paths[key])
  svg.append(path)
  return svg
}
