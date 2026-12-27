// Script of the live preview page (page.html). No places are filled in here.
//
// It reads the first state from <script id='vecscript-state'>. The state lists the views (the tabs): each has
// a name, its drawing (svg), and optionally the controls it declares itself (form, readouts, error).
// The script
//   - shows the controls of the selected tab only, and swaps them when another tab is selected,
//   - posts a tab's control values to /values?view=<name> when one changes, and shows the tab's new drawing,
//   - shows one document tab per view (left and right arrows, Home and End move between them),
//   - lets the inspector collapse (remembered in localStorage) and the drawing switch between fit and actual size,
//   - shows the connection, the last render time and the shown drawing's size in the status bar,
//   - listens on /events, which sends the version whenever it changes, and refetches /state then (polling
//     /version instead when the browser has no event streams or the server none); a state may leave out the svg
//     of a view the page already holds, which it keeps,
//   - keeps aria-busy on the canvas true while the drawing shown is not the latest one: the project is loading,
//     a control moved and its drawing has not come back yet.
// Element ids starting with vecscript- are set in page.html.
// Comment lines and indentation are removed when the file is loaded, so write it for people.
// Every statement ends with a semicolon, and no comment shares a line with code.

(() => {

  // ---- Elements and state ----

  const $ = i => document.getElementById('vecscript-' + i);
  const panel = $('panel');
  const canvas = $('canvas');
  const tabs = $('tabs');
  const status = $('status');
  const problem = $('error');
  const body = $('groups');
  const subject = $('subject');
  const collapse = $('collapse');
  const link = $('link');
  const size = $('size');
  const zoom = $('zoom');

  // state: the latest answer of the server (views, error, version, ...)
  // tab: index of the shown view
  // urls: view name -> object URL of its drawing
  // groups: view name -> {form: the form's HTML, node: its element in the panel}
  // flights: view name -> {sent, applied, ctl}: numbers of the last request sent and the last answer shown,
  //   and the controller that aborts the request in flight
  // changed: names of the views whose controls moved since the last request
  // timer: the debounce timer, 0 when none is waiting
  // pending: requests for values sent and not answered (nor aborted) yet
  let state = JSON.parse($('state').textContent);
  let tab = 0;
  let timer = 0;
  let pending = 0;
  const urls = new Map();
  const groups = new Map();
  const flights = new Map();
  const changed = new Set();


  // ---- Messages ----

  const say = t => {
    status.textContent = t;
  };

  // Whether the canvas shows the latest drawing, for assistive technology and anything else watching the page
  const busy = () => {
    canvas.setAttribute('aria-busy', String(state.loading === true || timer !== 0 || pending > 0));
  };

  // The connection to the server: connecting, live, polling or offline
  const connection = s => {
    link.dataset.state = s;
    link.textContent = {connecting: 'Connecting', live: 'Live', polling: 'Polling', offline: 'Offline'}[s];
  };

  const fail = t => {
    problem.textContent = t || '';
    problem.hidden = !t;
  };

  // The error to show: the shown view's own, else the project's
  const currentError = () => {
    const v = state.views[tab];
    return v && v.error !== undefined ? v.error : state.error;
  };


  // ---- Reading the controls ----

  // The value of one field, by the kind the form gave it (data-kind)
  const read = f => {
    const k = f.dataset.kind;
    const inputs = [...f.querySelectorAll('input,select')];
    if (k === 'number') return Number(inputs[0].value);
    if (k === 'pair') return inputs.map(i => Number(i.value)).sort((a, b) => a - b);
    if (k === 'bool') return inputs[0].checked;
    if (k === 'text') return inputs[0].value;
    const s = f.querySelector('select');
    if (k === 'indices') return [...s.selectedOptions].map(o => Number(o.value));
    return Number(s ? s.value : f.querySelector('input:checked').value);
  };

  // All values of one view's controls, by field name
  const values = name => {
    const v = {};
    groups.get(name).node.querySelectorAll('.field').forEach(f => {
      v[f.dataset.name] = read(f);
    });
    return v;
  };


  // ---- The controls panel: one group per view, only the shown view's group visible ----

  // Make a group for each view that has a form, and rewrite the ones whose form changed
  const buildGroups = () => {
    const names = new Set(state.views.map(v => v.name));
    for (const [name, g] of groups) {
      if (!names.has(name)) {
        g.node.remove();
        groups.delete(name);
      }
    }
    for (const v of state.views) {
      if (v.form === undefined) continue;
      let g = groups.get(v.name);
      if (g && g.form === v.form) continue;
      if (!g) {
        g = {node: document.createElement('div')};
        g.node.className = 'view-controls';
        g.node.dataset.view = v.name;
        body.append(g.node);
        groups.set(v.name, g);
      }
      g.form = v.form;
      g.node.innerHTML = v.form;
    }
  };

  // Show the shown view's group; the panel hides when that view has no controls
  const showGroup = () => {
    const v = state.views[tab];
    for (const [name, g] of groups) g.node.hidden = !v || name !== v.name;
    const g = v && groups.get(v.name);
    panel.hidden = !(g && g.form);
    subject.textContent = v ? v.name : '';
  };

  // Write the readout texts the views carry
  const writeReadouts = views => {
    for (const v of views) {
      const g = groups.get(v.name);
      if (!g) continue;
      for (const [n, t] of Object.entries(v.readouts || {})) {
        const o = g.node.querySelector(`.field[data-name="${CSS.escape(n)}"] output`);
        if (o) o.textContent = t;
      }
    }
  };


  // ---- Showing the drawing ----

  // The shown drawing's own size, and its scale when it is fitted to the window
  const measure = () => {
    const img = canvas.querySelector('img');
    if (!img || !img.naturalWidth) {
      size.textContent = '';
      return;
    }
    let text = `${img.naturalWidth} × ${img.naturalHeight} px`;
    if (canvas.classList.contains('fit-contain')) {
      const box = img.getBoundingClientRect();
      const scale = Math.min(box.width / img.naturalWidth, box.height / img.naturalHeight);
      text += ` · ${Math.round(scale * 100)}%`;
    }
    size.textContent = text;
  };

  // Mark the selected tab, show its controls and its drawing (or nothing when there is none)
  const show = () => {
    const v = state.views[tab];
    [...tabs.children].forEach((b, i) => {
      b.setAttribute('aria-selected', String(i === tab));
      b.tabIndex = i === tab ? 0 : -1;
      if (i === tab) b.scrollIntoView({inline: 'nearest', block: 'nearest'});
      b.toggleAttribute('data-error', Boolean(state.views[i] && state.views[i].error));
    });
    showGroup();
    fail(currentError());
    if (!v) {
      canvas.replaceChildren();
      measure();
      return;
    }
    let img = canvas.querySelector('img');
    if (!img) {
      img = document.createElement('img');
      img.onload = measure;
      canvas.append(img);
    }
    const url = urls.get(v.name);
    if (img.getAttribute('src') !== url) img.src = url;
    img.alt = v.name;
  };

  const pick = i => {
    tab = i;
    show();
    tabs.children[i]?.focus();
  };

  // Take a new state. A partial one lists only the views that changed; the others stay as they were.
  const apply = d => {
    const partial = d.partial === true;
    const held = new Map(state.views.map(v => [v.name, v]));
    const fresh = d.views.filter(v => v.svg !== undefined);
    const views = partial
      ? state.views.map(v => ({...v, ...d.views.find(n => n.name === v.name)}))
      : d.views.map(v => (v.svg === undefined ? {...held.get(v.name), ...v} : v));
    state = {...state, ...d, views};
    const names = new Set(views.map(v => v.name));
    for (const [name, u] of urls) {
      if (!names.has(name)) {
        URL.revokeObjectURL(u);
        urls.delete(name);
      }
    }
    for (const v of fresh) {
      if (urls.has(v.name)) URL.revokeObjectURL(urls.get(v.name));
      urls.set(v.name, URL.createObjectURL(new Blob([v.svg], {type: 'image/svg+xml'})));
    }
    tab = Math.min(tab, Math.max(views.length - 1, 0));
    if (!partial) {
      tabs.replaceChildren(...views.map((v, i) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.setAttribute('role', 'tab');
        b.setAttribute('aria-controls', 'vecscript-canvas');
        b.textContent = v.name;
        b.title = v.name;
        b.onclick = () => pick(i);
        return b;
      }));
      buildGroups();
    }
    writeReadouts(d.views);
    show();
    busy();
    if (state.loading === true) say('Loading the project…');
    else say(currentError() ? 'Drawing failed; showing the last drawing that worked' : `Rendered in ${state.ms} ms`);
  };

  // Left and right arrows move between tabs, Home and End go to the first and the last
  const move = e => {
    const n = state.views.length;
    if (!n) return;
    const focused = [...tabs.children].indexOf(document.activeElement);
    const from = focused < 0 ? tab : focused;
    const step = {ArrowRight: 1, ArrowLeft: -1}[e.key];
    if (step) pick((from + step + n) % n);
    else if (e.key === 'Home') pick(0);
    else if (e.key === 'End') pick(n - 1);
    else return;
    e.preventDefault();
  };

  tabs.addEventListener('keydown', move);

  // The same keys work when nothing that takes typing has the focus; Z switches the zoom
  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.target !== document.body && e.target !== canvas) return;
    if (e.key === 'z' || e.key === 'Z') toggleZoom();
    else move(e);
  });

  // A mouse wheel over the tabs scrolls them sideways
  tabs.addEventListener('wheel', e => {
    if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
      tabs.scrollLeft += e.deltaY;
      e.preventDefault();
    }
  }, {passive: false});


  // ---- Inspector and zoom ----

  const remembered = k => {
    try {
      return localStorage.getItem('vecscript-' + k);
    } catch {
      return null;
    }
  };

  const remember = (k, v) => {
    try {
      localStorage.setItem('vecscript-' + k, v);
    } catch {
      return;
    }
  };

  // Collapse the inspector to a slim strip, or open it again
  const fold = closed => {
    panel.classList.toggle('collapsed', closed);
    collapse.setAttribute('aria-expanded', String(!closed));
    const t = closed ? 'Show the controls' : 'Hide the controls';
    collapse.setAttribute('aria-label', t);
    collapse.title = t;
    remember('inspector', closed ? 'closed' : 'open');
    requestAnimationFrame(measure);
  };

  collapse.addEventListener('click', () => fold(!panel.classList.contains('collapsed')));

  // Fit the drawing to the window, or show it at its actual size
  const setZoom = fit => {
    canvas.classList.toggle('fit-contain', fit);
    canvas.classList.toggle('fit-actual', !fit);
    zoom.textContent = fit ? 'Fit' : '100%';
    zoom.setAttribute('aria-pressed', String(!fit));
    zoom.setAttribute('aria-label', fit ? 'Zoom: fit to window' : 'Zoom: actual size');
    measure();
  };

  const toggleZoom = () => setZoom(!canvas.classList.contains('fit-contain'));

  zoom.addEventListener('click', toggleZoom);
  window.addEventListener('resize', measure);


  // ---- Sending the controls' values ----

  // Post one view's values; an older answer arriving after a newer one is dropped
  const send = name => {
    if (!flights.has(name)) flights.set(name, {sent: 0, applied: 0, ctl: null});
    const f = flights.get(name);
    const my = ++f.sent;
    if (f.ctl) f.ctl.abort();
    f.ctl = new AbortController();
    const t0 = performance.now();
    pending += 1;
    busy();
    say('Rendering…');
    fetch('/values?view=' + encodeURIComponent(name), {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(values(name)),
      signal: f.ctl.signal,
    })
      .then(r => r.json())
      .then(d => {
        if (my <= f.applied) return;
        f.applied = my;
        if (d.views === undefined) {
          fail(d.error);
          say('Value not accepted');
          return;
        }
        apply(d);
        if (!currentError()) say(`Rendered in ${d.ms} ms · ${Math.round(performance.now() - t0)} ms round trip`);
      })
      .catch(e => {
        if (e.name !== 'AbortError') {
          say('The preview server is not answering');
          connection('offline');
        }
      })
      .finally(() => {
        pending -= 1;
        busy();
      });
  };

  // Wait for a pause in the changes before sending; each view that changed sends its own values
  const later = e => {
    const g = e.target.closest('.view-controls');
    if (g) changed.add(g.dataset.view);
    clearTimeout(timer);
    timer = setTimeout(() => {
      timer = 0;
      const names = [...changed];
      changed.clear();
      names.forEach(send);
      busy();
    }, state.debounce);
    busy();
  };

  panel.addEventListener('input', later);
  panel.addEventListener('change', later);
  panel.addEventListener('submit', e => e.preventDefault());


  // ---- Following changes on disk ----

  // Fetch the state when the version differs from the one shown, one request at a time; the drawings the page
  // holds already are left out of it when the server knows which those are
  let fetching = false;
  let wanted = null;
  const follow = v => {
    wanted = v;
    if (fetching || wanted === state.version) return;
    fetching = true;
    const since = state.session === undefined ? '' : `?since=${state.version}&session=${state.session}`;
    fetch('/state' + since)
      .then(r => r.json())
      .then(d => {
        if (d.follow) tab = d.views.length - 1;
        apply(d);
      })
      .catch(() => {
        wanted = null;
      })
      .finally(() => {
        fetching = false;
        if (wanted !== null && wanted !== state.version) follow(wanted);
      });
  };

  // Poll the version, for a browser or server without event streams
  const poll = () => {
    connection('polling');
    setInterval(() => fetch('/version')
      .then(r => r.text())
      .then(v => {
        connection('polling');
        follow(Number(v));
      })
      .catch(() => connection('offline')), state.poll);
  };

  // Hear of each new version from the event stream, which reconnects by itself when the server comes back
  if (window.EventSource) {
    const events = new EventSource('/events');
    events.onopen = () => connection('live');
    events.onmessage = e => {
      connection('live');
      follow(Number(e.data));
    };
    events.onerror = () => {
      if (events.readyState === EventSource.CLOSED) poll();
      else connection('connecting');
    };
  } else {
    poll();
  }


  // ---- Start ----

  setZoom(canvas.classList.contains('fit-contain'));
  if (remembered('inspector') === 'closed') fold(true);
  if (state.follow) tab = state.views.length - 1;
  apply(state);

})();
