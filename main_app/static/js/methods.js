document.addEventListener('submit', async (event) => {
    const form = event.target;
    const method = form.dataset.method;
    if (!method) {
        return;
    }
    event.preventDefault();

    const message = form.dataset.confirm;
    if (message && !window.confirm(message)) {
        return;
    }

    const verb = method.toUpperCase();
    const token = form.querySelector('[name=csrfmiddlewaretoken]').value;
    const options = {
        method: verb,
        credentials: 'same-origin',
        headers: { 'X-CSRFToken': token },
    };
    if (verb !== 'DELETE') {
        options.headers['Content-Type'] = 'application/x-www-form-urlencoded';
        options.body = new URLSearchParams(new FormData(form));
    }

    const response = await fetch(form.getAttribute('action'), options);
    const html = await response.text();
    const next = new DOMParser().parseFromString(html, 'text/html');

    document.title = next.title;
    document.body.innerHTML = next.body.innerHTML;
    if (response.redirected) {
        window.history.pushState({}, '', response.url);
    }
    window.scrollTo(0, 0);
});

window.addEventListener('popstate', () => window.location.reload());
