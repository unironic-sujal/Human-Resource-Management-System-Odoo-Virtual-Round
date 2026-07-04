function apiFetch(url, options) {
    var opts = options || {};
    var headers = opts.headers || {};
    headers['Content-Type'] = headers['Content-Type'] || 'application/json';

    var csrfToken = getCookie('csrf_token');
    if (csrfToken && opts.method && opts.method !== 'GET') {
        headers['X-CSRF-Token'] = csrfToken;
    }

    return fetch(url, {
        method: opts.method || 'GET',
        headers: headers,
        body: opts.body || null,
        credentials: 'same-origin'
    }).then(function (resp) {
        if (resp.status === 401) {
            var path = window.location.pathname;
            if (path !== '/login' && path !== '/register') {
                window.location.href = '/login';
            }
            return Promise.reject({ error: 'Session expired' });
        }
        return resp.json().then(function (data) {
            if (!resp.ok) return Promise.reject(data);
            return data;
        });
    });
}


function getCookie(name) {
    var match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
    return match ? match[2] : null;
}


function showToast(message, type) {
    type = type || 'info';
    var container = document.getElementById('toastContainer');
    if (!container) return;

    var toast = document.createElement('div');
    toast.className = 'toast toast-' + type;

    var msgSpan = document.createElement('span');
    msgSpan.textContent = message;
    toast.appendChild(msgSpan);

    var closeBtn = document.createElement('button');
    closeBtn.className = 'toast-close';
    closeBtn.textContent = '\u00d7';
    closeBtn.addEventListener('click', function () { removeToast(toast); });
    toast.appendChild(closeBtn);

    container.appendChild(toast);

    setTimeout(function () { removeToast(toast); }, 4000);
}


function removeToast(el) {
    if (!el || el.classList.contains('removing')) return;
    el.classList.add('removing');
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 250);
}


function formatDate(dateStr) {
    if (!dateStr) return '-';
    var d = new Date(dateStr);
    return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
}


function formatTime(timeStr) {
    if (!timeStr) return '-';
    var parts = timeStr.split(':');
    var h = parseInt(parts[0], 10);
    var m = parts[1];
    var ampm = h >= 12 ? 'PM' : 'AM';
    h = h % 12 || 12;
    return h + ':' + m + ' ' + ampm;
}


function debounce(fn, delay) {
    var timer;
    return function () {
        var ctx = this, args = arguments;
        clearTimeout(timer);
        timer = setTimeout(function () { fn.apply(ctx, args); }, delay);
    };
}


document.addEventListener('DOMContentLoaded', function () {
    var path = window.location.pathname;
    var isAuthPage = (path === '/login' || path === '/register');
    initAvatarDropdown();
    initNavActive();
    if (!isAuthPage) {
        loadUserInfo();
    }
});


function initAvatarDropdown() {
    var trigger = document.getElementById('avatarDropdownTrigger');
    var dropdown = document.getElementById('avatarDropdown');
    if (!trigger || !dropdown) return;

    trigger.addEventListener('click', function (e) {
        e.stopPropagation();
        dropdown.classList.toggle('visible');
    });

    document.addEventListener('click', function () {
        dropdown.classList.remove('visible');
    });

    var logoutBtn = document.getElementById('dropdownLogout');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', function () {
            apiFetch('/api/auth/logout', { method: 'POST' }).then(function () {
                window.location.href = '/login';
            }).catch(function () {
                window.location.href = '/login';
            });
        });
    }
}


function initNavActive() {
    var path = window.location.pathname;
    var links = document.querySelectorAll('.nav-link');
    links.forEach(function (link) {
        link.classList.remove('active');
        if (link.getAttribute('href') === path) {
            link.classList.add('active');
        }
    });
}


function loadUserInfo() {
    var avatarImg = document.getElementById('navAvatarImg');
    var companyName = document.getElementById('companyName');
    if (!avatarImg) return;

    apiFetch('/api/auth/me').then(function (data) {
        var user = data.user;
        if (user.profile_picture) {
            avatarImg.src = '/uploads/avatars/' + user.profile_picture;
        }
        if (user.company_name && companyName) {
            companyName.textContent = user.company_name;
        }
        if (user.company_logo) {
            var logoEl = document.getElementById('navLogo');
            if (logoEl) {
                var img = document.createElement('img');
                img.src = '/uploads/logos/' + user.company_logo;
                img.alt = user.company_name;
                logoEl.insertBefore(img, logoEl.firstChild);
            }
        }

        window._currentUser = user;
    }).catch(function () {});
}


function createElementWithText(tag, text, className) {
    var el = document.createElement(tag);
    if (text) el.textContent = text;
    if (className) el.className = className;
    return el;
}
