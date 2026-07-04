document.addEventListener('DOMContentLoaded', function () {
    var loginForm = document.getElementById('loginForm');
    var registerForm = document.getElementById('registerForm');

    if (loginForm) initLogin(loginForm);
    if (registerForm) initRegister(registerForm);

    initPasswordToggles();
});


function initLogin(form) {
    form.addEventListener('submit', function (e) {
        e.preventDefault();
        clearErrors(form);

        var loginId = document.getElementById('loginId').value.trim();
        var password = document.getElementById('loginPassword').value;

        var valid = true;
        if (!loginId) {
            showFieldError('loginId', 'loginIdError', 'Please enter your Login ID or Email');
            valid = false;
        }
        if (!password) {
            showFieldError('loginPassword', 'loginPwdError', 'Password is required');
            valid = false;
        }
        if (!valid) return;

        var btn = document.getElementById('loginBtn');
        btn.disabled = true;
        btn.querySelector('.btn-text').textContent = 'Signing in...';

        apiFetch('/api/auth/login', {
            method: 'POST',
            body: JSON.stringify({ login_id: loginId, password: password })
        }).then(function (data) {
            if (data.user && data.user.is_first_login) {
                window.location.href = '/profile?change_password=1';
            } else {
                window.location.href = '/dashboard';
            }
        }).catch(function (err) {
            btn.disabled = false;
            btn.querySelector('.btn-text').textContent = 'Sign In';

            if (err.error) {
                showToast(err.error, 'error');
            } else if (err.errors) {
                displayFieldErrors(err.errors);
            }
        });
    });
}


function initRegister(form) {
    var emailInput = document.getElementById('regEmail');
    if (emailInput) {
        emailInput.addEventListener('blur', function () {
            var val = emailInput.value.trim();
            if (val && !isValidEmail(val)) {
                showFieldError('regEmail', 'regEmailError', 'Please enter a valid email address');
            } else {
                clearFieldError('regEmail', 'regEmailError');
            }
        });
    }

    var pwdInput = document.getElementById('regPassword');
    if (pwdInput) {
        pwdInput.addEventListener('input', function () {
            var val = pwdInput.value;
            if (val.length > 0 && val.length < 8) {
                showFieldError('regPassword', 'regPwdError', 'Password must be at least 8 characters');
            } else if (val.length >= 8) {
                var strength = checkPasswordStrength(val);
                if (!strength.valid) {
                    showFieldError('regPassword', 'regPwdError', strength.message);
                } else {
                    clearFieldError('regPassword', 'regPwdError');
                }
            }
        });
    }

    form.addEventListener('submit', function (e) {
        e.preventDefault();
        clearErrors(form);

        var data = {
            company_name: document.getElementById('companyName').value.trim(),
            first_name: document.getElementById('firstName').value.trim(),
            last_name: document.getElementById('lastName').value.trim(),
            email: document.getElementById('regEmail').value.trim().toLowerCase(),
            phone: document.getElementById('regPhone').value.trim(),
            password: document.getElementById('regPassword').value,
            confirm_password: document.getElementById('regConfirm').value
        };

        var errors = validateRegisterData(data);
        if (Object.keys(errors).length > 0) {
            displayFieldErrors(errors);
            return;
        }

        var btn = document.getElementById('registerBtn');
        btn.disabled = true;
        btn.querySelector('.btn-text').textContent = 'Creating account...';

        apiFetch('/api/auth/register', {
            method: 'POST',
            body: JSON.stringify(data)
        }).then(function (resp) {
            showToast('Account created! Your Login ID: ' + resp.employee_id, 'success');
            setTimeout(function () { window.location.href = '/login'; }, 2500);
        }).catch(function (err) {
            btn.disabled = false;
            btn.querySelector('.btn-text').textContent = 'Sign Up';

            if (err.errors) {
                displayFieldErrors(err.errors);
            } else if (err.error) {
                showToast(err.error, 'error');
            }
        });
    });
}


function validateRegisterData(d) {
    var errors = {};
    if (!d.company_name || d.company_name.length < 2)
        errors.company_name = 'Company name is required (min 2 characters)';
    if (!d.first_name || d.first_name.length < 2)
        errors.first_name = 'First name is required';
    if (!d.last_name || d.last_name.length < 2)
        errors.last_name = 'Last name is required';
    if (!isValidEmail(d.email))
        errors.email = 'Please enter a valid email address';
    var strength = checkPasswordStrength(d.password);
    if (!strength.valid)
        errors.password = strength.message;
    if (d.password !== d.confirm_password)
        errors.confirm_password = 'Passwords do not match';
    return errors;
}


function checkPasswordStrength(pwd) {
    if (!pwd || pwd.length < 8)
        return { valid: false, message: 'Password must be at least 8 characters' };
    if (!/[A-Z]/.test(pwd))
        return { valid: false, message: 'Include at least one uppercase letter' };
    if (!/[a-z]/.test(pwd))
        return { valid: false, message: 'Include at least one lowercase letter' };
    if (!/[0-9]/.test(pwd))
        return { valid: false, message: 'Include at least one number' };
    if (!/[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]/.test(pwd))
        return { valid: false, message: 'Include at least one special character' };
    return { valid: true };
}


function isValidEmail(email) {
    return /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(email);
}


function initPasswordToggles() {
    document.querySelectorAll('.toggle-pwd').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var input = btn.parentElement.querySelector('input');
            if (input.type === 'password') {
                input.type = 'text';
                btn.textContent = '🙈';
            } else {
                input.type = 'password';
                btn.textContent = '👁';
            }
        });
    });
}


function showFieldError(inputId, errorId, message) {
    var input = document.getElementById(inputId);
    var errorEl = document.getElementById(errorId);
    if (input) input.classList.add('error');
    if (errorEl) {
        errorEl.textContent = message;
        errorEl.classList.add('visible');
    }
}

function clearFieldError(inputId, errorId) {
    var input = document.getElementById(inputId);
    var errorEl = document.getElementById(errorId);
    if (input) input.classList.remove('error');
    if (errorEl) errorEl.classList.remove('visible');
}


function displayFieldErrors(errors) {
    var fieldMap = {
        company_name: ['companyName', 'companyNameError'],
        first_name: ['firstName', 'firstNameError'],
        last_name: ['lastName', 'lastNameError'],
        email: ['regEmail', 'regEmailError'],
        phone: ['regPhone', 'regPhoneError'],
        password: ['regPassword', 'regPwdError'],
        confirm_password: ['regConfirm', 'regConfirmError'],
        login_id: ['loginId', 'loginIdError']
    };

    for (var field in errors) {
        if (fieldMap[field]) {
            showFieldError(fieldMap[field][0], fieldMap[field][1], errors[field]);
        }
    }
}


function clearErrors(form) {
    form.querySelectorAll('.form-input').forEach(function (input) {
        input.classList.remove('error', 'success');
    });
    form.querySelectorAll('.form-error').forEach(function (el) {
        el.classList.remove('visible');
    });
}
