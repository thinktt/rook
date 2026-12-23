// Load once so browser tests can instantiate fresh engines from a compiled module.
export async function loadModule(url) {
  const response = await fetch(url);
  if (!response.ok) throw Error(`WASM fetch: ${response.status}`);
  return WebAssembly.compileStreaming(response);
}

export async function instantiate(module, { output, poll = () => null }) {
  let api;
  const encoder = new TextEncoder();
  const decoder = new TextDecoder();
  const imports = { rook: {
    output(channel, pointer, length) {
      output(channel, decoder.decode(new Uint8Array(api.memory.buffer, pointer, length)));
    },
    epoch_seconds: () => Math.floor(Date.now() / 1000) >>> 0,
    poll_command(pointer, capacity) {
      const line = poll();
      if (line == null) return -1;
      const data = encoder.encode(line);
      if (data.length > capacity) return -2;
      new Uint8Array(api.memory.buffer, pointer, data.length).set(data);
      return data.length;
    },
  } };
  const instance = await WebAssembly.instantiate(module, imports);
  api = instance.exports;
  api.rook_init();
  return {
    api,
    call(name, text, ...prefix) {
      const data = encoder.encode(text);
      const pointer = api.rook_alloc(data.length);
      try {
        new Uint8Array(api.memory.buffer, pointer, data.length).set(data);
        return api[name](...prefix, pointer, data.length);
      } finally {
        api.rook_free(pointer, data.length);
      }
    },
  };
}
