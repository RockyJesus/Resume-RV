function renderJobs() {
    const jobs = JSON.parse(localStorage.getItem('jobs'));
    const jobListContainer = document.getElementById('job-list');
    jobListContainer.innerHTML = jobs.map(job => `
        <div class="bg-gray-50 p-3 rounded-lg border flex justify-between items-center">
            <div>
                <p class="font-semibold">${job.role}</p>
                <p class="text-sm text-gray-500">${job.skills}</p>
            </div>
            <div>
                <button onclick='editJob(${job.id})' class="text-sm text-blue-600 hover:underline">Edit</button>
            </div>
        </div>
    `).join('');
}

function handleJobFormSubmit(event) {
    event.preventDefault();
    const jobs = JSON.parse(localStorage.getItem('jobs'));
    const jobId = document.getElementById('job-id').value;
    const newJob = {
        id: jobId ? parseInt(jobId) : Date.now(),
        role: document.getElementById('job-role').value,
        skills: document.getElementById('job-skills').value,
        experience: document.getElementById('job-experience').value,
        description: document.getElementById('job-description-hr').value,
    };

    if (jobId) { // Editing
        const index = jobs.findIndex(j => j.id == jobId);
        jobs[index] = newJob;
    } else { // Creating
        jobs.push(newJob);
        // In a real app, this would be a backend process.
        alert("New job created. In a real app, a background process would now analyze all existing resumes against this new job description.");
    }
    
    localStorage.setItem('jobs', JSON.stringify(jobs));
    renderJobs();
    resetJobForm();
}

function editJob(jobId) {
    const jobs = JSON.parse(localStorage.getItem('jobs'));
    const job = jobs.find(j => j.id == jobId);
    if (!job) return;

    document.getElementById('job-form-title').textContent = 'Edit Role';
    document.getElementById('job-id').value = job.id;
    document.getElementById('job-role').value = job.role;
    document.getElementById('job-skills').value = job.skills;
    document.getElementById('job-experience').value = job.experience;
    document.getElementById('job-description-hr').value = job.description;
}

function resetJobForm() {
    document.getElementById('job-form-title').textContent = 'Create New Role';
    document.getElementById('job-form').reset();
    document.getElementById('job-id').value = '';
}
