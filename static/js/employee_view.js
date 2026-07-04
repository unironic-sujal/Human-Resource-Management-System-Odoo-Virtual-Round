document.addEventListener('DOMContentLoaded', function () {
    if (typeof EMP_ID === 'undefined') return;

    initViewTabs();
    loadEmployeeDetail(EMP_ID);
});


function initViewTabs() {
    document.querySelectorAll('#evTabs .tab-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            document.querySelectorAll('#evTabs .tab-btn').forEach(function (b) { b.classList.remove('active'); });
            document.querySelectorAll('#employeeViewWrap > .tab-content').forEach(function (c) { c.classList.remove('active'); });
            btn.classList.add('active');
            document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
        });
    });
}


function loadEmployeeDetail(id) {
    apiFetch('/api/employees/' + id).then(function (data) {
        var emp = data.employee;
        renderEmployeeView(emp);
    }).catch(function () {
        showToast('Failed to load employee details', 'error');
    });
}


function renderEmployeeView(emp) {
    setText('evName', emp.first_name + ' ' + emp.last_name);
    setText('evLoginId', emp.login_id);
    setText('evEmail', emp.email);
    setText('evPhone', emp.phone || '-');
    setText('evDept', emp.department || '-');
    setText('evPosition', emp.job_position || '-');
    setText('evLocation', emp.location || '-');

    var avatarImg = document.getElementById('evAvatarImg');
    if (avatarImg && emp.profile_picture) {
        avatarImg.src = '/uploads/avatars/' + emp.profile_picture;
    }

    var statusEl = document.getElementById('evStatus');
    if (statusEl) {
        statusEl.replaceChildren();
        var dot = document.createElement('span');
        dot.className = 'status-dot ' + mapStatus(emp.status);
        statusEl.appendChild(dot);
        statusEl.appendChild(document.createTextNode(' ' + (emp.status || 'absent')));
    }

    setText('evAbout', emp.about || '-');
    setText('evLoveJob', emp.love_about_job || '-');

    var skillsList = document.getElementById('evSkills');
    skillsList.replaceChildren();
    (emp.skills || []).forEach(function (s) {
        skillsList.appendChild(createElementWithText('span', s.name, 'tag'));
    });

    var certsList = document.getElementById('evCerts');
    certsList.replaceChildren();
    (emp.certifications || []).forEach(function (c) {
        var item = document.createElement('div');
        item.className = 'cert-item';
        item.appendChild(createElementWithText('div', c.name, 'cert-name'));
        certsList.appendChild(item);
    });

    if (window._currentUser && window._currentUser.role === 'admin') {
        document.getElementById('evPrivateTab').style.display = '';
        setText('evJoinDate', emp.date_of_joining || '-');
        setText('evNationality', emp.nationality || '-');
        var g = emp.gender;
        setText('evGender', g ? g.charAt(0).toUpperCase() + g.slice(1) : '-');
    }
}


function mapStatus(status) {
    switch (status) {
        case 'present': return 'online';
        case 'leave': return 'on-leave';
        case 'half_day': return 'online';
        case 'absent': return 'absent';
        default: return 'offline';
    }
}


function setText(id, val) {
    var el = document.getElementById(id);
    if (el) el.textContent = val;
}
