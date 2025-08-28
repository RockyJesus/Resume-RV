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



// function filterApplicantsByJob(jobId) {
//     const applicants = JSON.parse(localStorage.getItem('applicants'));
//     const applicantListContainer = document.getElementById('applicant-list');
//     const filteredApplicants = applicants.filter(a => a.jobId == jobId);

//     if (filteredApplicants.length === 0) {
//         applicantListContainer.innerHTML = `<p class="text-gray-500">No applicants for this role yet.</p>`;
//         return;
//     }
//     applicantListContainer.innerHTML = filteredApplicants.map(applicant => `
//         <div class="bg-white border p-4 rounded-lg shadow-sm flex justify-between items-center">
//             <div>
//                 <p class="font-bold text-lg text-gray-800">${applicant.name}</p>
//                 <p class="text-sm text-gray-500">${applicant.email} | CGPA: ${applicant.cgpa}</p>
//             </div>
//             <button class="px-4 py-2 text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition" onclick="startHrAnalysis(${applicant.id})">
//                 Analyze Resume
//             </button>
//         </div>
//     `).join('');
// }
