/* === LOCAL COST CONTROLS === */
(() => {
  const form = document.getElementById('costForm');
  const money = n => new Intl.NumberFormat('en-US', {style:'currency', currency:'USD', maximumFractionDigits:2}).format(n);
  const update = () => {
    const p = {};
    for (const input of form.querySelectorAll('input')) p[input.name] = input.value.trim() === '' ? NaN : Number(input.value);
    try {
      const r = AzureCost.estimate(p);
      document.getElementById('costError').textContent = '';
      for (const key of ['processing','cloud','review','total']) document.getElementById(key+'Value').textContent = money(r[key]);
      document.getElementById('reviewHours').textContent = `${r.reviewHours.toFixed(1)} reviewer hours / month`;
      document.getElementById('costBreakdown').textContent = `${money(r.content)} content + ${money(r.context)} contextualization + ${money(r.model)} model usage + ${money(p.platform)} platform allowance`;
    } catch (error) {
      document.getElementById('costError').textContent = error.message;
      for (const key of ['processing','cloud','review','total']) document.getElementById(key+'Value').textContent = '—';
      document.getElementById('reviewHours').textContent = '';
      document.getElementById('costBreakdown').textContent = '';
    }
  };
  form.addEventListener('input', update);
  form.addEventListener('submit', event => event.preventDefault());
  document.getElementById('resetCosts').addEventListener('click', () => {form.reset(); update();});
  update();
})();
