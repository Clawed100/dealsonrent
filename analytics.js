// dealsonrent.com — Analytics & Event Tracking
// Lightweight, privacy-respecting analytics for dealsonrent.com
(function() {
  'use strict';

  const ANALYTICS_ENDPOINT = '/api/events';
  const SITE_KEY = 'dealsonrent';

  // Track page view
  function trackPageView() {
    send('pageview', {
      path: window.location.pathname,
      referrer: document.referrer || 'direct',
      title: document.title
    });
  }

  // Track custom event
  function trackEvent(name, data) {
    send('event', { name: name, ...data });
  }

  // Track CTA clicks
  function trackCTA(label) {
    send('cta_click', { label: label, path: window.location.pathname });
  }

  // Send event to backend
  function send(type, data) {
    const payload = {
      site: SITE_KEY,
      type: type,
      data: data,
      timestamp: new Date().toISOString(),
      ua: navigator.userAgent,
      screen: window.innerWidth + 'x' + window.innerHeight
    };

    // Use sendBeacon for reliability (won't block page unload)
    if (navigator.sendBeacon) {
      navigator.sendBeacon(ANALYTICS_ENDPOINT, JSON.stringify(payload));
    } else {
      fetch(ANALYTICS_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        keepalive: true
      }).catch(() => {});
    }
  }

  // Auto-track page views
  trackPageView();

  // Auto-track CTA button clicks
  document.addEventListener('click', function(e) {
    const btn = e.target.closest('.btn-green, .price-btn, .modal-submit');
    if (btn) {
      trackCTA(btn.textContent.trim());
    }
  });

  // Auto-track FAQ opens
  document.addEventListener('click', function(e) {
    const faq = e.target.closest('.faq-q');
    if (faq) {
      trackEvent('faq_open', { question: faq.textContent.trim() });
    }
  });

  // Auto-track modal opens
  const origOpen = window.openModal;
  if (typeof origOpen === 'function') {
    window.openModal = function(plan) {
      trackEvent('modal_open', { plan: plan || 'default' });
      origOpen(plan);
    };
  }

  // Auto-track scroll depth
  let maxScroll = 0;
  window.addEventListener('scroll', function() {
    const scrollPct = Math.round((window.scrollY / (document.body.scrollHeight - window.innerHeight)) * 100);
    if (scrollPct > maxScroll) maxScroll = scrollPct;
  });
  window.addEventListener('beforeunload', function() {
    if (maxScroll > 0) {
      trackEvent('scroll_depth', { max_percent: maxScroll });
    }
  });

  // Expose for manual tracking
  window._analytics = { trackEvent: trackEvent, trackCTA: trackCTA };
})();
