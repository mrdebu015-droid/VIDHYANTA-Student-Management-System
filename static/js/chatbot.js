(function () {
  var toggle     = document.getElementById('ai-chat-toggle');
  var panel      = document.getElementById('ai-chat-panel');
  var closeBtn   = document.getElementById('ai-chat-close');
  var form       = document.getElementById('ai-chat-form');
  var input      = document.getElementById('ai-chat-input');
  var messagesEl = document.getElementById('ai-chat-messages');
  var sendBtn    = document.getElementById('ai-chat-send');
  var loadingEl  = document.getElementById('ai-chat-loading');
  var scrollEl   = document.querySelector('.ai-chat-messages-scroll');

  if (!toggle || !panel || !messagesEl || !form || !input) return;

  var chatbotUrl = (typeof window.CHATBOT_URL === 'string' && window.CHATBOT_URL) || '/chatbot';
  var history    = [];
  var busy       = false;

  function scrollBottom() {
    if (scrollEl) scrollEl.scrollTop = scrollEl.scrollHeight;
  }

  function addBubble(text, who) {
    var row = document.createElement('div');
    row.className = 'ai-chat-row ' + (who === 'user' ? 'ai-chat-row-user' : 'ai-chat-row-bot');
    var bubble = document.createElement('div');
    bubble.className = 'ai-chat-bubble ' + (who === 'user' ? 'ai-chat-bubble-user' : 'ai-chat-bubble-bot');
    bubble.innerHTML = String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/\n/g, '<br>');
    row.appendChild(bubble);
    messagesEl.appendChild(row);
    scrollBottom();
  }

  function setLoading(on) {
    if (loadingEl) loadingEl.classList.toggle('d-none', !on);
    if (sendBtn) sendBtn.disabled = !!on;
    if (on) scrollBottom();
  }

  function unlock() {
    busy = false;
    setLoading(false);
    if (input) input.focus();
  }

  // ── Open/close using is-open class (matches your CSS) ──
  function setOpen(open) {
    panel.classList.toggle('is-open', open);
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) {
      if (input) setTimeout(function () { input.focus(); }, 200);
      scrollBottom();
    }
  }

  toggle.addEventListener('click', function () {
    setOpen(!panel.classList.contains('is-open'));
  });

  if (closeBtn) {
    closeBtn.addEventListener('click', function () { setOpen(false); });
  }

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') setOpen(false);
  });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (busy) return;

    var msg = (input.value || '').trim();
    if (!msg) return;

    input.value = '';
    busy = true;

    addBubble(msg, 'user');
    history.push({ role: 'user', text: msg });
    setLoading(true);

    fetch(chatbotUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      credentials: 'same-origin',
      body: JSON.stringify({
        message: msg,
        history: history.slice(0, -1).slice(-8)
      })
    })
    .then(function (res) {
      return res.text().then(function (raw) {
        return { status: res.status, raw: raw };
      });
    })
    .then(function (result) {
      var data = {};
      try { data = result.raw ? JSON.parse(result.raw) : {}; } catch (e) {}

      unlock();

      if (data.reply && String(data.reply).trim()) {
        var reply = String(data.reply).trim();
        addBubble(reply, 'bot');
        history.push({ role: 'model', text: reply });
      } else if (data.error && String(data.error).trim()) {
        addBubble('⚠️ ' + String(data.error).trim(), 'bot');
      } else {
        addBubble('Sorry, no response received. Please try again.', 'bot');
      }
    })
    .catch(function (err) {
      console.error('[Chatbot] fetch error:', err);
      unlock();
      addBubble('Network error. Please check your connection.', 'bot');
    });
  });

})();