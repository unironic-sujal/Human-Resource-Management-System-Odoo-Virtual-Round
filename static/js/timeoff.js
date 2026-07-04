var calYear, calMonth;

document.addEventListener('DOMContentLoaded', function () {
    var now = new Date();
    calYear = now.getFullYear();
    calMonth = now.getMonth() + 1;

    loadBalances();
    loadRequests();
    initTabs();
    initLeaveModal();
    initCalendarNav();

    setTimeout(function () {
        if (window._currentUser && window._currentUser.role === 'admin') {
            document.getElementById('pendingTab').style.display = '';
        }
    }, 600);
});


function initTabs() {
    document.querySelectorAll('#timeoffTabs .tab-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            document.querySelectorAll('#timeoffTabs .tab-btn').forEach(function (b) { b.classList.remove('active'); });
            document.querySelectorAll('#timeoffWrap > .tab-content').forEach(function (c) { c.classList.remove('active'); });
            btn.classList.add('active');
            document.getElementById('tab-' + btn.dataset.tab).classList.add('active');

            if (btn.dataset.tab === 'pending') loadPending();
            if (btn.dataset.tab === 'calendar') loadCalendar();
        });
    });
}


function loadBalances() {
    apiFetch('/api/leave/allocations').then(function (data) {
        var grid = document.getElementById('balanceGrid');
        grid.replaceChildren();

        (data.allocations || []).forEach(function (a) {
            var card = document.createElement('div');
            card.className = 'balance-card';

            card.appendChild(createElementWithText('div', a.leave_type, 'balance-type'));

            var bar = document.createElement('div');
            bar.className = 'balance-bar';
            var fill = document.createElement('div');
            fill.className = 'balance-fill';
            var pct = a.total > 0 ? ((a.total - a.used) / a.total) * 100 : 0;
            fill.style.width = pct + '%';
            bar.appendChild(fill);
            card.appendChild(bar);

            var nums = document.createElement('div');
            nums.className = 'balance-nums';
            nums.appendChild(createElementWithText('span', a.remaining + ' remaining'));
            nums.appendChild(createElementWithText('span', a.used + ' / ' + a.total + ' used'));
            card.appendChild(nums);

            grid.appendChild(card);
        });
    }).catch(function () {});
}


function loadRequests() {
    apiFetch('/api/leave/requests').then(function (data) {
        var list = document.getElementById('requestList');
        list.replaceChildren();

        var reqs = data.requests || [];
        if (reqs.length === 0) {
            list.appendChild(createElementWithText('p', 'No leave requests yet', 'empty-requests'));
            return;
        }

        reqs.forEach(function (r) {
            list.appendChild(buildRequestCard(r, false));
        });
    }).catch(function () {});
}


function loadPending() {
    apiFetch('/api/leave/pending').then(function (data) {
        var list = document.getElementById('pendingList');
        list.replaceChildren();

        var reqs = data.requests || [];
        if (reqs.length === 0) {
            list.appendChild(createElementWithText('p', 'No pending requests', 'empty-requests'));
            return;
        }

        reqs.forEach(function (r) {
            list.appendChild(buildRequestCard(r, true));
        });
    }).catch(function () {});
}


function buildRequestCard(r, showActions) {
    var card = document.createElement('div');
    card.className = 'request-card';

    var info = document.createElement('div');
    info.className = 'request-info';
    info.appendChild(createElementWithText('div', r.leave_type, 'request-type'));
    info.appendChild(createElementWithText('div', formatDate(r.start_date) + ' → ' + formatDate(r.end_date) + ' (' + r.days + ' days)', 'request-dates'));
    if (r.reason) info.appendChild(createElementWithText('div', r.reason, 'request-reason'));
    card.appendChild(info);

    var actions = document.createElement('div');
    actions.className = 'request-actions';

    if (showActions && r.first_name) {
        actions.appendChild(createElementWithText('span', r.first_name + ' ' + r.last_name, 'request-emp'));
    }

    if (showActions) {
        var approveBtn = document.createElement('button');
        approveBtn.className = 'btn btn-sm btn-success';
        approveBtn.textContent = 'Approve';
        approveBtn.addEventListener('click', function () { handleAction(r.id, 'approve', card); });
        actions.appendChild(approveBtn);

        var rejectBtn = document.createElement('button');
        rejectBtn.className = 'btn btn-sm btn-danger';
        rejectBtn.textContent = 'Reject';
        rejectBtn.addEventListener('click', function () { handleAction(r.id, 'reject', card); });
        actions.appendChild(rejectBtn);
    } else {
        var statusMap = { pending: 'warning', approved: 'success', rejected: 'danger' };
        actions.appendChild(createElementWithText('span', r.status, 'badge badge-' + (statusMap[r.status] || 'info')));
    }

    card.appendChild(actions);
    return card;
}


function handleAction(reqId, action, cardEl) {
    apiFetch('/api/leave/' + reqId + '/' + action, { method: 'POST', body: '{}' })
    .then(function () {
        showToast('Leave request ' + action + 'd', 'success');
        if (cardEl.parentNode) cardEl.parentNode.removeChild(cardEl);
        loadBalances();
    }).catch(function (err) {
        showToast(err.error || 'Action failed', 'error');
    });
}


function initLeaveModal() {
    var modal = document.getElementById('leaveRequestModal');
    var openBtn = document.getElementById('requestLeaveBtn');
    var closeBtn = document.getElementById('closeLeaveModal');
    var cancelBtn = document.getElementById('cancelLeave');
    var submitBtn = document.getElementById('submitLeave');

    openBtn.addEventListener('click', function () {
        loadLeaveTypes();
        modal.classList.add('visible');
    });
    closeBtn.addEventListener('click', function () { modal.classList.remove('visible'); });
    cancelBtn.addEventListener('click', function () { modal.classList.remove('visible'); });

    submitBtn.addEventListener('click', function () {
        var typeId = document.getElementById('leaveType').value;
        var start = document.getElementById('leaveStart').value;
        var end = document.getElementById('leaveEnd').value;
        var reason = document.getElementById('leaveReason').value.trim();

        if (!typeId || !start || !end) {
            showToast('Please fill in all required fields', 'warning');
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = 'Submitting...';

        apiFetch('/api/leave/request', {
            method: 'POST',
            body: JSON.stringify({
                leave_type_id: parseInt(typeId),
                start_date: start,
                end_date: end,
                reason: reason
            })
        }).then(function () {
            modal.classList.remove('visible');
            document.getElementById('leaveForm').reset();
            submitBtn.disabled = false;
            submitBtn.textContent = 'Submit Request';
            showToast('Leave request submitted', 'success');
            loadRequests();
            loadBalances();
        }).catch(function (err) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Submit Request';
            showToast(err.error || 'Failed to submit', 'error');
        });
    });
}


function loadLeaveTypes() {
    apiFetch('/api/leave/types').then(function (data) {
        var select = document.getElementById('leaveType');
        select.replaceChildren();
        var def = document.createElement('option');
        def.value = '';
        def.textContent = 'Select leave type';
        select.appendChild(def);

        (data.types || []).forEach(function (t) {
            var opt = document.createElement('option');
            opt.value = t.id;
            opt.textContent = t.name;
            select.appendChild(opt);
        });
    });
}


function initCalendarNav() {
    document.getElementById('calPrev').addEventListener('click', function () {
        calMonth--;
        if (calMonth < 1) { calMonth = 12; calYear--; }
        loadCalendar();
    });
    document.getElementById('calNext').addEventListener('click', function () {
        calMonth++;
        if (calMonth > 12) { calMonth = 1; calYear++; }
        loadCalendar();
    });
}


function loadCalendar() {
    var monthNames = ['January','February','March','April','May','June',
                      'July','August','September','October','November','December'];
    document.getElementById('calMonthLabel').textContent = monthNames[calMonth - 1] + ' ' + calYear;

    apiFetch('/api/leave/calendar?year=' + calYear + '&month=' + calMonth)
    .then(function (data) {
        renderCalendar(data.events || []);
    }).catch(function () {});
}


function renderCalendar(events) {
    var grid = document.getElementById('calendarGrid');
    grid.replaceChildren();

    var days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    days.forEach(function (d) {
        grid.appendChild(createElementWithText('div', d, 'cal-header'));
    });

    var firstDay = new Date(calYear, calMonth - 1, 1).getDay();
    var daysInMonth = new Date(calYear, calMonth, 0).getDate();
    var daysInPrev = new Date(calYear, calMonth - 1, 0).getDate();

    for (var i = 0; i < firstDay; i++) {
        var cell = document.createElement('div');
        cell.className = 'cal-day other-month';
        cell.appendChild(createElementWithText('div', daysInPrev - firstDay + i + 1, 'cal-date'));
        grid.appendChild(cell);
    }

    for (var d = 1; d <= daysInMonth; d++) {
        var cell = document.createElement('div');
        cell.className = 'cal-day';
        cell.appendChild(createElementWithText('div', d, 'cal-date'));

        var dateStr = calYear + '-' + String(calMonth).padStart(2, '0') + '-' + String(d).padStart(2, '0');
        events.forEach(function (ev) {
            if (dateStr >= ev.start && dateStr <= ev.end) {
                cell.appendChild(createElementWithText('div', ev.employee, 'cal-event'));
            }
        });

        grid.appendChild(cell);
    }

    var totalCells = firstDay + daysInMonth;
    var remaining = totalCells % 7 === 0 ? 0 : 7 - (totalCells % 7);
    for (var i = 1; i <= remaining; i++) {
        var cell = document.createElement('div');
        cell.className = 'cal-day other-month';
        cell.appendChild(createElementWithText('div', i, 'cal-date'));
        grid.appendChild(cell);
    }
}
