// ---------- Scoring Functions ----------
function calculateResumeScore(f, e, s, c) {
  return 40 * ((0.1 * f + 0.4 * e + 0.4 * s + 0.1 * c) / 10);
}
function calculateGithubScore(q, d, a, c) {
  if (q === 0 && d === 0 && a === 0 && c === 0) return 2;
  return 30 * ((0.4 * q + 0.3 * d + 0.2 * a + 0.1 * c) / 10);
}
function calculateLinkedinScore(c, s, e, r) {
  return 30 * ((0.5 * c + 0.15 * s + 0.2 * e + 0.15 * r) / 10);
}
function analyzeCandidate(resumeScore, githubScore, linkedinScore) {
  const total = resumeScore + githubScore + linkedinScore;
  let analysis = "";

  if (resumeScore > 30 && githubScore > 30 && linkedinScore > 15) {
    analysis = "🌟 Strong all-rounder: excellent resume, proven coding skills, and good professional visibility.";
  } else if (resumeScore > 30 && githubScore < 15) {
    analysis = "📄 Paper-strong but weak GitHub: looks good on CV/LinkedIn, but lacks real coding exposure.";
  } else if (resumeScore < 25 && githubScore > 25) {
    analysis = "💻 Hands-on Coder: strong GitHub projects, resume could be improved.";
  } else if (linkedinScore > 15) {
    analysis = "🤝 Strong professional presence: good networking, decent skills.";
  } else {
    analysis = "⚠️ Needs improvement across multiple areas.";
  }
  return { resumeScore, githubScore, linkedinScore, total, analysis };
}

// ---------- Example Run ----------
// Change these numbers manually to test
const resumeScore = calculateResumeScore(8, 9, 7, 6);
const githubScore = calculateGithubScore(7, 6, 8, 5);
const linkedinScore = calculateLinkedinScore(9, 7, 6, 5);

console.log(analyzeCandidate(resumeScore, githubScore, linkedinScore));
