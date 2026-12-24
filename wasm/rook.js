const worker = new Worker('./rook-worker.js', { type: 'module' })

worker.onmessage = ({ data }) => {
  console.log(data)
}

window.worker = worker
