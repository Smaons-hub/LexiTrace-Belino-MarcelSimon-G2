(function () {
  var ASSERTIVE_LEVELS = ['danger', 'warning'];
  var DELAY_MS = 300;
  var CLEAR_AFTER_MS = 5000;

  function announce() {
    var statusRegion = document.getElementById('live-status');
    var alertRegion = document.getElementById('live-alert');
    if (!statusRegion || !alertRegion) {
      return;
    }
    var polite = [];
    var assertive = [];
    var messages = document.querySelectorAll('[data-message-level]');
    Array.prototype.forEach.call(messages, function (message) {
      var textElement = message.querySelector('.message-text') || message;
      var text = textElement.textContent.trim();
      if (!text) {
        return;
      }
      if (ASSERTIVE_LEVELS.indexOf(message.getAttribute('data-message-level')) !== -1) {
        assertive.push(text);
      } else {
        polite.push(text);
      }
    });
    statusRegion.textContent = polite.join(' ');
    alertRegion.textContent = assertive.join(' ');
    if (polite.length || assertive.length) {
      window.setTimeout(function () {
        statusRegion.textContent = '';
        alertRegion.textContent = '';
      }, CLEAR_AFTER_MS);
    }
  }

  function scheduleAnnouncement() {
    window.setTimeout(announce, DELAY_MS);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', scheduleAnnouncement);
  } else {
    scheduleAnnouncement();
  }
})();
