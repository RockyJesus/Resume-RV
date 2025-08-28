// =================================================================
// SIMULATED DATABASE (using localStorage)
// =================================================================

// Initialize simulated database tables if they don't exist
if (!localStorage.getItem('users')) {
    localStorage.setItem('users', JSON.stringify([]));
}
if (!localStorage.getItem('applicants')) {
    localStorage.setItem('applicants', JSON.stringify([]));
}
if (!localStorage.getItem('jobs')) {
    // Add some default jobs to start with
    const defaultJobs = [
        { id: 1, role: 'AI Engineer', skills: 'Python, TensorFlow, PyTorch, Machine Learning', experience: '2+ years', description: 'Develop and deploy AI models.' },
        { id: 2, role: 'IOT Engineer', skills: 'C++, Python, Raspberry Pi, Arduino', experience: '1+ years', description: 'Work on IoT device programming and integration.' },
        { id: 3, role: 'DevOps Engineer', skills: 'AWS, Docker, Kubernetes, CI/CD', experience: '3+ years', description: 'Manage and automate our cloud infrastructure.' },
        { id: 4, role: 'Software Developer', skills: 'JavaScript, React, Node.js, SQL', experience: '2+ years', description: 'Build and maintain web applications.' }
    ];
    localStorage.setItem('jobs', JSON.stringify(defaultJobs));
}

// =================================================================
// GLOBAL STATE AND INITIALIZATION
// =================================================================

let currentUser = JSON.parse(sessionStorage.getItem('currentUser')) || null;
let currentCandidateId = null;

function updateUIBasedOnLoginState() {
    const navButtons = document.getElementById('nav-buttons');
    let currentPage = document.querySelector('.page.active')?.id || 'user-dashboard-page';

    if (currentUser && currentUser.role === 'hr') {
        // HR is logged in
        navButtons.innerHTML = `<button onclick="handleLogout()" class="px-4 py-2 text-white bg-red-600 rounded-lg hover:bg-red-700 transition">Logout</button>`;
        if (currentPage !== 'hr-dashboard-page' && currentPage !== 'hr-job-management-page' && currentPage !== 'analysis-page' && currentPage !== 'total-score-page') {
            showPage('hr-dashboard-page');
        }
    } else {
        // Default state (Candidate view) or HR logged out
        navButtons.innerHTML = `<button onclick="showPage('hr-login-page')" class="px-4 py-2 text-white bg-gray-700 rounded-lg hover:bg-gray-800 transition">HR Login</button>`;
         if (currentPage === 'hr-dashboard-page' || currentPage === 'hr-job-management-page' || currentPage === 'analysis-page' || currentPage === 'total-score-page') {
            showPage('user-dashboard-page');
        }
    }
}

function showPage(pageId) {
    document.querySelectorAll('.page').forEach(page => page.classList.remove('active'));
    const page = document.getElementById(pageId);
    if (page) {
        page.classList.add('active');
    }

    // Populate dynamic content when a page is shown
    if (pageId === 'hr-dashboard-page') populateHrDashboard();
    if (pageId === 'hr-job-management-page') renderJobs();
    if (pageId === 'user-form-page' || pageId === 'self-evaluation-page') populateJobDropdowns();
}

function populateJobDropdowns() {
    const jobs = JSON.parse(localStorage.getItem('jobs'));
    const jobSelects = [document.getElementById('job-selection'), document.getElementById('self-eval-job-role')];
    
    jobSelects.forEach(select => {
        if (!select) return;
        select.innerHTML = '<option value="">--Please choose a role--</option>';
        jobs.forEach(job => {
            const option = document.createElement('option');
            option.value = job.id;
            option.textContent = job.role;
            select.appendChild(option);
        });
    });
}

function readPdfFile(file) {
    return new Promise((resolve) => {
        const mockText = `Simulated Resume Content for ${file.name}. John Doe, a skilled Software Developer with 5 years of experience in Python, JavaScript, and AWS. Projects: Developed a full-stack e-commerce platform. Achievements: Won a national hackathon. Soft Skills: Excellent team communication, problem-solving, and leadership.`;
        resolve(mockText);
    });
}

async function simulateScrapingDogAnalysis() {
    // This simulates a call to an API like ScrapingDog for LinkedIn data.
    return new Promise(resolve => {
        setTimeout(() => {
            resolve({
                skills: ["Python", "JavaScript", "AWS", "SQL", "React"],
                endorsements: 55,
                connections: "500+"
            });
        }, 1000);
    });
}
