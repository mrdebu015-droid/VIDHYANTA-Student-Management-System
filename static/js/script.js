// filepath: static/js/script.js
/**
 * Main application JavaScript
 * Includes chatbot initialization for logged-in users
 */

(function () {
  'use strict';

  // ============================================
  // CHATBOT INITIALIZATION (only for logged-in users)
  // ============================================
  function initChatbot() {
    // Check if chatbot elements exist before initializing
    var toggle = document.getElementById('ai-chat-toggle');
    var panel = document.getElementById('ai-chat-panel');
    
    // Exit if chatbot elements don't exist (user not logged in)
    if (!toggle || !panel) {
      return;
    }

    console.log('[Chatbot] Initializing...');

    // Get all required elements
    var closeBtn = document.getElementById('ai-chat-close');
    var form = document.getElementById('ai-chat-form');
    var input = document.getElementById('ai-chat-input');
    var messagesEl = document.getElementById('ai-chat-messages');
    var sendBtn = document.getElementById('ai-chat-send');
    var loadingEl = document.getElementById('ai-chat-loading');
    var scrollEl = document.querySelector('.ai-chat-messages-scroll');

    // Debug: Log element status
    console.log('[Chatbot] Elements found:', {
      toggle: !!toggle,
      panel: !!panel,
      closeBtn: !!closeBtn,
      form: !!form,
      input: !!input,
      messagesEl: !!messagesEl,
      sendBtn: !!sendBtn,
      loadingEl: !!loadingEl,
      scrollEl: !!scrollEl
    });

    // Exit if critical elements are missing
    if (!messagesEl || !form || !input) {
      console.error('[Chatbot] Missing critical elements, aborting init');
      return;
    }

    // Configuration
    var chatbotUrl = (typeof window.CHATBOT_URL === 'string' && window.CHATBOT_URL) || '/chatbot';
    var history = [];
    var busy = false;

    console.log('[Chatbot] Using URL:', chatbotUrl);

    // Scroll to bottom of messages
    function scrollBottom() {
      if (scrollEl) {
        scrollEl.scrollTop = scrollEl.scrollHeight;
      }
    }

    // Add a message bubble to the chat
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

    // Set loading state
    function setLoading(on) {
      if (loadingEl) {
        if (on) {
          loadingEl.classList.remove('d-none');
        } else {
          loadingEl.classList.add('d-none');
        }
      }
      if (sendBtn) {
        sendBtn.disabled = on;
      }
      if (input) {
        input.disabled = on;
      }
      if (on) {
        scrollBottom();
      }
    }

    // Unlock input after response
    function unlock() {
      busy = false;
      setLoading(false);
      if (input) {
        input.value = '';
        input.focus();
      }
      console.log('[Chatbot] Unlocked, ready for next message');
    }

    // Open/close panel using is-open class
    function setOpen(open) {
      if (open) {
        panel.classList.add('is-open');
        toggle.setAttribute('aria-expanded', 'true');
        if (input) {
          setTimeout(function () {
            if (input) input.focus();
          }, 200);
        }
        scrollBottom();
      } else {
        panel.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
      }
    }

    // Toggle button click handler - WITH Z-INDEX FIX
    toggle.addEventListener('click', function (e) {
      e.stopPropagation();
      e.preventDefault();
      console.log('[Chatbot] Toggle button clicked');
      var isOpen = panel.classList.contains('is-open');
      console.log('[Chatbot] Current state:', isOpen ? 'open' : 'closed');
      setOpen(!isOpen);
    });

    // Close button handler
    if (closeBtn) {
      closeBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        e.preventDefault();
        console.log('[Chatbot] Close button clicked');
        setOpen(false);
      });
    }

    // Escape key to close
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        setOpen(false);
      }
    });

    // Form submission handler
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      console.log('[Chatbot] Form submitted');

      // Prevent multiple requests
      if (busy) {
        console.log('[Chatbot] Busy, ignoring submit');
        return;
      }

      var msg = (input.value || '').trim();
      if (!msg) {
        console.log('[Chatbot] Empty message, ignoring');
        return;
      }

      console.log('[Chatbot] Sending message:', msg);

      // Set busy state immediately
      busy = true;
      input.value = '';
      setLoading(true);

      // Add user message
      addBubble(msg, 'user');
      history.push({ role: 'user', text: msg });

      // Make fetch request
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
        console.log('[Chatbot] Response status:', res.status);
        return res.text().then(function (raw) {
          console.log('[Chatbot] Response raw:', raw);
          return { status: res.status, raw: raw };
        });
      })
      .then(function (result) {
        var data = {};
        try {
          data = result.raw ? JSON.parse(result.raw) : {};
        } catch (e) {
          console.error('[Chatbot] JSON parse error:', e);
        }

        console.log('[Chatbot] Parsed data:', data);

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
        console.error('[Chatbot] Fetch error:', err);
        addBubble('Network error. Please check your connection.', 'bot');
      })
      .finally(function () {
        // Always unlock, regardless of success/failure
        console.log('[Chatbot] Request completed, unlocking');
        unlock();
      });
    });

    console.log('[Chatbot] Initialization complete');
  }

  // ============================================
  // OTHER APP FUNCTIONS (theme toggle, etc.)
  // ============================================
  function initApp() {
    // Theme toggle function
    window.toggleTheme = function() {
      var body = document.body;
      var icon = document.getElementById('theme-icon');
      if (body.getAttribute('data-theme') === 'dark') {
        body.setAttribute('data-theme', 'light');
        if (icon) icon.className = 'fas fa-moon';
        localStorage.setItem('theme', 'light');
      } else {
        body.setAttribute('data-theme', 'dark');
        if (icon) icon.className = 'fas fa-sun';
        localStorage.setItem('theme', 'dark');
      }
    };

    // Apply saved theme
    var savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
      document.body.setAttribute('data-theme', 'dark');
      var icon = document.getElementById('theme-icon');
      if (icon) icon.className = 'fas fa-sun';
    }
  }

  // Initialize everything when DOM is ready
  function init() {
    initApp();
    initChatbot();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})();