// Auto-dismiss flash messages after a few seconds
document.addEventListener('DOMContentLoaded', () => {
  // Apply CSS custom properties from data-css-vars="{...}" attributes.
  // Used instead of inline `style="--x: {{ jinja }}"` so editors don't
  // mistake Jinja template syntax for literal (invalid) CSS.
  document.querySelectorAll('[data-css-vars]').forEach((el) => {
    try {
      const vars = JSON.parse(el.dataset.cssVars);
      Object.entries(vars).forEach(([key, value]) => el.style.setProperty(key, value));
    } catch (e) {
      // ignore malformed data-css-vars, element just keeps default styling
    }
  });

  const flashWrap = document.getElementById('flash-wrap');
  if (flashWrap) {
    setTimeout(() => {
      flashWrap.querySelectorAll('.flash').forEach((el) => {
        el.style.transition = 'opacity 0.4s ease';
        el.style.opacity = '0';
        setTimeout(() => el.remove(), 400);
      });
    }, 4000);
  }

  // Quantity stepper widgets: <div class="qty-stepper" data-target="input-id">
  document.querySelectorAll('[data-qty-decrement]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const input = document.getElementById(btn.dataset.qtyDecrement);
      if (input) input.value = Math.max(1, parseInt(input.value || '1', 10) - 1);
    });
  });
  document.querySelectorAll('[data-qty-increment]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const input = document.getElementById(btn.dataset.qtyIncrement);
      const max = parseInt(input?.dataset.max || '999', 10);
      if (input) input.value = Math.min(max, parseInt(input.value || '1', 10) + 1);
    });
  });

  // Manual "Cek Status Pembayaran" button on order detail pages
  const syncBtn = document.getElementById('sync-status-btn');
  if (syncBtn) {
    syncBtn.addEventListener('click', () => {
      syncBtn.disabled = true;
      syncBtn.textContent = 'Mengecek...';
      fetch(syncBtn.dataset.syncUrl, { method: 'POST' })
        .then((r) => r.json())
        .then(() => { window.location.reload(); })
        .catch(() => {
          syncBtn.disabled = false;
          syncBtn.textContent = '🔄 Cek Status Pembayaran';
          alert('Gagal mengecek status. Coba lagi.');
        });
    });
  }
});
