
const decoder = new TextDecoder()
const encoder = new TextEncoder()
let wasm
let engine
let hasStarted = false
let pendingInput = ''

// Functions provided by JavaScript to Rook
const imports = { rook: {
  output(channelNumber, pointer, length) {
    const bytes = new Uint8Array(wasm.memory.buffer, pointer, length)
    const text = decoder.decode(bytes)
    const channel = channelNumber === 1 ? 'engineOut' : 'engineErr'

    self.postMessage({ channel, text })
  },

  epoch_seconds: () => Math.floor(Date.now() / 1000),
  poll_command: () => -1,
}}


async function start({ enableSeedCommand, enableFineWorkClock }) {
  if (hasStarted) throw new Error('Rook has already started')
  hasStarted = true

  const { instance } = await WebAssembly.instantiateStreaming(
    fetch(new URL('./rook.wasm', import.meta.url)),
    imports
  )
  wasm = instance.exports

  // Translate the named options to the flag bits expected by Rook
  const seedFlag = enableSeedCommand ? 1 : 0
  const workClockFlag = enableFineWorkClock ? 2 : 0
  const flags = seedFlag | workClockFlag
  wasm.rook_init()
  engine = wasm.rook_create(flags)
  self.postMessage({ channel: 'workerOut', ready: true })
}


function sendEngineCommand(commandTxt) {
  const command = encoder.encode(commandTxt)
  const commandPointer = wasm.rook_alloc(command.length)

  try {
    const memory = new Uint8Array(wasm.memory.buffer, commandPointer, command.length)
    memory.set(command)
    const status = wasm.rook_command(engine, commandPointer, command.length)
    return status

  } finally {
    // always free any allocated memory
    wasm.rook_free(commandPointer, command.length)
  }
}

function sendEngineCommands(lines) {
  for (const line of lines) {
    const command = line.trim()
    if (!command) continue

    const status = sendEngineCommand(command)
    if (status === 0) continue
    if (status === 2) {
      self.postMessage({ channel: 'workerOut', closed: true })
      self.close()
      return
    }
    throw new Error('Rook stopped while processing an engine command')
  }
}


function sendInput(chunk) {
  const lines = (pendingInput + chunk).split('\n')
  pendingInput = lines.pop()
  sendEngineCommands(lines)
}


function demo() {
  const commandsStr = `
  xboard
  post
  level 0 5 0
  cm_parm default
  cm_parm opp=86 opn=86 opb=86 opr=86 opq=86
  cm_parm myp=68 myn=86 myb=86 myr=86 myq=86
  cm_parm mycc=119 mymob=119 myks=17 mypp=83 mypw=17
  cm_parm opcc=119 opmob=119 opks=17 oppp=83 oppw=17
  cm_parm cfd=0 sop=27 avd=-32 rnd=0 sel=6 md=99
  cm_parm tts=16777216
  easy
  new
  time 6637
  force
  d2d4
  e7e6
  c1f4
  g8f6
  e2e3
  f6d5
  f4g3
  go
  `

  const commands = commandsStr.split('\n')
  sendEngineCommands(commands)
}


function reportError(error) {
  self.postMessage({ channel: 'workerOut', error: error.message })
  self.close()
}


self.onmessage = ({ data }) => {
  if (data?.command === 'start') {
    start(data).catch(reportError)
    return
  }
  if (!engine && (typeof data === 'string' || data?.command === 'demo')) {
    throw new Error('Start Rook and wait for ready before sending engine commands')
  }

  try {
    if (typeof data === 'string') {
      sendInput(data)
      return
    }

    switch (data?.command) {
      case 'demo':
        demo()
        return
      default:
        throw new Error('Unknown Rook worker command')
    }
  } catch (error) {
    reportError(error)
  }
}
