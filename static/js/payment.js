document.getElementById('paymentForm')?.addEventListener('submit', async event => {
  event.preventDefault();
  const form = event.currentTarget, button = form.querySelector('button'), status = document.getElementById('paymentStatus');
  const wallet = document.querySelector('#gpEntryForm button');
  const walletDisabled = wallet?.disabled;
  if (button.disabled || document.getElementById('gpEntryForm')?.dataset.busy) return;
  if (wallet) wallet.disabled = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 30000);
  let navigating = false;
  button.disabled = true; button.setAttribute('aria-busy', 'true'); status.textContent = 'Opening secure checkout…';
  try {
    const response = await fetch(form.dataset.url, {method:'POST',headers:{Accept:'application/json','X-CSRFToken':form.csrf_token.value},body:new FormData(form),signal:controller.signal});
    if (response.redirected || response.status === 401) throw new Error('Your session has expired. Log in again before paying.');
    if (!response.headers.get('content-type')?.includes('application/json')) throw new Error('Checkout is temporarily unavailable. Refresh this page and try again.');
    let data;
    try { data = await response.json(); } catch (_) { throw new Error('Checkout returned an invalid response. Please try again shortly.'); }
    if (!response.ok || data.status !== 'success') throw new Error(data.message || 'Unable to open checkout.');
    if (data.already_paid) {
      status.textContent = 'Payment confirmed. Opening your dashboard…';
      navigating = true;
      window.location.assign(form.dataset.dashboard);
      return;
    }
    let url;
    try { url = new URL(data.authorization_url); } catch (_) { throw new Error('Checkout did not return a valid payment link. Please try again.'); }
    if (url.protocol !== 'https:' || !url.hostname || url.username || url.password) throw new Error('Checkout did not return a secure payment link. Please try again.');
    navigating = true;
    window.location.assign(url.href);
  } catch (error) {
    if (error.name === 'AbortError' || error instanceof TypeError) {
      status.textContent = 'We lost the connection. Check your tournament entry before paying again.';
      document.getElementById('entryHistory').hidden = false;
    } else status.textContent = error.message;
  } finally {
    clearTimeout(timeout);
    if (!navigating) {
      button.disabled = false;
      if (wallet) wallet.disabled = walletDisabled;
      button.removeAttribute('aria-busy');
    }
  }
});
