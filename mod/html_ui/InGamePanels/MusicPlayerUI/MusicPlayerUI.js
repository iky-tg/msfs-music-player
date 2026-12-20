/* Music Player - panneau toolbar MSFS 2020/2024 (modele "ingamepanel-custom") */

(function () {
    // Affiche les erreurs JavaScript directement dans le panneau (zone rouge en bas)
    window.onerror = function (msg, src, line) {
        var d = document.getElementById('js-debug');
        if (d) d.textContent = 'ERR: ' + msg + ' (l.' + line + ')';
        return false;
    };
})();

var MP_BASE = (typeof TemplateElement !== 'undefined') ? TemplateElement : HTMLElement;

// Panneau ferme (commun a toutes les instances) : tant qu'il l'est, on n'interroge plus le moteur
var MP_CLOSED = false;

class IngamePanelMusicPlayer extends MP_BASE {
    constructor() {
        super(...arguments);
        this.started = false;
        this.panelActive = false;
        this.ingameUi = null;
        this.pollTimer = null;
        this.WS_URL = 'ws://127.0.0.1:8765';
        this.isPlaylistVisible = false;
        this.isLyricsVisible = false;
        this.playlist = [];
        this.playlistDirty = false;
        this.libVersion = -1;
        this.playlistBuilt = -1;
        this.trackItems = [];
        this.lastCurrent = 0;
        this.libTruncated = false;
        this.maxTracks = 0;
        this.seeking = false;
        this.volDragging = false;
        this.isMini = false;
        this.state = {
            is_playing: false, is_paused: false, current_track: 0, track_count: 0,
            track_name: '', track_artist: '', track_timer: 0, track_duration: 0,
            volume: 0.8, shuffle: 0, repeat: 0, sleep_timer: 0
        };
    }

    connectedCallback() {
        if (typeof super.connectedCallback === 'function') super.connectedCallback();
        var self = this;
        this.ingameUi = this.querySelector('ingame-ui');
        if (this.ingameUi && !this.ingameUi.mpListeners) {
            this.ingameUi.mpListeners = true;
            this.ingameUi.addEventListener('panelActive', function () {
                self.panelActive = true;
                MP_CLOSED = false;
                if (self.started) self.cmd('PANEL_SHOWN');
            });
            this.ingameUi.addEventListener('panelInactive', function () {
                self.panelActive = false;
                self.notifyClosed();
            });
        }
        // On attend que la page soit completement chargee avant de demarrer
        if (document.readyState === 'complete') {
            this.initialize();
        } else {
            window.addEventListener('load', function () { self.initialize(); });
        }
    }

    disconnectedCallback() {
        if (typeof super.disconnectedCallback === 'function') super.disconnectedCallback();
        if (this.pollTimer) { clearInterval(this.pollTimer); this.pollTimer = null; }
        this.started = false;
    }

    initialize() {
        if (this.started) return;
        this.started = true;
        var self = this;
        this.setStatus('JS OK', '#69f0ae');

        this.bind('btn-play-pause', function () { self.cmd('PLAY_PAUSE'); });
        this.bind('btn-next',       function () { self.cmd('NEXT'); });
        this.bind('btn-prev',       function () { self.cmd('PREV'); });
        this.bind('btn-shuffle',    function () { self.cmd('SHUFFLE'); });
        this.bind('btn-repeat',     function () { self.cmd('REPEAT'); });
        this.bind('btn-sleep',      function () { self.cmd('SLEEP'); });
        this.bind('btn-scan',       function () { self.cmd('SCAN'); });
        this.bind('btn-folder',     function () { self.cmd('CHOOSE_FOLDER'); });
        this.bind('btn-playlist',   function () { self.togglePlaylist(); });
        this.bind('btn-lyrics',     function () { self.toggleLyrics(); });
        this.bind('btn-mini',       function () { self.setMini(true); });
        this.bind('btn-expand',     function () { self.setMini(false); });
        this.bind('mini-play-pause', function () { self.cmd('PLAY_PAUSE'); });
        this.bind('mini-prev',      function () { self.cmd('PREV'); });
        this.bind('mini-next',      function () { self.cmd('NEXT'); });
        this.bind('mini-mute',      function () { self.toggleMute(); });
        this.bind('btn-mute',       function () { self.toggleMute(); });

        var vol = document.getElementById('volume-slider');
        if (vol) {
            // pendant que l'utilisateur fait glisser le curseur, l'etat recu du moteur ne le deplace pas
            vol.addEventListener('input', function () { self.volDragging = true; });
            vol.addEventListener('change', function () {
                self.volDragging = false;
                self.state.volume = parseInt(vol.value, 10) / 100;
                self.cmd('VOLUME', self.state.volume);
            });
        }

        this.setupSeekBar();
        this.setupMarquee();

        // Sans cadre : le cadre de MSFS est masque ; sa barre de titre, invisible, est placee
        // par-dessus le titre "MUSIC PLAYER" du lecteur pour servir de poignee de deplacement
        var panel = document.getElementById('MusicPlayerPanel');
        if (panel) panel.classList.add('mp-frameless');
        this.placeDragHandle();
        setInterval(function () { self.placeDragHandle(); }, 500);

        this.pollTimer = setInterval(function () { self.pollState(); }, 1000);
        this.cmd('SCAN');
    }

    // Titre : on libere la place prise par la zone "artiste" (vide) et on fait
    // defiler le texte quand il est plus long que la zone visible
    setupMarquee() {
        var self = this;
        var span = document.getElementById('current-track-name');
        if (!span || !span.parentNode) return;
        var box = span.parentNode;
        var art = document.getElementById('current-track-artist');
        if (art && art.parentNode) art.parentNode.style.display = 'none';
        box.style.overflow = 'hidden';
        span.style.display = 'inline-block';
        span.style.whiteSpace = 'nowrap';
        span.style.animation = 'none';
        this.mq = { text: '', x: 0, phase: 0, wait: 0 };
        setInterval(function () { self.marqueeTick(span, box); self.itemMarqueeTick(); }, 40);
    }

    // Liste des titres : un titre trop long (coupe avec "...") defile quand la souris passe dessus
    startItemMarquee(li, span) {
        if (this.lmq) this.stopItemMarquee(this.lmq.li, this.lmq.span);
        li.classList.add('mq');
        this.lmq = { li: li, span: span, x: 0, phase: 0, wait: 15 };
    }

    stopItemMarquee(li, span) {
        li.classList.remove('mq');
        span.style.transform = 'translateX(0px)';
        if (this.lmq && this.lmq.li === li) this.lmq = null;
    }

    itemMarqueeTick() {
        var m = this.lmq;
        if (!m) return;
        var visible = m.li.clientWidth - 16;              // largeur utile (padding 8px de chaque cote)
        var overflow = m.span.offsetWidth - visible;
        if (overflow <= 1) return;
        if (m.wait > 0) { m.wait--; return; }
        if (m.phase === 0) {
            m.x += 1;
            if (m.x >= overflow + 6) { m.phase = 1; m.wait = 40; }
        } else {
            m.x = 0; m.phase = 0; m.wait = 40;
        }
        m.span.style.transform = 'translateX(' + (-m.x) + 'px)';
    }

    marqueeTick(span, box) {
        var m = this.mq;
        if (span.textContent !== m.text) {
            m.text = span.textContent;
            m.x = 0; m.phase = 0; m.wait = 40;
            span.style.transform = 'translateX(0px)';
        }
        var overflow = span.offsetWidth - box.clientWidth;
        if (overflow <= 1) {
            if (m.x !== 0) { m.x = 0; span.style.transform = 'translateX(0px)'; }
            return;
        }
        if (m.wait > 0) { m.wait--; return; }
        if (m.phase === 0) {
            m.x += 1;
            if (m.x >= overflow + 6) { m.phase = 1; m.wait = 40; }
        } else {
            m.x = 0; m.phase = 0; m.wait = 40;
        }
        span.style.transform = 'translateX(' + (-m.x) + 'px)';
    }

    // Barre de lecture : clic ou glisser pour avancer / reculer dans la piste
    setupSeekBar() {
        var self = this;
        var bar = document.getElementById('progress-bar');
        if (!bar) return;
        bar.style.cursor = 'pointer';

        function ratioFromEvent(e) {
            var r = bar.getBoundingClientRect();
            if (!r.width) return 0;
            return Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
        }
        function preview(ratio) {
            var fill = document.getElementById('progress-fill');
            if (fill) fill.style.width = (ratio * 100) + '%';
            var el = document.getElementById('time-elapsed');
            if (el) el.textContent = self.fmtTime(ratio * self.state.track_duration);
        }

        bar.addEventListener('mousedown', function (e) {
            if (!(self.state.track_duration > 0)) return;
            self.seeking = true;
            preview(ratioFromEvent(e));
        });
        document.addEventListener('mousemove', function (e) {
            if (self.seeking) preview(ratioFromEvent(e));
        });
        document.addEventListener('mouseup', function (e) {
            if (!self.seeking) return;
            self.seeking = false;
            var ratio = ratioFromEvent(e);
            var pos = ratio * self.state.track_duration;
            self.state.track_timer = pos;
            self.cmd('SEEK', pos);
        });
    }

    // Affiche ou masque un element (icones)
    show(id, visible) {
        var el = document.getElementById(id);
        if (el) el.style.display = visible ? 'block' : 'none';
    }

    bind(id, fn) {
        var el = document.getElementById(id);
        if (el) el.addEventListener('click', fn);
    }

    setStatus(text, color) {
        var el = document.getElementById('ws-status');
        if (el) {
            el.textContent = text;
            if (color) el.style.color = color;
        }
    }

    // Envoie une commande au moteur Python (connexion ponctuelle)
    cmd(action, value) {
        var self = this;
        var msg = { action: action };
        if (value !== undefined) msg.value = value;
        this.oneShot(msg);
    }

    // Previent le moteur que le panneau est ferme (icone de la barre d'outils, ou MSFS en fin de vol) :
    // le moteur met la musique en pause. MSFS endort le panneau ferme, qui n'envoie ce message
    // qu'avec retard ; le moteur coupe de toute facon au bout de quelques secondes sans nouvelles.
    // Envoye deux fois (tout de suite, puis par le chemin habituel) pour plus de surete.
    notifyClosed() {
        MP_CLOSED = true;
        this.oneShot({ action: 'PANEL_CLOSED' }, true);
        this.oneShot({ action: 'PANEL_CLOSED' });
    }

    // Coupe / remet le son (l'affichage change tout de suite, sans attendre le moteur)
    toggleMute() {
        this.state.muted = !this.state.muted;
        this.showMute(this.state.muted);
        this.cmd('MUTE');
    }

    showMute(muted) {
        var ids = ['btn-mute', 'mini-mute'];
        for (var i = 0; i < ids.length; i++) {
            var b = document.getElementById(ids[i]);
            if (!b) continue;
            b.classList.toggle('muted', muted);
            b.title = muted ? 'Unmute' : 'Mute';
            var on = b.querySelector('.vol-on'), off = b.querySelector('.vol-off');
            if (on) on.style.display = muted ? 'none' : 'block';
            if (off) off.style.display = muted ? 'block' : 'none';
        }
        var vc = document.querySelector('#MusicPlayerUI_Template .volume-control');
        if (vc) vc.classList.toggle('muted', muted);
    }

    // Lecteur complet <-> mini-barre. Le panneau MSFS reste ouvert : la musique continue et le
    // moteur garde des nouvelles du panneau (detection de fin de vol intacte).
    setMini(mini) {
        this.isMini = !!mini;
        var t = document.getElementById('MusicPlayerUI_Template');
        if (t) t.classList.toggle('mini', this.isMini);
        this.placeDragHandle();
        if (!this.isMini) this.scrollToCurrent();
    }

    pollState() {
        if (MP_CLOSED) return;
        this.oneShot({ action: 'STATE' });
    }

    oneShot(msg, immediate) {
        var self = this;
        var done = false;
        // Heure de creation du message : le moteur s'en sert pour ignorer un message parti
        // AVANT le masquage mais arrive APRES (envoi differe de 500 ms)
        msg.t = Date.now();
        try {
            var ws = new WebSocket(this.WS_URL);
            ws.onopen = function () {
                if (immediate) {
                    try { ws.send(JSON.stringify(msg)); } catch (e) {}
                    return;
                }
                setTimeout(function () {
                    try { ws.send(JSON.stringify(msg)); } catch (e) {}
                }, 500);
            };
            ws.onmessage = function (e) {
                done = true;
                try {
                    var s = JSON.parse(e.data);
                    if (s && s.is_playing !== undefined) {
                        if (s.playlist) {
                            self.playlist = s.playlist;
                            self.libTruncated = !!s.truncated;
                            self.maxTracks = s.max_tracks || 0;
                            self.libVersion = s.library_version;
                            self.playlistDirty = true;
                        } else if (s.library_version !== undefined && s.library_version !== self.libVersion) {
                            self.requestList();   // la bibliotheque a change (nouveau dossier, scan...)
                        }
                        self.state = s;
                        self.updateUI();
                    }
                    self.setStatus('WS OK', '#69f0ae');
                } catch (err) {}
                try { ws.close(); } catch (e2) {}
            };
            ws.onerror = function () { if (!done) self.setStatus('WS KO', '#ff5252'); try { ws.close(); } catch (e3) {} };
            setTimeout(function () { try { ws.close(); } catch (e4) {} }, 3000);
        } catch (e) {
            this.setStatus('WS KO', '#ff5252');
        }
    }

    updateUI() {
        var s = this.state;
        var el;
        this.show('icon-play', !s.is_playing);
        this.show('icon-pause', !!s.is_playing);
        this.show('mini-icon-play', !s.is_playing);
        this.show('mini-icon-pause', !!s.is_playing);
        this.showMute(!!s.muted);
        el = document.getElementById('time-elapsed');
        if (el && !this.seeking) el.textContent = this.fmtTime(s.track_timer);
        el = document.getElementById('volume-slider');
        if (el && !this.volDragging && typeof s.volume === 'number') {
            var v = Math.round(s.volume * 100);
            if (parseInt(el.value, 10) !== v) el.value = v;
        }
        el = document.getElementById('time-total');
        if (el) el.textContent = this.fmtTime(s.track_duration);
        if (s.track_duration > 0 && !this.seeking) {
            el = document.getElementById('progress-fill');
            if (el) el.style.width = ((s.track_timer / s.track_duration) * 100) + '%';
        }
        el = document.getElementById('track-counter');
        if (el) el.textContent = s.current_track + '/' + s.track_count;
        el = document.getElementById('btn-shuffle');
        if (el) el.classList.toggle('active', s.shuffle === 1);
        el = document.getElementById('btn-repeat');
        if (el) el.classList.toggle('active', s.repeat > 0);
        this.show('repeat-one', s.repeat === 2);
        el = document.getElementById('status-msg');
        if (el) {
            el.textContent = s.message || '';
            el.style.display = s.message ? 'block' : 'none';
        }
        el = document.getElementById('btn-sleep');
        if (el) {
            var sleeping = s.sleep_timer > 0;
            el.classList.toggle('active', sleeping);
        }
        var lbl = document.getElementById('sleep-label');
        if (lbl) {
            lbl.textContent = (s.sleep_timer > 0) ? (Math.ceil(s.sleep_timer / 60) + 'm') : '';
            lbl.style.display = (s.sleep_timer > 0) ? 'inline' : 'none';
        }
        el = document.getElementById('current-track-name');
        if (el) el.textContent = this.trackLabel(s.track_name, s.track_artist) || '--';
        el = document.getElementById('current-track-artist');
        if (el) el.textContent = '';
        this.updatePlaylist();
    }

    updatePlaylist() {
        var listEl = document.getElementById('track-list');
        if (!listEl) return;
        var self = this;
        var count = this.state.track_count;
        // Si la liste des noms manque (moteur lance apres le jeu, par exemple), on la redemande
        if (count > 0 && this.playlist.length !== count) this.requestList();
        if (this.playlistBuilt !== count || this.playlistDirty) {
            this.playlistDirty = false;
            this.playlistBuilt = count;
            this.trackItems = [];
            this.lastCurrent = 0;
            listEl.innerHTML = '';
            // Des titres de section (un par dossier) ne s'affichent que s'il y a plusieurs dossiers
            var seen = {}, nFolders = 0;
            for (var k = 0; k < this.playlist.length; k++) {
                var fk = this.playlist[k].folder || '';
                if (!seen[fk]) { seen[fk] = true; nFolders++; }
            }
            var showSections = nFolders > 1;
            var lastFolder = null;
            for (var i = 1; i <= count; i++) {
                var info = this.playlist[i - 1];
                if (showSections && info && info.folder !== lastFolder) {
                    lastFolder = info.folder;
                    var head = document.createElement('li');
                    head.className = 'section';
                    head.textContent = lastFolder;
                    listEl.appendChild(head);
                }
                var li = document.createElement('li');
                var label = document.createElement('span');
                label.className = 'mp-t';
                label.textContent = i + '. ' + (info ? (this.trackLabel(info.title, info.artist) || '--') : '--');
                li.appendChild(label);
                (function (idx, item, lab) {
                    item.addEventListener('click', function () { self.cmd('PLAYTRACK', idx); });
                    item.addEventListener('mouseenter', function () { self.startItemMarquee(item, lab); });
                    item.addEventListener('mouseleave', function () { self.stopItemMarquee(item, lab); });
                })(i, li, label);
                listEl.appendChild(li);
                this.trackItems.push(li);
            }
            if (this.libTruncated) {
                var note = document.createElement('li');
                note.className = 'section';
                note.textContent = 'Limit reached: ' + this.maxTracks + ' tracks loaded';
                listEl.appendChild(note);
            }
        }
        for (var j = 0; j < this.trackItems.length; j++) {
            this.trackItems[j].classList.toggle('current', (j + 1) === this.state.current_track);
        }
        if (this.state.current_track !== this.lastCurrent) {
            this.lastCurrent = this.state.current_track;
            this.scrollToCurrent();
        }
    }

    // Demande la liste des pistes au moteur (au plus une fois toutes les 2 secondes)
    requestList() {
        var now = Date.now();
        if (!this.lastListReq || now - this.lastListReq > 2000) {
            this.lastListReq = now;
            this.cmd('LIST');
        }
    }

    // Fait defiler la liste pour montrer la piste en cours, seulement si elle n'est pas
    // deja visible (un clic sur une piste affichee ne fait pas bouger la liste)
    scrollToCurrent() {
        if (!this.isPlaylistVisible) return;
        var view = document.getElementById('playlist-view');
        var cur = this.trackItems[this.state.current_track - 1];
        if (!view || !cur) return;
        var vr = view.getBoundingClientRect();
        var cr = cur.getBoundingClientRect();
        if (cr.top >= vr.top && cr.bottom <= vr.bottom) return;
        view.scrollTop = Math.max(0, cur.offsetTop - view.clientHeight / 2 + cur.offsetHeight / 2);
    }

    togglePlaylist() {
        this.isPlaylistVisible = !this.isPlaylistVisible;
        var el = document.getElementById('playlist-view');
        if (el) el.classList.toggle('hidden', !this.isPlaylistVisible);
        if (this.isPlaylistVisible) this.scrollToCurrent();
        var btn = document.getElementById('btn-playlist');
        if (btn) btn.classList.toggle('active', this.isPlaylistVisible);
        if (this.isPlaylistVisible && this.isLyricsVisible) this.toggleLyrics();
    }

    toggleLyrics() {
        this.isLyricsVisible = !this.isLyricsVisible;
        var el = document.getElementById('lyrics-view');
        if (el) el.classList.toggle('hidden', !this.isLyricsVisible);
        var btn = document.getElementById('btn-lyrics');
        if (btn) btn.classList.toggle('active', this.isLyricsVisible);
        if (this.isLyricsVisible && this.isPlaylistVisible) this.togglePlaylist();
    }

    // Place la barre de titre MSFS (invisible) exactement sur le titre du lecteur
    // (sur la poignee a gauche de la mini-barre quand le lecteur est reduit)
    placeDragHandle() {
        var panel = document.getElementById('MusicPlayerPanel');
        var title = document.querySelector(this.isMini ? '#MusicPlayerUI_Template .mini-grip'
                                                       : '#MusicPlayerUI_Template .player-title');
        if (!panel || !title) return;
        var header = panel.querySelector('ingame-ui-header');
        if (!header) return;
        var pr = panel.getBoundingClientRect();
        var tr = title.getBoundingClientRect();
        if (!tr.width) return;
        var st = header.style;
        st.left = Math.round(tr.left - pr.left) + 'px';
        st.top = Math.round(tr.top - pr.top) + 'px';
        st.width = Math.round(tr.width) + 'px';
        st.height = st.minHeight = st.maxHeight = Math.round(tr.height + 4) + 'px';
    }

    trackLabel(title, artist) {
        if (title && artist) return title + ' - ' + artist;
        return title || artist || '';
    }

    fmtTime(s) {
        if (!s || s < 0) s = 0;
        var m = Math.floor(s / 60), sec = Math.floor(s % 60);
        return (m < 10 ? '0' : '') + m + ':' + (sec < 10 ? '0' : '') + sec;
    }
}

window.customElements.define('ingamepanel-custom', IngamePanelMusicPlayer);
if (typeof checkAutoload === 'function') checkAutoload();
