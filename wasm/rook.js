const worker = new Worker('./rook-worker.js', { type: 'module' })

worker.onmessage = ({ data }) => {

  console.log(data)

  // // a regular stdout engine logging
  // if (data.channel === 'engineOut') {
  //   console.log(data.text)
  //   return
  // }

  // // hide the seed diagnostic from the demo console
  // if (data.channel === 'engineErr' && data.text.includes('KING_SEARCH_SEED')) {
  //   // console.log(data.text)
  //   return
  // }

  // // any other stderr messages
  // if (data.channel === 'engineErr') console.error(data.text)

}

window.worker = worker
