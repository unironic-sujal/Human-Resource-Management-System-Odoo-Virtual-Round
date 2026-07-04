var currentYear, currentMonth;

document.addEventListener('DOMContentLoaded', function () {
    var now = new Date();
    currentYear = now.getFullYear();
    currentMonth = now.getMonth() + 1;

    loadMonthlyData();
    initMonthNav();

    setTimeout(function () {
        if (window._currentUser && window._currentUser.role === 'admin') {
            document.getElementById('adminTodaySection').style.display = '';
            loadTodayAll();
        }
    }, 600);
});


function initMonthNav() {
    document.getElementById('prevMonth').addEventListener('click', function () {
        currentMonth--;
        if (currentMonth < 1) { currentMonth = 12; currentYear--; }
        loadMonthlyData();
    });
    document.getElementById('nextMonth').addEventListener('click', function () {
        currentMonth++;
        if (currentMonth > 12) { currentMonth = 1; currentYear++; }
        loadMonthlyData();
    });
}


function loadMonthlyData() {
    var monthNames = ['January','February','March','April','May','June',
                      'July','August','September','October','November','December'];
    document.getElementById('monthLabel').textContent = monthNames[currentMonth - 1] + ' ' + currentYear;

    apiFetch('/api/attendance/monthly?year=' + currentYear + '&month=' + currentMonth)
    .then(function (data) {
        renderSummary(data.summary);
        renderTable(data.records || []);
    }).catch(function () {
        showToast('Failed to load attendance data', 'error');
    });
}


function renderSummary(s) {
    setText('sumPresent', s.present);
    setText('sumAbsent', s.absent);
    setText('sumLeave', s.leave);
    setText('sumHours', s.total_hours);
    setText('sumExtra', s.extra_hours);
}


function renderTable(records) {
    var tbody = document.getElementById('attendanceTbody');
    tbody.replaceChildren();

    if (records.length === 0) {
        var tr = document.createElement('tr');
        var td = document.createElement('td');
        td.colSpan = 6;
        td.style.textAlign = 'center';
        td.style.padding = '2rem';
        td.textContent = 'No attendance records for this month';
        td.style.color = 'var(--text-muted)';
        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
    }

    records.forEach(function (r) {
        var tr = document.createElement('tr');
        tr.appendChild(createElementWithText('td', formatDate(r.date)));
        tr.appendChild(createElementWithText('td', r.check_in ? formatTime(r.check_in) : '-'));
        tr.appendChild(createElementWithText('td', r.check_out ? formatTime(r.check_out) : '-'));
        tr.appendChild(createElementWithText('td', r.work_hours !== null ? r.work_hours + ' hrs' : '-'));
        tr.appendChild(createElementWithText('td', r.extra_hours > 0 ? '+' + r.extra_hours : '-'));

        var statusTd = document.createElement('td');
        var badge = createElementWithText('span', r.status, 'badge badge-' + statusBadge(r.status));
        statusTd.appendChild(badge);
        tr.appendChild(statusTd);

        tbody.appendChild(tr);
    });
}


function loadTodayAll() {
    apiFetch('/api/attendance/today').then(function (data) {
        var tbody = document.getElementById('todayTbody');
        tbody.replaceChildren();

        var records = data.records || [];
        if (records.length === 0) {
            var tr = document.createElement('tr');
            var td = document.createElement('td');
            td.colSpan = 6;
            td.textContent = 'No check-ins today yet';
            td.style.textAlign = 'center';
            td.style.padding = '1.5rem';
            td.style.color = 'var(--text-muted)';
            tr.appendChild(td);
            tbody.appendChild(tr);
            return;
        }

        records.forEach(function (r) {
            var tr = document.createElement('tr');
            tr.appendChild(createElementWithText('td', r.first_name + ' ' + r.last_name));
            tr.appendChild(createElementWithText('td', r.login_id));
            tr.appendChild(createElementWithText('td', r.check_in ? formatTime(r.check_in) : '-'));
            tr.appendChild(createElementWithText('td', r.check_out ? formatTime(r.check_out) : '-'));
            tr.appendChild(createElementWithText('td', r.work_hours !== null ? r.work_hours + ' hrs' : 'Active'));

            var statusTd = document.createElement('td');
            statusTd.appendChild(createElementWithText('span', r.status, 'badge badge-' + statusBadge(r.status)));
            tr.appendChild(statusTd);

            tbody.appendChild(tr);
        });
    }).catch(function () {});
}


function statusBadge(status) {
    switch (status) {
        case 'present': return 'success';
        case 'half_day': return 'warning';
        case 'absent': return 'danger';
        case 'leave': return 'info';
        default: return 'info';
    }
}


function setText(id, val) {
    var el = document.getElementById(id);
    if (el) el.textContent = val;
}
