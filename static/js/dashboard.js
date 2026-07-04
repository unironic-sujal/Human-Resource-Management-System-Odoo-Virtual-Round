document.addEventListener('DOMContentLoaded', function () {
    loadEmployees();
    initCheckInOut();
    initNewEmployee();
    initSearch();

    if (window._currentUser && window._currentUser.role === 'admin') {
        var btn = document.getElementById('newEmployeeBtn');
        if (btn) btn.style.display = '';
    }

    setTimeout(function () {
        if (window._currentUser && window._currentUser.role === 'admin') {
            document.getElementById('newEmployeeBtn').style.display = '';
        }
    }, 800);
});


var timerInterval = null;
var checkInTime = null;


function loadEmployees(query) {
    var url = '/api/employees';
    if (query) url += '?q=' + encodeURIComponent(query);

    apiFetch(url).then(function (data) {
        renderGrid(data.employees || []);
    }).catch(function () {
        showToast('Failed to load employees', 'error');
    });
}


function renderGrid(employees) {
    var grid = document.getElementById('employeeGrid');
    grid.replaceChildren();

    if (employees.length === 0) {
        var empty = document.createElement('div');
        empty.className = 'empty-state';
        var p = createElementWithText('p', 'No employees found');
        var sub = createElementWithText('p', 'Click "+ New" to add your first employee');
        sub.style.fontSize = 'var(--font-sm)';
        empty.appendChild(p);
        empty.appendChild(sub);
        grid.appendChild(empty);
        return;
    }

    employees.forEach(function (emp) {
        var card = document.createElement('div');
        card.className = 'emp-card';
        card.setAttribute('data-id', emp.id);

        var statusWrap = document.createElement('div');
        statusWrap.className = 'emp-card-status';
        var dot = document.createElement('span');
        dot.className = 'status-dot ' + mapStatus(emp.status);
        dot.title = emp.status || 'absent';
        statusWrap.appendChild(dot);
        card.appendChild(statusWrap);

        var avatarWrap = document.createElement('div');
        avatarWrap.className = 'emp-card-avatar';
        var img = document.createElement('img');
        img.src = emp.profile_picture
            ? '/uploads/avatars/' + emp.profile_picture
            : '/static/img/default-avatar.svg';
        img.alt = emp.first_name + ' ' + emp.last_name;
        avatarWrap.appendChild(img);
        card.appendChild(avatarWrap);

        card.appendChild(createElementWithText('div', emp.first_name + ' ' + emp.last_name, 'emp-card-name'));
        card.appendChild(createElementWithText('div', emp.job_position || emp.login_id, 'emp-card-role'));

        if (emp.department) {
            card.appendChild(createElementWithText('div', emp.department, 'emp-card-dept'));
        }

        card.addEventListener('click', function () {
            window.location.href = '/employees/' + emp.id;
        });

        grid.appendChild(card);
    });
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


function initSearch() {
    var input = document.getElementById('employeeSearch');
    if (!input) return;

    input.addEventListener('input', debounce(function () {
        loadEmployees(input.value.trim());
    }, 300));
}


function initCheckInOut() {
    var checkInBtn = document.getElementById('checkInBtn');
    var checkOutBtn = document.getElementById('checkOutBtn');
    var label = document.getElementById('checkinLabel');
    var timer = document.getElementById('checkinTimer');
    var statusDot = document.getElementById('userStatusDot');

    apiFetch('/api/attendance/status').then(function (data) {
        if (data.checked_in) {
            checkInTime = new Date(data.check_in_time);
            showCheckedIn();
        }
    }).catch(function () {});

    if (checkInBtn) {
        checkInBtn.addEventListener('click', function () {
            apiFetch('/api/attendance/check-in', { method: 'POST' }).then(function (data) {
                checkInTime = new Date();
                showCheckedIn();
                showToast('Checked in successfully', 'success');
                loadEmployees();
            }).catch(function (err) {
                showToast(err.error || 'Check-in failed', 'error');
            });
        });
    }

    if (checkOutBtn) {
        checkOutBtn.addEventListener('click', function () {
            apiFetch('/api/attendance/check-out', { method: 'POST' }).then(function (data) {
                showCheckedOut(data);
                showToast('Checked out. Worked: ' + data.work_hours + ' hrs', 'success');
                loadEmployees();
            }).catch(function (err) {
                showToast(err.error || 'Check-out failed', 'error');
            });
        });
    }

    function showCheckedIn() {
        if (checkInBtn) checkInBtn.style.display = 'none';
        if (checkOutBtn) checkOutBtn.style.display = '';
        if (label) label.textContent = 'Checked in';
        if (statusDot) { statusDot.className = 'status-dot online'; }
        startTimer();
    }

    function showCheckedOut(data) {
        if (checkInBtn) checkInBtn.style.display = '';
        if (checkOutBtn) checkOutBtn.style.display = 'none';
        if (label) label.textContent = 'Checked out';
        if (timer) timer.textContent = formatHours(data.work_hours);
        if (statusDot) { statusDot.className = 'status-dot offline'; }
        stopTimer();
    }

    function startTimer() {
        stopTimer();
        updateTimer();
        timerInterval = setInterval(updateTimer, 1000);
    }

    function stopTimer() {
        if (timerInterval) { clearInterval(timerInterval); timerInterval = null; }
    }

    function updateTimer() {
        if (!checkInTime || !timer) return;
        var diff = Math.floor((Date.now() - checkInTime.getTime()) / 1000);
        var h = Math.floor(diff / 3600);
        var m = Math.floor((diff % 3600) / 60);
        var s = diff % 60;
        timer.textContent = pad(h) + ':' + pad(m) + ':' + pad(s);
    }

    function pad(n) { return n < 10 ? '0' + n : '' + n; }
    function formatHours(h) {
        var hrs = Math.floor(h);
        var mins = Math.round((h - hrs) * 60);
        return pad(hrs) + ':' + pad(mins) + ':00';
    }
}


function initNewEmployee() {
    var modal = document.getElementById('newEmpModal');
    var openBtn = document.getElementById('newEmployeeBtn');
    var closeBtn = document.getElementById('closeNewEmpModal');
    var cancelBtn = document.getElementById('cancelNewEmp');
    var submitBtn = document.getElementById('submitNewEmp');

    var createdModal = document.getElementById('empCreatedModal');
    var closeCreated = document.getElementById('closeCreatedModal');
    var ackBtn = document.getElementById('ackCreated');

    function openModal() { modal.classList.add('visible'); }
    function closeModal() { modal.classList.remove('visible'); }
    function closeCreatedM() { createdModal.classList.remove('visible'); }

    if (openBtn) openBtn.addEventListener('click', openModal);
    if (closeBtn) closeBtn.addEventListener('click', closeModal);
    if (cancelBtn) cancelBtn.addEventListener('click', closeModal);
    if (closeCreated) closeCreated.addEventListener('click', closeCreatedM);
    if (ackBtn) ackBtn.addEventListener('click', closeCreatedM);

    if (submitBtn) {
        submitBtn.addEventListener('click', function () {
            var form = document.getElementById('newEmpForm');
            form.querySelectorAll('.form-error').forEach(function (e) { e.classList.remove('visible'); });
            form.querySelectorAll('.form-input').forEach(function (e) { e.classList.remove('error'); });

            var first = document.getElementById('newEmpFirst').value.trim();
            var last = document.getElementById('newEmpLast').value.trim();
            var email = document.getElementById('newEmpEmail').value.trim().toLowerCase();

            var valid = true;
            if (!first || first.length < 2) {
                showFieldError('newEmpFirst', 'newEmpFirstError', 'First name required');
                valid = false;
            }
            if (!last || last.length < 2) {
                showFieldError('newEmpLast', 'newEmpLastError', 'Last name required');
                valid = false;
            }
            if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
                showFieldError('newEmpEmail', 'newEmpEmailError', 'Valid email required');
                valid = false;
            }
            if (!valid) return;

            submitBtn.disabled = true;
            submitBtn.textContent = 'Creating...';

            apiFetch('/api/employees', {
                method: 'POST',
                body: JSON.stringify({
                    first_name: first,
                    last_name: last,
                    email: email,
                    phone: document.getElementById('newEmpPhone').value.trim(),
                    department: document.getElementById('newEmpDept').value.trim(),
                    job_position: document.getElementById('newEmpPosition').value.trim()
                })
            }).then(function (data) {
                closeModal();
                form.reset();
                submitBtn.disabled = false;
                submitBtn.textContent = 'Create Employee';

                document.getElementById('createdEmpId').textContent = data.employee_id;
                document.getElementById('createdTempPwd').textContent = data.temp_password;
                createdModal.classList.add('visible');

                loadEmployees();
            }).catch(function (err) {
                submitBtn.disabled = false;
                submitBtn.textContent = 'Create Employee';
                if (err.errors) {
                    for (var k in err.errors) {
                        var map = { first_name: 'newEmpFirst', last_name: 'newEmpLast', email: 'newEmpEmail' };
                        if (map[k]) showFieldError(map[k], map[k] + 'Error', err.errors[k]);
                    }
                } else {
                    showToast(err.error || 'Failed to create employee', 'error');
                }
            });
        });
    }
}


function showFieldError(inputId, errorId, msg) {
    var inp = document.getElementById(inputId);
    var err = document.getElementById(errorId);
    if (inp) inp.classList.add('error');
    if (err) { err.textContent = msg; err.classList.add('visible'); }
}
