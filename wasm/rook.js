const worker = new Worker('./rook-worker.js', { type: 'module' })

worker.onmessage = ({ data }) => {
  if (data.channel === 1) {
    console.log(data.text)
    return
  }

  if (data.channel === 2 && data.text.includes('KING_SEARCH_SEED')) {
    // console.log(data.text)
    return
  }

  if (data.channel === 2) console.error(data.text)

}

window.worker = worker