import { readFile } from 'node:fs/promises'
import { createServer } from 'node:http'

const assets = new Map([
  ['/', 'index.html'],
  ['/tone.html', 'tone.html'],
  ['/tone.js', 'tone.js'],
  ['/capture.js', 'capture.js'],
  ['/pcm.js', 'pcm.js'],
  ['/wav.js', 'wav.js'],
  ['/style.css', 'style.css'],
])

const types = { html: 'text/html', css: 'text/css', js: 'text/javascript' }

const server = createServer(async (request, response) => {
  const file = assets.get(request.url)
  if (request.method !== 'GET' || !file) {
    response.writeHead(404).end()
    return
  }
  try {
    const content = await readFile(new URL(file, import.meta.url))
    const type = types[file.split('.').pop()]
    response.writeHead(200, {
      'Content-Type': type + '; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      'Content-Security-Policy': "default-src 'self'; media-src blob:; frame-ancestors 'none'",
    })
    response.end(content)
  } catch {
    response.writeHead(500).end()
  }
})

server.listen(4173, '127.0.0.1', () => {
  console.log('HopTrace capture check at http://127.0.0.1:4173/')
})
