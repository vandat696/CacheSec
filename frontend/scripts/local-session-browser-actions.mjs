// Browser harness only: fixture credentials stay out of product forms/storage.
// Routes to disposable test APIs (or an explicitly selected isolated demo).
export async function installLocalSessionTransport({ cdp, evaluate }, options) {
  const injection = await cdp("Page.addScriptToEvaluateOnNewDocument", {
    source: `(() => {
    const original = window.fetch.bind(window);
    const config = ${JSON.stringify(options)};
    const state = window.__localSessionTest = {connected: true, control: config.controlToken, quotation: config.quotationToken};
    window.fetch = async (input, init = {}) => {
      const url = new URL(typeof input === 'string' ? input : input.url, location.href);
      if (url.origin !== location.origin || !url.pathname.startsWith('/api/local-control/')) return original(input, init);
      if (url.pathname === '/api/local-control/session') {
        if (init.method === 'DELETE') state.connected = false;
        if (init.method === 'POST') state.connected = true;
        return Response.json({connected: state.connected});
      }
      if (!state.connected) return Response.json({}, {status: 401});
      const path = url.pathname.slice('/api/local-control'.length);
      const quotation = path.startsWith('/api/v1/quotations');
      const credential = quotation ? state.quotation : state.control;
      if (!credential) return Response.json({}, {status: 401});
      const headers = new Headers(init.headers); headers.delete('X-CacheSec-Workspace');
      headers.set('Authorization', 'Bearer ' + credential);
      return original((quotation ? config.quotationUrl ?? 'http://127.0.0.1:8001' : config.controlUrl ?? 'http://127.0.0.1:8000') + path + url.search,
        {...init, headers: Object.fromEntries(headers), credentials: 'omit'});
    };
  })()`,
  });
  return {
    injection,
    setControl: (value) =>
      evaluate(`window.__localSessionTest.control = ${JSON.stringify(value)}`),
    setQuotation: (value) =>
      evaluate(
        `window.__localSessionTest.quotation = ${JSON.stringify(value)}`,
      ),
  };
}

export async function closeBrowserLocalSession(evaluate) {
  await evaluate(`(async () => {
    await fetch('/api/local-control/session', {method:'DELETE', credentials:'same-origin', headers:{'X-CacheSec-Workspace':'1'}});
    window.dispatchEvent(new Event('cachesec-local-session-ended'));
  })()`);
}
