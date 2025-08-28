// pages/analysis-page.js
import { useState } from 'react';

export default function AnalysisPage() {
  const [resumeText, setResumeText] = useState('');
  const [githubText, setGithubText] = useState('');
  const [linkedinText, setLinkedinText] = useState('');
  const [loading, setLoading] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [error, setError] = useState(null);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setAnalysisResult(null);

    try {
      const response = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resumeText, githubText, linkedinText }),
      });

      if (!response.ok) {
        throw new Error('Analysis failed. Please check your inputs.');
      }

      const data = await response.json();
      setAnalysisResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: '20px', maxWidth: '800px', margin: '0 auto' }}>
      <h1>Candidate Analysis</h1>
      <form onSubmit={handleAnalyze}>
        <div style={{ marginBottom: '15px' }}>
          <label htmlFor="resume">Resume Text:</label>
          <textarea
            id="resume"
            value={resumeText}
            onChange={(e) => setResumeText(e.target.value)}
            style={{ width: '100%', height: '150px' }}
          />
        </div>
        <div style={{ marginBottom: '15px' }}>
          <label htmlFor="github">GitHub Text:</label>
          <textarea
            id="github"
            value={githubText}
            onChange={(e) => setGithubText(e.target.value)}
            style={{ width: '100%', height: '150px' }}
          />
        </div>
        <div style={{ marginBottom: '15px' }}>
          <label htmlFor="linkedin">LinkedIn Text:</label>
          <textarea
            id="linkedin"
            value={linkedinText}
            onChange={(e) => setLinkedinText(e.target.value)}
            style={{ width: '100%', height: '150px' }}
          />
        </div>
        <button type="submit" disabled={loading} style={{ padding: '10px 20px' }}>
          {loading ? 'Analyzing...' : 'Analyze Candidate'}
        </button>
      </form>

      {analysisResult && (
        <div style={{ marginTop: '30px', borderTop: '1px solid #ccc', paddingTop: '20px' }}>
          <h2>📊 Final Results:</h2>
          <p><strong>Resume Score:</strong> {analysisResult.resumeScore.toFixed(2)}</p>
          <p><strong>GitHub Score:</strong> {analysisResult.githubScore.toFixed(2)}</p>
          <p><strong>LinkedIn Score:</strong> {analysisResult.linkedinScore.toFixed(2)}</p>
          <p><strong>Total Score (out of 100):</strong> {analysisResult.total.toFixed(2)}</p>
          <p><strong>Analysis:</strong> {analysisResult.analysis}</p>
        </div>
      )}

      {error && (
        <div style={{ marginTop: '20px', color: 'red' }}>
          <p>Error: {error}</p>
        </div>
      )}
    </div>
  );
}