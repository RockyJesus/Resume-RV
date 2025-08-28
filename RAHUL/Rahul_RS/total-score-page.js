function calculateTotalScore() {
    const scores = [
        parseInt(document.getElementById('resume-score').textContent) || 0,
        parseInt(document.getElementById('github-score').textContent) || 0,
        parseInt(document.getElementById('linkedin-score').textContent) || 0,
        parseInt(document.getElementById('gd-score').value) || 0,
        parseInt(document.getElementById('aptitude-score').value) || 0,
        parseInt(document.getElementById('technical-score').value) || 0,
        parseInt(document.getElementById('academic-score').value) || 0
    ];

    const validScores = scores.filter(score => !isNaN(score) && score > 0);
    if (validScores.length < 7) { // Ensure all 7 scores are entered
        alert("Please ensure all score fields, including HR evaluations, are filled out.");
        return;
    }
    const average = validScores.reduce((sum, score) => sum + score, 0) / validScores.length;
    document.getElementById('final-score').textContent = average.toFixed(1);
    showPage('total-score-page');
}
