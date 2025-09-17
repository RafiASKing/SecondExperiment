(function(){
  const state = {
    banner: 'character_event',
  };

  const els = {
    pity5: document.getElementById('pity5'),
    pity4: document.getElementById('pity4'),
    guarantee: document.getElementById('guarantee'),
    featuredImage: document.getElementById('featuredImage'),
    featuredText: document.getElementById('featuredText'),
    results: document.getElementById('results'),
    overlay: document.getElementById('overlay'),
    skipBtn: document.getElementById('skipBtn'),
    history: document.getElementById('history'),
    historyBody: document.getElementById('historyBody'),
    openHistory: document.getElementById('openHistory'),
    closeHistory: document.getElementById('closeHistory'),
    jade: document.getElementById('jade'),
    pass: document.getElementById('pass')
  };

  const STORAGE_KEY = 'hsr_gacha_state_v1';

  function defaultBannerState(banner){
    return { pity5: 0, pity4: 0, isGuaranteed: false, jade: 16000, pass: 100 };
  }

  function loadState(){
    const raw = localStorage.getItem(STORAGE_KEY);
    const data = raw ? JSON.parse(raw) : {};
    if(!data[state.banner]) data[state.banner] = defaultBannerState(state.banner);
    if(!data.history) data.history = [];
    return data;
  }

  function saveState(data){
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  }

  function setBanner(banner){
    state.banner = banner;
    const data = loadState();
    const b = data[banner];
    els.pity5.textContent = b.pity5;
    els.pity4.textContent = b.pity4;
    els.guarantee.textContent = b.isGuaranteed ? 'Yes' : 'No';
    if(els.jade) els.jade.textContent = b.jade;
    if(els.pass) els.pass.textContent = b.pass;
    // Fake featured asset text (image optional)
    if(banner === 'character_event'){
      els.featuredText.textContent = 'Featured 5★: Acheron';
      els.featuredImage.src = '/static/images/characters/acheron.png';
    } else if(banner === 'light_cone_event'){
      els.featuredText.textContent = 'Featured 5★ LC: Along the Passing Shore';
      els.featuredImage.src = '/static/images/lightcones/along_the_passing_shore.png';
    } else {
      els.featuredText.textContent = 'Stellar Warp — Standard Pool';
      els.featuredImage.src = '/static/images/ui/bg-stars.png';
    }
  }

  function pushHistory(items){
    const data = loadState();
    for(const it of items){
      data.history.unshift({ time: it.timestamp, name: it.name, rarity: it.rarity });
    }
    data.history = data.history.slice(0, 500);
    saveState(data);
  }

  function renderHistory(){
    const data = loadState();
    els.historyBody.innerHTML = data.history.map(h => `
      <tr>
        <td>${new Date(h.time).toLocaleString()}</td>
        <td>${h.name}</td>
        <td>${'★'.repeat(h.rarity)}</td>
      </tr>
    `).join('');
  }

  async function warp(pulls){
    const data = loadState();
    const b = data[state.banner];

    els.overlay.classList.remove('hidden');
    els.results.innerHTML = '';

    const resp = await fetch('/warp', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        banner_type: state.banner,
        pulls,
        pity_5_star: b.pity5,
        pity_4_star: b.pity4,
        is_guaranteed: b.isGuaranteed
      })
    });
    const out = await resp.json();

    // Update local state
    b.pity5 = out.new_pity_5_star;
    b.pity4 = out.new_pity_4_star;
    b.isGuaranteed = out.is_guaranteed;
    saveState(data);

    // Animate reveal; show one by one for x10
    const items = out.results;
    let skipped = false;

    function showAll(){
      els.results.innerHTML = items.map(renderCard).join('');
      els.overlay.classList.add('hidden');
      pushHistory(items);
      setBanner(state.banner);
    }

    els.skipBtn.onclick = () => { skipped = true; showAll(); };

    if(pulls === 1){
      await revealOne(items[0]);
      showAll();
      return;
    }

    for(const it of items){
      if(skipped) break;
      await revealOne(it);
    }
    showAll();
  }

  function rarityClass(r){ return r === 5 ? 'star5' : r === 4 ? 'star4' : 'star3'; }

  function renderCard(it){
    return `
      <div class="card ${rarityClass(it.rarity)} reveal">
        ${it.image ? `<img src="${it.image}" alt="${it.name}"/>` : ''}
        <div class="label">${it.name} — ${'★'.repeat(it.rarity)}</div>
      </div>
    `;
  }

  function wait(ms){ return new Promise(res => setTimeout(res, ms)); }

  async function revealOne(it){
    // Simulate warp glow by waiting + changing overlay glow color by rarity
    const gate = document.querySelector('.gate');
    if(it.rarity === 5){ gate.style.boxShadow = 'inset 0 0 80px rgba(241,196,15,0.45), 0 0 120px rgba(241,196,15,0.45)'; }
    else if(it.rarity === 4){ gate.style.boxShadow = 'inset 0 0 70px rgba(166,107,255,0.4), 0 0 120px rgba(166,107,255,0.45)'; }
    else { gate.style.boxShadow = 'inset 0 0 60px rgba(90,169,255,0.35), 0 0 100px rgba(90,169,255,0.35)'; }

    await wait(500);
    els.results.insertAdjacentHTML('beforeend', renderCard(it));
    await wait(250);
  }

  // Wire UI
  document.querySelectorAll('.banner-btn').forEach(btn => {
    btn.addEventListener('click', () => setBanner(btn.dataset.banner));
  });
  document.getElementById('warp1').addEventListener('click', () => warp(1));
  document.getElementById('warp10').addEventListener('click', () => warp(10));

  els.openHistory.addEventListener('click', () => { renderHistory(); els.history.classList.remove('hidden'); });
  els.closeHistory.addEventListener('click', () => els.history.classList.add('hidden'));

  // Init
  setBanner('character_event');
})();
