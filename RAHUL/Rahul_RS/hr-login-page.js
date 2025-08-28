function handleHrLogin(event) {
    event.preventDefault();
    const password = document.getElementById('password').value;
    const errorEl = document.getElementById('login-error');

    if (password === 'Mahat@167') {
        errorEl.classList.add('hidden');
        currentUser = { email: 'hr@talentflow.com', role: 'hr' };
        sessionStorage.setItem('currentUser', JSON.stringify(currentUser));
        showPage('hr-dashboard-page');
        updateUIBasedOnLoginState();
    } else {
        errorEl.classList.remove('hidden');
    }
}
