(function () {
    var ME = window.ME, CSRF = window.CSRF;
    if (!ME) return;

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text !== undefined) e.textContent = text;
        return e;
    }

    var PENCIL = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></svg>';
    var TRASH = '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/></svg>';

    /* ---------- bottom sheet ---------- */
    var back = el('div', 'xs-back');
    var sheet = el('div', 'xs-sheet');
    back.style.display = 'none';
    sheet.style.display = 'none';
    document.body.appendChild(back);
    document.body.appendChild(sheet);

    function closeSheet() {
        back.style.display = 'none';
        sheet.style.display = 'none';
        sheet.innerHTML = '';
    }
    back.addEventListener('click', closeSheet);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeSheet(); });

    function openSheet(title) {
        sheet.innerHTML = '';
        sheet.appendChild(el('div', 'xs-handle'));
        sheet.appendChild(el('div', 'xs-title', title));
        var body = el('div', 'xs-body');
        sheet.appendChild(body);
        back.style.display = 'block';
        sheet.style.display = 'block';
        return body;
    }

    function postIdOf(post) {
        var b = post.querySelector('.like-btn[data-id]');
        return b ? b.dataset.id : null;
    }

    /* ---------- hashtags + mentions ---------- */
    function linkify(node) {
        var walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT, null);
        var texts = [];
        while (walker.nextNode()) texts.push(walker.currentNode);
        texts.forEach(function (t) {
            if (t.parentNode.closest('a')) return;
            var s = t.nodeValue;
            var re = /(^|\s)([#@][A-Za-z0-9_]+)/g;
            if (!re.test(s)) return;
            re.lastIndex = 0;
            var frag = document.createDocumentFragment();
            var last = 0, m;
            while ((m = re.exec(s))) {
                var start = m.index + m[1].length;
                frag.appendChild(document.createTextNode(s.slice(last, start)));
                var tag = m[2];
                var a = document.createElement('a');
                a.textContent = tag;
                if (tag.charAt(0) === '#') {
                    a.className = 'tag-link';
                    a.href = '/search/?q=' + encodeURIComponent(tag);
                } else {
                    a.className = 'mention-link';
                    a.href = '/u/' + tag.slice(1) + '/';
                }
                frag.appendChild(a);
                last = start + tag.length;
            }
            frag.appendChild(document.createTextNode(s.slice(last)));
            t.parentNode.replaceChild(frag, t);
        });
    }
    document.querySelectorAll('.post-caption, .post-text, .comment-text, .reel-caption p, .profile-bio').forEach(linkify);

    /* ---------- who liked ---------- */
    function showLikes(id) {
        var body = openSheet('Likes');
        body.appendChild(el('p', 'xs-note', 'Loading...'));
        fetch('/post/likes/' + id + '/')
        .then(function (r) { return r.json(); })
        .then(function (d) {
            body.innerHTML = '';
            if (!d.people.length) { body.appendChild(el('p', 'xs-note', 'No likes yet.')); return; }
            d.people.forEach(function (p) {
                var a = el('a', 'xs-person');
                a.href = p.url;
                var av = el('span', 'xs-av');
                if (p.avatar) {
                    var im = document.createElement('img');
                    im.src = p.avatar;
                    av.appendChild(im);
                } else {
                    av.textContent = p.username.charAt(0).toUpperCase();
                }
                a.appendChild(av);
                a.appendChild(el('span', '', p.username));
                body.appendChild(a);
            });
        });
    }

    /* ---------- edit caption ---------- */
    function currentCaption(post) {
        var cap = post.querySelector('.post-caption');
        if (cap) {
            var a = cap.querySelector('a');
            var t = cap.textContent;
            if (a) t = t.replace(a.textContent, '');
            return t.trim();
        }
        var tx = post.querySelector('.post-text');
        return tx ? tx.textContent.trim() : '';
    }

    function applyCaption(post, text) {
        var hasImg = !!post.querySelector('.post-media');
        if (hasImg) {
            var cap = post.querySelector('.post-caption');
            if (!text) { if (cap) cap.remove(); return; }
            if (!cap) {
                cap = el('div', 'post-caption');
                var likes = post.querySelector('.post-likes');
                likes.parentNode.insertBefore(cap, likes.nextSibling);
            }
            cap.innerHTML = '';
            var a = el('a', 'caption-user', ME);
            a.href = '/u/' + ME + '/';
            cap.appendChild(a);
            cap.appendChild(document.createTextNode(' ' + text));
            linkify(cap);
        } else {
            var tx = post.querySelector('.post-text');
            if (tx) { tx.textContent = text; linkify(tx); }
        }
    }

    function openEdit(post, id) {
        var body = openSheet('Edit caption');
        var ta = document.createElement('textarea');
        ta.className = 'xs-text';
        ta.rows = 4;
        ta.maxLength = 1000;
        ta.value = currentCaption(post);
        var err = el('p', 'xs-err');
        var save = el('button', 'xs-save', 'Save');
        save.type = 'button';
        save.addEventListener('click', function () {
            var fd = new FormData();
            fd.append('content', ta.value);
            save.disabled = true;
            fetch('/post/edit/' + id + '/', { method: 'POST', headers: { 'X-CSRFToken': CSRF }, body: fd })
            .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
            .then(function (res) {
                save.disabled = false;
                if (!res.ok) { err.textContent = 'A text-only post cannot be empty.'; return; }
                applyCaption(post, res.d.content);
                closeSheet();
            });
        });
        body.appendChild(ta);
        body.appendChild(err);
        body.appendChild(save);
        ta.focus();
    }

    /* ---------- bunny pop ---------- */
    function burst(post, media) {
        var h = el('div', 'xheart');
        h.innerHTML = '<svg></svg>';
        h.style.top = (media ? media.offsetTop + media.offsetHeight / 2 : post.offsetHeight / 2) + 'px';
        post.appendChild(h);
        setTimeout(function () { h.remove(); }, 1000);
    }

    /* ---------- wire up every post ---------- */
    document.querySelectorAll('.post').forEach(function (post) {
        var id = postIdOf(post);
        if (!id) return;
        var media = post.querySelector('.post-media');

        var likes = post.querySelector('.post-likes');
        if (likes) {
            likes.classList.add('xs-clickable');
            likes.addEventListener('click', function () { showLikes(id); });
        }

        var menu = post.querySelector('.post-top .dots-menu');
        if (menu) {
            var eb = el('button', 'edit-item');
            eb.type = 'button';
            eb.innerHTML = PENCIL + 'Edit';
            eb.addEventListener('click', function () { openEdit(post, id); });
                        menu.insertBefore(eb, menu.firstChild);

            var PIN = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 3l5 5-3 1-3 5 1 3-2 2-4-4-5 5-1-1 5-5-4-4 2-2 3 1 5-3z"/></svg>';
            var pinLabel = function () { return post.dataset.pinned === '1' ? 'Unpin from profile' : 'Pin to profile'; };
            var pb = el('button', 'edit-item');
            pb.type = 'button';
            pb.innerHTML = PIN + '<span>' + pinLabel() + '</span>';
            pb.addEventListener('click', function () {
                fetch('/post/pin/' + id + '/', { method: 'POST', headers: { 'X-CSRFToken': CSRF } })
                .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
                .then(function (res) {
                    menu.style.display = 'none';
                    if (!res.ok) {
                        var b = openSheet('Pin limit');
                        b.appendChild(el('p', 'xs-note', 'You can pin up to 3 posts on your profile.'));
                        return;
                    }
                    post.dataset.pinned = res.d.pinned ? '1' : '0';
                    pb.querySelector('span').textContent = pinLabel();
                });
            });
            menu.insertBefore(pb, eb.nextSibling);
        }

        var likeBtn = post.querySelector('.like-btn:not(.comment-toggle)');
        if (likeBtn) {
            likeBtn.addEventListener('click', function () {
                if (!likeBtn.classList.contains('liked')) burst(post, media);
            });
        }

        if (media) {
            media.addEventListener('dblclick', function () {
                if (likeBtn && !likeBtn.classList.contains('liked')) { likeBtn.click(); }
                else { burst(post, media); }
            });
        }
    });

    /* ---------- delete own reels (fallback button) ---------- */
    document.querySelectorAll('.reel-item').forEach(function (item) {
        if (item.querySelector('.r-dots')) return;
        var u = item.querySelector('.reel-user, .reel-author');
        var actions = item.querySelector('.reel-actions');
        if (!u || !actions) return;
        if (u.getAttribute('href') !== '/u/' + ME + '/') return;
        var b = el('button', 'reel-del');
        b.type = 'button';
        b.innerHTML = TRASH;
        b.addEventListener('click', function () {
            confirmDelete('Delete this reel?', "It will be removed for everyone and can't be brought back.", function () {
                deleteRequest('/reels/delete/' + item.dataset.id + '/', function () { item.remove(); });
            });
        });
        actions.appendChild(b);
    });
        var hm = /^#r(\d+)$/.exec(window.location.hash);
    if (hm) {
        var target = document.querySelector('.reel-item[data-id="' + hm[1] + '"]');
        if (target) setTimeout(function () { target.scrollIntoView(); }, 200);
    }
    /* ---------- install as app: service worker ---------- */
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js').catch(function () {});
    }

    /* ---------- @mention dropdown ---------- */
    var mBox = el('div', 'mention-box');
    mBox.style.display = 'none';
    document.body.appendChild(mBox);
    var mField = null, mStart = -1, mTimer = null;

    function hideMention() { mBox.style.display = 'none'; mField = null; }

    function pickMention(name) {
        if (!mField) return;
        var f = mField;
        var caret = f.selectionStart;
        f.value = f.value.slice(0, mStart) + '@' + name + ' ' + f.value.slice(caret);
        var pos = mStart + name.length + 2;
        hideMention();
        f.focus();
        f.setSelectionRange(pos, pos);
    }

    function showMention(field, users) {
        mBox.innerHTML = '';
        if (!users.length) { hideMention(); return; }
        users.forEach(function (u) {
            var row = el('div', 'mention-item');
            var av = el('span', 'mention-av');
            if (u.avatar) {
                var im = document.createElement('img');
                im.src = u.avatar;
                av.appendChild(im);
            } else {
                av.textContent = u.username.charAt(0).toUpperCase();
            }
            row.appendChild(av);
            row.appendChild(el('span', '', u.username));
            row.addEventListener('mousedown', function (e) { e.preventDefault(); pickMention(u.username); });
            mBox.appendChild(row);
        });
        var r = field.getBoundingClientRect();
        mBox.style.display = 'block';
        mBox.style.left = Math.max(8, r.left) + 'px';
        mBox.style.width = Math.min(r.width, window.innerWidth - 16) + 'px';
        var h = mBox.offsetHeight;
        mBox.style.top = ((r.top > h + 20) ? r.top - h - 6 : r.bottom + 6) + 'px';
    }

    document.addEventListener('input', function (e) {
        var f = e.target;
        var isText = f.tagName === 'TEXTAREA' || (f.tagName === 'INPUT' && f.type === 'text');
        if (!isText || f.name === 'q') return;
        var before = f.value.slice(0, f.selectionStart);
        var m = /(^|\s)@([A-Za-z0-9_]*)$/.exec(before);
        if (!m) { hideMention(); return; }
        mField = f;
        mStart = f.selectionStart - m[2].length - 1;
        clearTimeout(mTimer);
        mTimer = setTimeout(function () {
            fetch('/mention/search/?q=' + encodeURIComponent(m[2]))
            .then(function (r) { return r.json(); })
            .then(function (d) { if (mField === f) showMention(f, d.users); });
        }, 150);
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') hideMention(); });
    document.addEventListener('click', function (e) { if (!mBox.contains(e.target)) hideMention(); });
})();