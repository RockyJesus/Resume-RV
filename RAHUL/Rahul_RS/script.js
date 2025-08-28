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

            document.addEventListener('DOMContentLoaded', () => {
                // Form Listeners4796
                document.getElementById('hr-login-form').addEventListener('submit', handleHrLogin);
                document.getElementById('user-form').addEventListener('submit', handleUserFormSubmit);
                document.getElementById('job-form').addEventListener('submit', handleJobFormSubmit);
                document.getElementById('self-eval-btn').addEventListener('submit', handleSelfEvaluation);
                document.getElementById('calculate-score-btn').addEventListener('click', calculateTotalScore);
                
                updateUIBasedOnLoginState();
            });

            // =================================================================
            // UI and PAGE NAVIGATION
            // =================================================================
            
            function updateUIBasedOnLoginState() {
                let currentUser = JSON.parse(sessionStorage.getItem('currentUser')) || null;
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

            // =================================================================
            // AUTHENTICATION
            // =================================================================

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

            function handleLogout() {
                currentUser = null;
                sessionStorage.removeItem('currentUser');
                showPage('user-dashboard-page');
                updateUIBasedOnLoginState();
            }

            // =================================================================
            // USER-SIDE FUNCTIONALITY
            // =================================================================

            async function handleUserFormSubmit(event) {
                event.preventDefault();
                const applicants = JSON.parse(localStorage.getItem('applicants'));
                const form = event.target;
                const formData = new FormData(form);
                const resumeFile = formData.get('resume');

                if (!resumeFile) {
                    alert('Please upload a resume.');
                    return;
                }

                try {
                    const resumeText = await readPdfFile(resumeFile);
                    const applicantData = {
                        id: Date.now(),
                        name: formData.get('name'),
                        dob: formData.get('dob'),
                        college: formData.get('college'),
                        cgpa: formData.get('cgpa'),
                        phone: formData.get('phone'),
                        email: formData.get('email'),
                        linkedin: formData.get('linkedin'),
                        github: formData.get('github'),
                        jobId: formData.get('job-selection'),
                        resumeText: resumeText
                    };
                    applicants.push(applicantData);
                    localStorage.setItem('applicants', JSON.stringify(applicants));
                    form.reset();
                    showPage('acknowledgement-page');
                } catch (error) {
                    console.error('Error processing form:', error);
                    alert('There was an error submitting your application.');
                }
            }

            async function handleSelfEvaluation() {
                const resumeFile = document.getElementById('self-eval-resume').files[0];
                const jobId = document.getElementById('self-eval-job-role').value;
                const jobs = JSON.parse(localStorage.getItem('jobs'));
                const selectedJob = jobs.find(j => j.id == jobId);

                if (!resumeFile || !selectedJob) {
                    alert("Please upload a resume and select a job role.");
                    return;
                }

                const loader = document.getElementById('self-eval-loader');
                const resultsDiv = document.getElementById('self-eval-results');
                loader.classList.remove('hidden');
                resultsDiv.classList.add('hidden');

                try {
                    const resumeText = await readPdfFile(resumeFile);
                    // Simulate LinkedIn Scraping
                    const linkedinData = await simulateScrapingDogAnalysis();
                    
                    const [analysis, suggestions] = await Promise.all([
                        getGeminiStrengthsWeaknesses(resumeText, selectedJob.description),
                        getGeminiJobSuggestions(resumeText)
                    ]);

                    document.getElementById('eval-strengths').textContent = analysis.strengths;
                    document.getElementById('eval-weaknesses').textContent = analysis.weaknesses;
                    document.getElementById('eval-match-score').textContent = `${analysis.match_score}%`;
                    document.getElementById('eval-suggestions').innerHTML = suggestions.suggestions.map(s => `<li>${s}</li>`).join('');

                } catch (error) {
                    console.error("Self-evaluation failed:", error);
                    alert("An error occurred during self-evaluation.");
                } finally {
                    loader.classList.add('hidden');
                    resultsDiv.classList.remove('hidden');
                }
            }

            // =================================================================
            // HR-SIDE FUNCTIONALITY
            // =================================================================

            function populateHrDashboard() {
                const applicants = JSON.parse(localStorage.getItem('applicants'));
                const jobs = JSON.parse(localStorage.getItem('jobs'));
                const countsContainer = document.getElementById('registration-counts');
                
                countsContainer.innerHTML = jobs.map(job => {
                    const count = applicants.filter(a => a.jobId == job.id).length;
                    return `
                        <div class="bg-blue-50 p-4 rounded-lg border border-blue-200 cursor-pointer hover:bg-blue-100" onclick="filterApplicantsByJob('${job.id}')">
                            <h4 class="font-semibold text-gray-700">${job.role}</h4>
                            <p class="text-3xl font-bold text-blue-600 mt-2">${count}</p>
                        </div>
                    `;
                }).join('');
                document.getElementById('applicant-list').innerHTML = '<p class="text-gray-500">Select a role above to view applicants.</p>';
            }

            function filterApplicantsByJob(jobId) {
                const applicants = JSON.parse(localStorage.getItem('applicants'));
                const applicantListContainer = document.getElementById('applicant-list');
                const filteredApplicants = applicants.filter(a => a.jobId == jobId);

                if (filteredApplicants.length === 0) {
                    applicantListContainer.innerHTML = `<p class="text-gray-500">No applicants for this role yet.</p>`;
                    return;
                }
                applicantListContainer.innerHTML = filteredApplicants.map(applicant => `
                    <div class="bg-white border p-4 rounded-lg shadow-sm flex justify-between items-center">
                        <div>
                            <p class="font-bold text-lg text-gray-800">${applicant.name}</p>
                            <p class="text-sm text-gray-500">${applicant.email} | CGPA: ${applicant.cgpa}</p>
                        </div>
                        <button class="px-4 py-2 text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition" onclick="startHrAnalysis(${applicant.id})">
                            Analyze Resume
                        </button>
                    </div>
                `).join('');
            }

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

            // async function startHrAnalysis(applicantId) {
            //     currentCandidateId = applicantId;
            //     const applicants = JSON.parse(localStorage.getItem('applicants'));
            //     const candidate = applicants.find(a => a.id === applicantId);
            //     if (!candidate) return;

            //     showPage('analysis-page');
            //     document.getElementById('candidate-name-display').textContent = candidate.name;
            //     document.getElementById('analysis-loader').classList.remove('hidden');
            //     document.getElementById('analysis-content').classList.add('hidden');

            //     try {
            //         const scores = await getGeminiScores(candidate.resumeText, candidate.jobRole);
            //         document.getElementById('soft-skills-analysis').textContent = scores.soft_skills.justification;
            //         document.getElementById('soft-skills-score').textContent = scores.soft_skills.score;
            //         document.getElementById('achievements-analysis').textContent = scores.achievements.justification;
            //         document.getElementById('achievements-score').textContent = scores.achievements.score;
            //         document.getElementById('projects-analysis').textContent = scores.projects.justification;
            //         document.getElementById('projects-score').textContent = scores.projects.score;
            //         const resumeScore = Math.round((scores.soft_skills.score + scores.achievements.score + scores.projects.score) / 3);
            //         document.getElementById('resume-score').textContent = resumeScore;
            //     } catch (error) {
            //         console.error("Error fetching Gemini analysis:", error);
            //         alert("Could not get AI analysis.");
            //     }

            //     document.getElementById('github-score').textContent = Math.floor(Math.random() * (95 - 60 + 1)) + 60;
            //     document.getElementById('linkedin-score').textContent = Math.floor(Math.random() * (95 - 60 + 1)) + 60;
            //     document.getElementById('academic-score').value = (parseFloat(candidate.cgpa) * 10).toFixed(0);

            //     document.getElementById('analysis-loader').classList.add('hidden');
            //     document.getElementById('analysis-content').classList.remove('hidden');
            // }

            // =================================================================
            // UTILITIES & API SIMULATIONS
            // =================================================================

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

    // --- GEMINI API CALLS ---
        const API_KEY = "AIzaSyBjrQuHv_eXnhljAqf5TUBAEb3z8grl9cE";
        const API_URL = `https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key=${API_KEY}`;

        async function makeGeminiApiCall(prompt, fallbackData = null) {
            const payload = {
                contents: [{ parts: [{ text: prompt }] }],
                generationConfig: { temperature: 0.7 }
            };

            try {
                const res = await fetch(API_URL, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });

                if (!res.ok) {
                    const errData = await res.json();
                    console.warn("API call failed, using fallback data.", errData);
                    return fallbackData;
                }

                const data = await res.json();
                if (data.candidates?.[0]?.content?.parts?.[0]?.text) {
                    try {
                        return JSON.parse(data.candidates[0].content.parts[0].text);
                    } catch {
                        return { rawText: data.candidates[0].content.parts[0].text };
                    }
                } else {
                    console.warn("No content returned, using fallback.");
                    return fallbackData;
                }
            } catch (error) {
                console.error("Request failed:", error);
                return fallbackData;
            }
        }

        function getGeminiScores(resumeText) {
            const prompt = `Act as an expert HR analyst. Analyze this resume and provide scores (0-100) for soft skills, achievements, and projects, with a one-sentence justification each.`;
            const fallback = {
                soft_skills: { score: 85, justification: "Good teamwork and communication." },
                achievements: { score: 90, justification: "Strong project experience." },
                projects: { score: 88, justification: "Relevant technical projects." }
            };
            return makeGeminiApiCall(`RESUME:\n${resumeText}`, fallback);
        }

        // --- DOM UPDATING FUNCTION ---
        async function analyzeResume(resumeText) {
            document.getElementById("analysis-loader").classList.remove("hidden");
            document.getElementById("analysis-content").classList.add("hidden");

            const scores = await getGeminiScores(resumeText);

            if (scores) {
                document.getElementById("soft-skills-score").textContent = scores.soft_skills.score;
                document.getElementById("soft-skills-analysis").textContent = scores.soft_skills.justification;

                document.getElementById("achievements-score").textContent = scores.achievements.score;
                document.getElementById("achievements-analysis").textContent = scores.achievements.justification;

                document.getElementById("projects-score").textContent = scores.projects.score;
                document.getElementById("projects-analysis").textContent = scores.projects.justification;
            }

            document.getElementById("analysis-loader").classList.add("hidden");
            document.getElementById("analysis-content").classList.remove("hidden");
        }

        // --- Run Example ---
        const sampleResume = "John Doe, experienced in Python, AWS, and web development...";
        analyzeResume(sampleResume);



            // // =================================================================
            // // SCORING
            // // =================================================================
            // function calculateTotalScore() {
            //     const scores = [
            //         parseInt(document.getElementById('resume-score').textContent) || 0,
            //         parseInt(document.getElementById('github-score').textContent) || 0,
            //         parseInt(document.getElementById('linkedin-score').textContent) || 0,
            //         parseInt(document.getElementById('gd-score').value) || 0,
            //         parseInt(document.getElementById('aptitude-score').value) || 0,
            //         parseInt(document.getElementById('technical-score').value) || 0,
            //         parseInt(document.getElementById('academic-score').value) || 0
            //     ];

            //     const validScores = scores.filter(score => !isNaN(score) && score > 0);
            //     if (validScores.length < 7) { // Ensure all 7 scores are entered
            //         alert("Please ensure all score fields, including HR evaluations, are filled out.");
            //         return;
            //     }
            //     const average = validScores.reduce((sum, score) => sum + score, 0) / validScores.length;
            //     document.getElementById('final-score').textContent = average.toFixed(1);
            //     showPage('total-score-page');
            // }
