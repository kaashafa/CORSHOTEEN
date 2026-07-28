document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-css-vars]').forEach((el) => {
    try {
      const vars = JSON.parse(el.dataset.cssVars);
      Object.entries(vars).forEach(([key, value]) => el.style.setProperty(key, value));
    } catch (e) {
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

  // Star rating picker 
  document.querySelectorAll('.rating-picker').forEach((picker) => {
    const stars = picker.querySelectorAll('span');
    const input = picker.parentElement.querySelector('input[name="rating"]');
    stars.forEach((star, idx) => {
      star.addEventListener('click', () => {
        if (input) input.value = idx + 1;
        stars.forEach((s, i) => { s.textContent = i <= idx ? '★' : '☆'; });
      });
    });
  });

  // Manual "Cek Status Pembayaran" 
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
