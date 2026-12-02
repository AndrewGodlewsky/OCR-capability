/* === SLIDE NAVIGATION AND UNIFORM STAGE SCALING === */
class SlidePresentation {
  constructor() {
    this.slides = [...document.querySelectorAll('.slide')];
    this.current = 0;
    this.editing = false;
    this.stage = document.getElementById('deckStage');
    this.count = document.getElementById('count');
    this.notes = document.getElementById('notes');
    this.prev = document.getElementById('prev');
    this.next = document.getElementById('next');
    this.prev.onclick = () => this.show(this.current - 1);
    this.next.onclick = () => this.show(this.current + 1);
    document.getElementById('notesToggle').onclick = () => this.toggleNotes();
    document.getElementById('editToggle').onclick = () => this.toggleEdit();
    document.getElementById('save').onclick = () => this.save();
    document.getElementById('full').onclick = async () => {
      try {
        if (document.fullscreenElement) await document.exitFullscreen();
        else await document.documentElement.requestFullscreen();
      } catch { this.showMessage('Full screen is unavailable here. Use the browser full-screen command.'); }
    };
    window.addEventListener('resize', () => this.scale());
    window.addEventListener('hashchange', () => this.fromHash());
    document.addEventListener('keydown', event => this.key(event));
    this.stage.addEventListener('click', event => {
      if (!this.editing || event.target.tagName.toLowerCase() !== 'text') return;
      const replacement = window.prompt('Edit this line. Keep it short enough to fit.', event.target.textContent);
      if (replacement !== null) event.target.textContent = replacement;
    });
    let startX = null;
    this.stage.addEventListener('touchstart', event => { startX = event.touches[0].clientX; }, {passive: true});
    this.stage.addEventListener('touchend', event => {
      if (startX === null || this.editing) return;
      const delta = event.changedTouches[0].clientX - startX;
      if (Math.abs(delta) > 60) this.show(this.current + (delta < 0 ? 1 : -1));
      startX = null;
    }, {passive: true});
    let lastWheel = 0;
    this.stage.addEventListener('wheel', event => {
      if (this.editing || Math.abs(event.deltaY) < 30 || Date.now() - lastWheel < 650) return;
      lastWheel = Date.now();
      this.show(this.current + Math.sign(event.deltaY));
    }, {passive: true});
    this.scale();
    this.fromHash();
  }
  scale() {
    const factor = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    const x = (window.innerWidth - 1920 * factor) / 2;
    const y = (window.innerHeight - 1080 * factor) / 2;
    this.stage.style.transform = `translate(${x}px,${y}px) scale(${factor})`;
  }
  fromHash() {
    const value = Number(window.location.hash.slice(1));
    this.show(Number.isInteger(value) && value > 0 ? value - 1 : 0);
  }
  show(index) {
    this.current = Math.max(0, Math.min(index, this.slides.length - 1));
    this.slides.forEach((slide, i) => {
      const active = i === this.current;
      slide.classList.toggle('active', active);
      slide.setAttribute('aria-hidden', String(!active));
      slide.inert = !active;
    });
    this.count.textContent = `${this.current + 1} / ${this.slides.length}`;
    this.prev.disabled = this.current === 0;
    this.next.disabled = this.current === this.slides.length - 1;
    document.getElementById('noteText').textContent = this.slides[this.current].querySelector('.speaker-note').content.textContent;
    // Some local-file viewers prohibit history updates; navigation still works.
    try { window.history.replaceState(null, '', `#${this.current + 1}`); } catch { /* No persistent slide link. */ }
  }
  toggleNotes() {
    this.notes.hidden = !this.notes.hidden;
    document.getElementById('notesToggle').setAttribute('aria-expanded', String(!this.notes.hidden));
  }
  toggleEdit() {
    this.editing = !this.editing;
    document.body.classList.toggle('editing', this.editing);
    document.getElementById('editToggle').setAttribute('aria-pressed', String(this.editing));
  }
  key(event) {
    if (event.ctrlKey || event.metaKey) {
      if (event.key.toLowerCase() === 's') { event.preventDefault(); this.save(); }
      return;
    }
    if (event.altKey || /INPUT|TEXTAREA|SELECT|BUTTON|A/.test(event.target.tagName) || event.target.isContentEditable) return;
    if (event.key.toLowerCase() === 'n') this.toggleNotes();
    else if (event.key.toLowerCase() === 'e') this.toggleEdit();
    else if (event.key === 'Escape') {
      if (!this.notes.hidden) this.toggleNotes();
      if (this.editing) this.toggleEdit();
    } else if (!this.editing) {
      const next = ['ArrowRight', 'ArrowDown', 'PageDown', ' '];
      const previous = ['ArrowLeft', 'ArrowUp', 'PageUp'];
      if (next.includes(event.key)) { event.preventDefault(); this.show(this.current + 1); }
      else if (previous.includes(event.key)) { event.preventDefault(); this.show(this.current - 1); }
      else if (event.key === 'Home') { event.preventDefault(); this.show(0); }
      else if (event.key === 'End') { event.preventDefault(); this.show(this.slides.length - 1); }
    }
  }
  showMessage(message) { window.alert(message); }
  /* === LOCAL DOWNLOAD; NO UPLOAD OR TELEMETRY === */
  save() {
    const copy = document.documentElement.cloneNode(true);
    copy.querySelector('body').classList.remove('editing');
    copy.querySelector('#editToggle').setAttribute('aria-pressed', 'false');
    copy.querySelector('#notes').hidden = true;
    copy.querySelector('#notesToggle').setAttribute('aria-expanded', 'false');
    const blob = new Blob(['<!doctype html>\n', copy.outerHTML], {type: 'text/html;charset=utf-8'});
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'document-json-management.html';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}
new SlidePresentation();
