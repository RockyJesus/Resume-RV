async function handleUserFormSubmit(event) {
    event.preventDefault();
    const form = event.target;
    const formData = new FormData(form);
    const resumeFile = formData.get('resume');

    if (!resumeFile) {
        alert('Please upload a resume.');
        return;
    }

    try {
        // Create a new FormData object for the API request
        const apiFormData = new FormData();
        
        // Append all form fields
        apiFormData.append('name', formData.get('name'));
        apiFormData.append('email', formData.get('email'));
        apiFormData.append('linkedin', formData.get('linkedin'));
        apiFormData.append('github', formData.get('github'));
        apiFormData.append('resume', resumeFile);
        
        // Send data to Flask backend
        const response = await fetch('http://localhost:5000/process', {
            method: 'POST',
            body: apiFormData  // Let the browser set the correct Content-Type with boundary
        });

        const result = await response.json();
        
        if (result.status === 'success') {
            // Save to localStorage after successful API call
            const applicants = JSON.parse(localStorage.getItem('applicants') || '[]');
            const resumeText = await readPdfFile(resumeFile);
            
            const applicantData = {
                id: Date.now(),
                name: formData.get('name'),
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
        } else {
            throw new Error(result.message || 'Failed to process form');
        }
    } catch (error) {
        console.error('Error processing form:', error);
        alert(`Error: ${error.message || 'There was an error submitting your application.'}`);
    }
}
