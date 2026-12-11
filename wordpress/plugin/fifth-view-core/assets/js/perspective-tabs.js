/**
 * Accessible Five-Perspective Switcher (Progressive Enhancement)
 * Zero network calls, zero ad refreshes, shareable #perspective= hash state.
 */
(function () {
  'use strict';

  var VALID_KEYS = ['far_left', 'centre_left', 'centre', 'centre_right', 'far_right'];

  function initSwitcher(root) {
    var tabs = Array.prototype.slice.call(root.querySelectorAll('[role="tab"]'));
    var panels = Array.prototype.slice.call(root.querySelectorAll('[role="tabpanel"]'));
    if (!tabs.length || !panels.length) return;

    root.classList.add('fv-js-enabled');

    function activate(key, updateHash) {
      if (VALID_KEYS.indexOf(key) === -1) {
        key = 'centre';
      }
      tabs.forEach(function (tab) {
        var selected = tab.getAttribute('data-perspective') === key;
        tab.setAttribute('aria-selected', selected ? 'true' : 'false');
        tab.setAttribute('tabindex', selected ? '0' : '-1');
      });
      panels.forEach(function (panel) {
        var isTarget = panel.id === 'fv-panel-' + key;
        if (isTarget) {
          panel.removeAttribute('hidden');
          panel.removeAttribute('data-fv-inactive');
        } else {
          panel.setAttribute('hidden', '');
          panel.setAttribute('data-fv-inactive', 'true');
        }
      });

      if (updateHash && window.history && window.history.replaceState) {
        window.history.replaceState(null, '', '#perspective=' + key);
      }

      // Dispatch lightweight non-PII custom event for optional analytics (never refreshes ads).
      root.dispatchEvent(new CustomEvent('fv:perspective-changed', {
        bubbles: true,
        detail: { perspective: key }
      }));
    }

    tabs.forEach(function (tab, idx) {
      tab.addEventListener('click', function () {
        activate(tab.getAttribute('data-perspective'), true);
      });

      tab.addEventListener('keydown', function (e) {
        var nextIdx = null;
        if (e.key === 'ArrowRight') nextIdx = (idx + 1) % tabs.length;
        else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + tabs.length) % tabs.length;
        else if (e.key === 'Home') nextIdx = 0;
        else if (e.key === 'End') nextIdx = tabs.length - 1;

        if (nextIdx !== null) {
          e.preventDefault();
          tabs[nextIdx].focus();
          activate(tabs[nextIdx].getAttribute('data-perspective'), true);
        }
      });
    });

    // Check URL hash on initial load (#perspective=far_left)
    var hashMatch = window.location.hash.match(/perspective=([a-z_]+)/);
    var initialKey = hashMatch ? hashMatch[1] : (root.getAttribute('data-fv-default') || 'centre');
    activate(initialKey, false);
  }

  document.addEventListener('DOMContentLoaded', function () {
    var roots = document.querySelectorAll('.fv-article-root');
    Array.prototype.forEach.call(roots, initSwitcher);
  });
})();
