var profileData = null;
var profileId = null;
var isOwnProfile = true;

document.addEventListener('DOMContentLoaded', function () {
    initTabs();
    loadProfile();
    initAvatarUpload();
    initEditToggles();
    initSkillsCerts();
    initPasswordChange();
});


function initTabs() {
    document.querySelectorAll('.tab-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            document.querySelectorAll('.tab-btn').forEach(function (b) { b.classList.remove('active'); });
            document.querySelectorAll('.tab-content').forEach(function (c) { c.classList.remove('active'); });
            btn.classList.add('active');
            var tab = document.getElementById('tab-' + btn.dataset.tab);
            if (tab) tab.classList.add('active');

            if (btn.dataset.tab === 'salary' && profileData) {
                loadSalaryInfo();
            }
        });
    });
}


function loadProfile() {
    apiFetch('/api/auth/me').then(function (data) {
        var user = data.user;

        return apiFetch('/api/employees').then(function (empData) {
            var emps = empData.employees || [];
            var myProfile = emps.find(function (e) { return e.login_id === user.employee_id; });
            if (!myProfile) return;
            profileId = myProfile.id;
            return apiFetch('/api/employees/' + profileId);
        });
    }).then(function (data) {
        if (!data) return;
        profileData = data.employee;
        renderProfile(profileData);

        if (window._currentUser && window._currentUser.role === 'admin') {
            var salaryTab = document.getElementById('salaryTab');
            if (salaryTab) salaryTab.style.display = '';
        }

        var params = new URLSearchParams(window.location.search);
        if (params.get('change_password') === '1') {
            document.querySelector('[data-tab="security"]').click();
            showToast('Please change your password for security', 'warning');
        }
    }).catch(function () {
        showToast('Failed to load profile', 'error');
    });
}


function renderProfile(emp) {
    setText('profileName', emp.first_name + ' ' + emp.last_name);
    setText('profileLoginId', emp.login_id);
    setText('profileEmail', emp.email);
    setText('profilePhone', emp.phone || '-');

    var avatarImg = document.getElementById('profileAvatarImg');
    if (avatarImg && emp.profile_picture) {
        avatarImg.src = '/uploads/avatars/' + emp.profile_picture;
    }

    if (window._currentUser) {
        setText('profileCompany', window._currentUser.company_name || '-');
    }
    setText('profileDepartment', emp.department || '-');
    setText('profileLocation', emp.location || '-');
    setText('profileManager', '-');

    if (emp.manager_id) {
        apiFetch('/api/employees/' + emp.manager_id).then(function (d) {
            setText('profileManager', d.employee.first_name + ' ' + d.employee.last_name);
        }).catch(function () {});
    }

    setText('aboutDisplay', emp.about || 'Tell us about yourself...');
    setText('loveJobDisplay', emp.love_about_job || 'What do you love about your job?');
    setText('hobbiesDisplay', emp.interests_hobbies || 'Share your interests and hobbies...');

    renderSkills(emp.skills || []);
    renderCerts(emp.certifications || []);

    setText('pvDob', emp.date_of_birth || '-');
    setText('pvAddress', emp.residing_address || '-');
    setText('pvNationality', emp.nationality || '-');
    setText('pvPersonalEmail', emp.personal_email || '-');
    setText('pvGender', emp.gender ? emp.gender.charAt(0).toUpperCase() + emp.gender.slice(1) : '-');
    setText('pvMarital', emp.marital_status ? emp.marital_status.charAt(0).toUpperCase() + emp.marital_status.slice(1) : '-');
    setText('pvJoinDate', emp.date_of_joining || '-');
    setText('pvBankAccount', emp.bank_account_number ? maskValue(emp.bank_account_number) : '-');
    setText('pvBankName', emp.bank_name || '-');
    setText('pvIfsc', emp.ifsc_code || '-');
    setText('pvPan', emp.pan_number ? maskValue(emp.pan_number) : '-');
    setText('pvUan', emp.uan_number || '-');
    setText('pvEmpCode', emp.emp_code || '-');
}


function maskValue(val) {
    if (!val || val.length < 5) return val;
    return '***' + val.slice(-4);
}


function setText(id, text) {
    var el = document.getElementById(id);
    if (el) el.textContent = text;
}


function initAvatarUpload() {
    var input = document.getElementById('avatarUpload');
    if (!input) return;

    input.addEventListener('change', function () {
        if (!input.files.length || !profileId) return;

        var formData = new FormData();
        formData.append('file', input.files[0]);

        var csrfToken = getCookie('csrf_token');
        fetch('/api/employees/' + profileId + '/avatar', {
            method: 'POST',
            body: formData,
            credentials: 'same-origin',
            headers: csrfToken ? { 'X-CSRF-Token': csrfToken } : {}
        }).then(function (r) { return r.json(); })
        .then(function (data) {
            if (data.filename) {
                document.getElementById('profileAvatarImg').src = '/uploads/avatars/' + data.filename;
                var navImg = document.getElementById('navAvatarImg');
                if (navImg) navImg.src = '/uploads/avatars/' + data.filename;
                showToast('Profile picture updated', 'success');
            } else {
                showToast(data.error || 'Upload failed', 'error');
            }
        }).catch(function () {
            showToast('Upload failed', 'error');
        });
    });
}


function initEditToggles() {
    document.querySelectorAll('.edit-toggle').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var field = btn.dataset.field;
            var section = btn.closest('.editable-field');
            var display = section.querySelector('.field-display');
            var edit = section.querySelector('.field-edit');

            if (edit.style.display === 'none') {
                edit.style.display = '';
                display.style.display = 'none';
                edit.value = profileData[field] || '';
                btn.textContent = 'Save';
                btn.classList.remove('btn-secondary');
                btn.classList.add('btn-primary');
            } else {
                var updates = {};
                updates[field] = edit.value.trim();

                apiFetch('/api/employees/' + profileId, {
                    method: 'PUT',
                    body: JSON.stringify(updates)
                }).then(function () {
                    profileData[field] = updates[field];
                    display.textContent = updates[field] || '-';
                    edit.style.display = 'none';
                    display.style.display = '';
                    btn.textContent = 'Edit';
                    btn.classList.remove('btn-primary');
                    btn.classList.add('btn-secondary');
                    showToast('Updated successfully', 'success');
                }).catch(function () {
                    showToast('Failed to update', 'error');
                });
            }
        });
    });
}


function initSkillsCerts() {
    var addSkillBtn = document.getElementById('addSkillBtn');
    var addCertBtn = document.getElementById('addCertBtn');

    if (addSkillBtn) {
        addSkillBtn.addEventListener('click', function () {
            var input = document.getElementById('newSkillInput');
            var name = input.value.trim();
            if (!name || !profileId) return;

            apiFetch('/api/employees/' + profileId + '/skills', {
                method: 'POST',
                body: JSON.stringify({ skill_name: name })
            }).then(function (data) {
                profileData.skills.push({ id: data.id, name: data.name });
                renderSkills(profileData.skills);
                input.value = '';
            }).catch(function () { showToast('Failed to add skill', 'error'); });
        });
    }

    if (addCertBtn) {
        addCertBtn.addEventListener('click', function () {
            var input = document.getElementById('newCertInput');
            var name = input.value.trim();
            if (!name || !profileId) return;

            apiFetch('/api/employees/' + profileId + '/certifications', {
                method: 'POST',
                body: JSON.stringify({ name: name })
            }).then(function (data) {
                profileData.certifications.push({ id: data.id, name: data.name });
                renderCerts(profileData.certifications);
                input.value = '';
            }).catch(function () { showToast('Failed to add certification', 'error'); });
        });
    }
}


function renderSkills(skills) {
    var list = document.getElementById('skillsList');
    list.replaceChildren();

    skills.forEach(function (s) {
        var tag = document.createElement('span');
        tag.className = 'tag';
        tag.appendChild(document.createTextNode(s.name));

        var remove = document.createElement('button');
        remove.className = 'tag-remove';
        remove.textContent = '\u00d7';
        remove.addEventListener('click', function () {
            apiFetch('/api/employees/' + profileId + '/skills/' + s.id, { method: 'DELETE' })
            .then(function () {
                profileData.skills = profileData.skills.filter(function (sk) { return sk.id !== s.id; });
                renderSkills(profileData.skills);
            });
        });
        tag.appendChild(remove);
        list.appendChild(tag);
    });
}


function renderCerts(certs) {
    var list = document.getElementById('certsList');
    list.replaceChildren();

    certs.forEach(function (c) {
        var item = document.createElement('div');
        item.className = 'cert-item';

        var info = document.createElement('div');
        info.appendChild(createElementWithText('div', c.name, 'cert-name'));
        if (c.issued_by) info.appendChild(createElementWithText('div', c.issued_by, 'cert-issuer'));
        item.appendChild(info);

        var remove = document.createElement('button');
        remove.className = 'tag-remove';
        remove.textContent = '\u00d7';
        remove.addEventListener('click', function () {
            apiFetch('/api/employees/' + profileId + '/certifications/' + c.id, { method: 'DELETE' })
            .then(function () {
                profileData.certifications = profileData.certifications.filter(function (ct) { return ct.id !== c.id; });
                renderCerts(profileData.certifications);
            });
        });
        item.appendChild(remove);
        list.appendChild(item);
    });
}


function loadSalaryInfo() {
    if (!profileId) return;
    var container = document.getElementById('salaryContent');

    apiFetch('/api/salary/' + profileId).then(function (data) {
        renderSalaryTab(container, data.salary);
    }).catch(function () {
        container.replaceChildren();
        container.appendChild(createElementWithText('p', 'No salary structure configured yet.', 'empty-state'));
    });
}


function renderSalaryTab(container, salary) {
    container.replaceChildren();
    if (!salary) {
        container.appendChild(createElementWithText('p', 'No salary structure found.'));
        return;
    }

    var wrap = document.createElement('div');
    wrap.className = 'salary-overview';

    var basic = salary.monthly_wage * salary.basic_percentage / 100;
    var hra = basic * salary.hra_percentage / 100;
    var perfBonus = basic * salary.perf_bonus_percentage / 100;
    var lta = basic * salary.lta_percentage / 100;
    var stdAllowance = salary.standard_allowance;
    var fixedAllowance = salary.monthly_wage - (basic + hra + stdAllowance + perfBonus + lta);
    if (fixedAllowance < 0) fixedAllowance = 0;

    var pfEmp = basic * salary.pf_employee_pct / 100;
    var pfEr = basic * salary.pf_employer_pct / 100;
    var profTax = salary.professional_tax;

    var rows = [
        ['Monthly Wage', salary.monthly_wage, ''],
        ['Yearly Wage', salary.monthly_wage * 12, ''],
        ['---', '', ''],
        ['Basic Salary', basic, salary.basic_percentage + '% of wage'],
        ['House Rent Allowance', hra, salary.hra_percentage + '% of basic'],
        ['Standard Allowance', stdAllowance, 'Fixed'],
        ['Performance Bonus', perfBonus, salary.perf_bonus_percentage + '%'],
        ['Leave Travel Allowance', lta, salary.lta_percentage + '%'],
        ['Fixed Allowance', fixedAllowance, 'Remainder'],
        ['---', '', ''],
        ['PF (Employee)', pfEmp, salary.pf_employee_pct + '% of basic'],
        ['PF (Employer)', pfEr, salary.pf_employer_pct + '% of basic'],
        ['Professional Tax', profTax, 'Fixed']
    ];

    var table = document.createElement('table');
    table.className = 'data-table';
    var thead = document.createElement('thead');
    var headRow = document.createElement('tr');
    ['Component', 'Amount (₹/month)', 'Calculation'].forEach(function (h) {
        headRow.appendChild(createElementWithText('th', h));
    });
    thead.appendChild(headRow);
    table.appendChild(thead);

    var tbody = document.createElement('tbody');
    rows.forEach(function (r) {
        if (r[0] === '---') {
            var sep = document.createElement('tr');
            var td = document.createElement('td');
            td.colSpan = 3;
            td.style.padding = '0.25rem';
            sep.appendChild(td);
            tbody.appendChild(sep);
            return;
        }
        var tr = document.createElement('tr');
        tr.appendChild(createElementWithText('td', r[0]));
        tr.appendChild(createElementWithText('td', '₹ ' + Number(r[1]).toFixed(2)));
        tr.appendChild(createElementWithText('td', r[2]));
        tbody.appendChild(tr);
    });
    table.appendChild(tbody);

    wrap.appendChild(table);
    container.appendChild(wrap);
}


function initPasswordChange() {
    var form = document.getElementById('changePwdForm');
    if (!form) return;

    form.addEventListener('submit', function (e) {
        e.preventDefault();
        form.querySelectorAll('.form-error').forEach(function (el) { el.classList.remove('visible'); });
        form.querySelectorAll('.form-input').forEach(function (el) { el.classList.remove('error'); });

        var current = document.getElementById('currentPwd').value;
        var newPwd = document.getElementById('newPwd').value;
        var confirm = document.getElementById('confirmNewPwd').value;

        var valid = true;
        if (!current) { setFieldError('currentPwd', 'currentPwdError', 'Current password required'); valid = false; }
        if (!newPwd || newPwd.length < 8) { setFieldError('newPwd', 'newPwdError', 'Min 8 characters required'); valid = false; }
        if (newPwd !== confirm) { setFieldError('confirmNewPwd', 'confirmNewPwdError', 'Passwords do not match'); valid = false; }
        if (!valid) return;

        var btn = document.getElementById('changePwdBtn');
        btn.disabled = true;

        apiFetch('/api/auth/change-password', {
            method: 'PUT',
            body: JSON.stringify({
                current_password: current,
                new_password: newPwd,
                confirm_password: confirm
            })
        }).then(function () {
            showToast('Password updated successfully', 'success');
            form.reset();
            btn.disabled = false;
        }).catch(function (err) {
            btn.disabled = false;
            showToast(err.error || 'Failed to update password', 'error');
        });
    });

    function setFieldError(inputId, errorId, msg) {
        var inp = document.getElementById(inputId);
        var err = document.getElementById(errorId);
        if (inp) inp.classList.add('error');
        if (err) { err.textContent = msg; err.classList.add('visible'); }
    }
}
