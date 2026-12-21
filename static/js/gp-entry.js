(() => {
  const form = document.getElementById('gpEntryForm');
  if (!form) return;
  const status = document.getElementById('gpEntryStatus');
  const button = form.querySelector('button');
  const other = document.querySelector('#paymentForm button');
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (button.disabled || other?.disabled) return;
    form.dataset.busy = '1';
    button.disabled = true;
    if (other) other.disabled = true;
    button.setAttribute('aria-busy','true');
    status.textContent = gaT('Confirming GP entry…');
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 30000);
    let retry = false;
    try {
      const response = await fetch(form.dataset.url, {
        method:'POST', signal:controller.signal,
        headers:{'Content-Type':'application/json',Accept:'application/json','X-CSRFToken':form.csrf_token.value},
        body:JSON.stringify({amount_gp:form.dataset.amount})
      });
      if (response.redirected || response.status === 401) {
        status.textContent = gaT('Your session has expired. Log in again before paying.');
        return;
      }
      if (!response.headers.get('content-type')?.includes('application/json') || response.status >= 500) throw Error();
      const data = await response.json();
      if (!response.ok || data.status !== 'success') {
        if (typeof data.message !== 'string') throw Error();
        status.textContent = data.message;
        retry = true;
        return;
      }
      if (!data.redirect_url) throw Error();
      const destination = new URL(data.redirect_url, location.href);
      if (destination.origin !== location.origin) throw Error();
      status.textContent = gaT('Entry confirmed. Opening your tournament…');
      location.assign(destination.href);
    } catch (_) {
      status.textContent = gaT('We could not confirm your entry. Check your wallet history before paying again.');
      document.getElementById('entryHistory').hidden = false;
    } finally {
      clearTimeout(timer);
      button.removeAttribute('aria-busy');
      if (retry) { delete form.dataset.busy; button.disabled = false; if (other) other.disabled = false; }
    }
  });
})();
