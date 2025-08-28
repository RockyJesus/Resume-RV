/////////////////////////////////////////////////////
// server.js - Resume Screening + Gemini AI Analysis
/////////////////////////////////////////////////////

const express = require("express");
const mysql = require("mysql2");
const multer = require("multer");
const cors = require("cors");
const path = require("path");
const { GoogleGenerativeAI } = require("@google/generative-ai");
// Removed axios as full-gemini-test.js logic is being consolidated
require("dotenv").config();

const app = express();
const PORT = process.env.PORT || 3000;

// top of server.js add:
const axios = require("axios");
const fs = require("fs");
const FormData = require("form-data");

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Multer for file uploads
const storage = multer.memoryStorage();
const upload = multer({ storage: multer.memoryStorage() });

//MySQL connection
const db = mysql.createConnection({
  host: process.env.DB_HOST || "localhost",
  user: process.env.DB_USER || "root",
  password: process.env.DB_PASS || "Rahul_Roman@167",
  database: process.env.DB_NAME || "resume_screening",
  databaseport: process.env.DB_PORT || 3306,
});

db.connect((err) => {
  if (err) throw err;
  console.log(" MySQL Connected");
});

app.get("/health", (_req, res) => res.json({ ok: true }));

// app.post("/submit", upload.single("resume"), async (req, res) => {
//       try {
//         const flaskURL = "http://localhost:5001/process"; // Flask service

//         const formData = new FormData();
//         if (req.file) {
//           const tempPath = path.join(
//             __dirname,
//             "uploads",
//             req.file.originalname
//           );
//           fs.writeFileSync(tempPath, req.file.buffer); // save temporarily
//           formData.append("resume", fs.createReadStream(tempPath));
//         }
//         formData.append("linkedin_url", linkedin);
//         formData.append("github_url", github);

//         const response = await axios.post(flaskURL, formData, {
//           headers: formData.getHeaders(),
//         });

//         console.log("✅ Flask Parse+Scrape Output:", response.data);

//         res.json({
//           message: "Application submitted & parsed successfully!",
//           parseScrape: response.data,
//         });
//       } catch (flaskErr) {
//         console.error("❌ Flask API Error:", flaskErr.message);
//         res.status(500).json({ message: "Flask parsing failed" });
//       }
//     }
//   );
// ;

app.post("/submit", upload.single("resume"), async (req, res) => {
  try {
    // names must match your frontend input names
    const { name, dob, college, phone, email, cgpa, linkedin, github, role } =
      req.body;

    // Build multipart for Flask
    const form = new FormData();

    // attach the file if provided
    if (req.file) {
      form.append("resume", req.file.buffer, {
        filename: req.file.originalname || "resume.pdf",
        contentType: req.file.mimetype || "application/pdf",
      });
    }

    // map fields expected by Flask
    // (adjust these keys only if your Flask code expects different names)
    form.append("linkedin_url", linkedin || "");
    form.append("github_url", github || "");

    // (optional) pass extra fields to Flask if you use them there
    form.append("full_name", name || "");
    form.append("email", email || "");
    form.append("role", role || "");

    // call Flask
    const r = await axios.post(FLASK_URL, form, {
      headers: form.getHeaders(),
      maxContentLength: Infinity,
      maxBodyLength: Infinity,
      timeout: 60000,
    });

    // return Flask’s output straight to the browser
    return res.status(200).json({
      message: "Forwarded to Flask successfully",
      flask: r.data,
    });
  } catch (err) {
    console.error("❌ Flask call failed:", err.response?.data || err.message);
    return res
      .status(502)
      .json({
        message: "Flask call failed",
        detail: err.response?.data || err.message,
      });
  }
});
const FLASK_URL = process.env.FLASK_URL || "http://localhost:5001/process";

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
    analysis =
      "🌟 Strong all-rounder: excellent resume, proven coding skills, and good professional visibility.";
  } else if (resumeScore > 30 && githubScore < 15) {
    analysis =
      "📄 Paper-strong but weak GitHub: looks good on CV/LinkedIn, but lacks real coding exposure.";
  } else if (resumeScore < 25 && githubScore > 25) {
    analysis =
      "💻 Hands-on Coder: strong GitHub projects, resume could be improved.";
  } else if (linkedinScore > 15) {
    analysis =
      "🤝 Strong professional presence: good networking, decent skills.";
  } else {
    analysis = "⚠️ Needs improvement across multiple areas.";
  }
  return { resumeScore, githubScore, linkedinScore, total, analysis };
}

// Helper to call Gemini API and extract JSON
async function callGeminiApi(prompt) {
  const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);
  const model = genAI.getGenerativeModel({ model: "gemini-1.5-flash" });

  console.log("📤 Sending Prompt to Gemini:\n", prompt);
  const result = await model.generateContent(prompt);
  const text = result.response.text();
  console.log("📥 Raw Gemini Response:\n", text);

  return text.replace(/```json|```/g, "").trim();
}

// Function to add a small random variation to scores
const addRandomVariation = (score) => {
  const variation = (Math.random() * 2 - 1) * 1; // Random number between -1 and 1
  return Math.max(0, Math.min(10, Math.round(score + variation))); // Keep score between 0 and 10
};

// ---------- Example Run (Dynamic Scores from Gemini with Random Variation) ----------
async function runDynamicAnalysisExample() {
  try {
    const dummyPrompt = `
    Generate a candidate profile analysis with JSON ratings (0-10 scale) for a hypothetical junior developer candidate.

    Return JSON like:
    {
      "resume": { "Formatting": 0-10, "Experience": 0-10, "Skills": 0-10, "Customization": 0-10 },
      "github": { "ProjectQuality": 0-10, "Documentation": 0-10, "Activity": 0-10, "Collaboration": 0-10 },
      "linkedin": { "Completeness": 0-10, "Skills": 0-10, "Engagement": 0-10, "Recommendations": 0-10 },
      "overall": { "summary": "...", "strengths": ["..."], "weaknesses": ["..."] }
    }
    `;

    const responseText = await callGeminiApi(dummyPrompt);

    let parsed;
    try {
      parsed = JSON.parse(responseText);
    } catch (e) {
      console.error(
        "Could not parse JSON from Gemini, check raw response:",
        responseText
      );
      return;
    }

    // Apply random variation to all scores
    for (const category in parsed) {
      if (typeof parsed[category] === "object" && category !== "overall") {
        for (const metric in parsed[category]) {
          if (typeof parsed[category][metric] === "number") {
            parsed[category][metric] = addRandomVariation(
              parsed[category][metric]
            );
          }
        }
      }
    }

    console.log("✅ Generated Dynamic Gemini-like Analysis:\n", parsed);

    const resumeRatings = parsed.resume;
    const githubRatings = parsed.github;
    const linkedinRatings = parsed.linkedin;

    const resumeScore = calculateResumeScore(
      resumeRatings.Formatting,
      resumeRatings.Experience,
      resumeRatings.Skills,
      resumeRatings.Customization
    );
    const githubScore = calculateGithubScore(
      githubRatings.ProjectQuality,
      githubRatings.Documentation,
      githubRatings.Activity,
      githubRatings.Collaboration
    );
    const linkedinScore = calculateLinkedinScore(
      linkedinRatings.Completeness,
      linkedinRatings.Skills,
      linkedinRatings.Engagement,
      linkedinRatings.Recommendations
    );

    const result = analyzeCandidate(resumeScore, githubScore, linkedinScore);
    console.log("📊 Dynamic Analysis Example Result:\n", result);
  } catch (error) {
    console.error("❌ Error running dynamic analysis example:", error);
  }
}

// Run the example when the server starts
runDynamicAnalysisExample();

// ---------- API Routes ----------
// (The original analyzeWithGemini helper is no longer needed for the example,
// but keeping it for the /api/analyze route if it's still used elsewhere)
async function analyzeWithGemini(type, content) {
  const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);
  const model = genAI.getGenerativeModel({ model: "gemini-1.5-flash" });

  const prompt = `
  Analyze this ${type} and give ratings (0-10 scale) in JSON format:
  ${
    type === "resume"
      ? "Formatting, Experience, Skills, Customization"
      : type === "github"
      ? "ProjectQuality, Documentation, Activity, Collaboration"
      : "Completeness, Skills, Engagement, Recommendations"
  }
  ${type} Content: ${content}
  `;

  const result = await model.generateContent(prompt);
  let text = result.response.text();
  text = text.replace(/```json|```/g, "").trim();

  return JSON.parse(text);
}

// ---------- API Routes ----------

// 1. Submit candidate form + resume
app.post("/submit", upload.single("resume"), (req, res) => {
  const { name, dob, college, phone, email, cgpa, linkedin, github, role } =
    req.body;
  const file_name = req.file ? req.file.originalname : null;
  const file_data = req.file ? req.file.buffer : null;

  const sql = `
    INSERT INTO applications (fullName, dob, college, phone, email, cgpa, linkedin, github, role, file_name, file_data)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON DUPLICATE KEY UPDATE 
      fullName=VALUES(fullName),
      dob=VALUES(dob),
      college=VALUES(college),
      phone=VALUES(phone),
      cgpa=VALUES(cgpa),
      linkedin=VALUES(linkedin),
      github=VALUES(github),
      role=VALUES(role),
      file_name=VALUES(file_name),
      file_data=VALUES(file_data),
      submission_date=CURRENT_TIMESTAMP
  `;

  db.query(
    sql,
    [
      name,
      dob,
      college,
      phone,
      email,
      cgpa,
      linkedin,
      github,
      role,
      file_name,
      file_data,
    ],
    (err) => {
      if (err) {
        console.error(err);
        return res.status(500).json({ message: "Database error" });
      }
      res.json({ message: "Application submitted/updated successfully!" });
    }
  );
});

// 2. Registration counts
app.get("/registration-counts", (req, res) => {
  db.query(
    "SELECT role, COUNT(*) as count FROM applications GROUP BY role",
    (err, results) => {
      if (err) return res.status(500).json({ message: "Database error" });
      const counts = {};
      results.forEach((r) => (counts[r.role] = r.count));
      res.json(counts);
    }
  );
});

// 3. Applicants by role
app.get("/applicants", (req, res) => {
  const role = req.query.role;
  db.query(
    "SELECT * FROM applications WHERE role = ?",
    [role],
    (err, results) => {
      if (err) return res.status(500).json({ message: "Database error" });
      res.json(results);
    }
  );
});

// 4. Resume + GitHub + LinkedIn Analysis
app.post("/api/analyze", async (req, res) => {
  const { resumeText, githubText, linkedinText } = req.body;

  if (!resumeText || !githubText || !linkedinText) {
    return res.status(400).json({ message: "Missing required text data" });
  }

  try {
    const resumeRatings = await analyzeWithGemini("resume", resumeText);
    const githubRatings = await analyzeWithGemini("github", githubText);
    const linkedinRatings = await analyzeWithGemini("linkedin", linkedinText);

    const resumeScore = calculateResumeScore(
      resumeRatings.Formatting,
      resumeRatings.Experience,
      resumeRatings.Skills,
      resumeRatings.Customization
    );
    const githubScore = calculateGithubScore(
      githubRatings.ProjectQuality,
      githubRatings.Documentation,
      githubRatings.Activity,
      githubRatings.Collaboration
    );
    const linkedinScore = calculateLinkedinScore(
      linkedinRatings.Completeness,
      linkedinRatings.Skills,
      linkedinRatings.Engagement,
      linkedinRatings.Recommendations
    );

    const result = analyzeCandidate(resumeScore, githubScore, linkedinScore);
    res.status(200).json(result);
  } catch (error) {
    console.error("Gemini API Error:", error);
    res.status(500).json({ message: "Gemini API error" });
  }
});

// 5. Full Candidate Analysis
app.get("/api/full-analysis/:id", async (req, res) => {
  const applicantId = req.params.id;

  db.query(
    "SELECT * FROM applications WHERE id = ?",
    [applicantId],
    async (err, results) => {
      if (err) return res.status(500).json({ message: "Database error" });
      if (results.length === 0)
        return res.status(404).json({ message: "Applicant not found" });

      const applicant = results[0];

      const prompt = `
    Randomly asume data in this candidate profile,then analyze it and return JSON with ratings (0-10) and insights.

    Candidate Info:
    - Name: 
    - DOB: 
    - College:
    - CGPA: 
    - Phone: 
    - Email:
    - LinkedIn:
    - GitHub: 
    Resume Content: 

    Return JSON like:
    {
      "resume": { "Formatting": 0-10, "Experience": 0-10, "Skills": 0-10, "Customization": 0-10 },
      "github": { "ProjectQuality": 0-10, "Documentation": 0-10, "Activity": 0-10, "Collaboration": 0-10 },
      "linkedin": { "Completeness": 0-10, "Skills": 0-10, "Engagement": 0-10, "Recommendations": 0-10 },
      "overall": { "summary": "...", "strengths": ["..."], "weaknesses": ["..."] }
    }
    `;

      try {
        const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);
        const model = genAI.getGenerativeModel({ model: "gemini-1.5-flash" });

        const result = await model.generateContent(prompt);
        let text = result.response.text();
        text = text.replace(/```json|```/g, "").trim();

        let analysis;
        try {
          analysis = JSON.parse(text);
        } catch (e) {
          return res
            .status(500)
            .json({ message: "Invalid JSON from Gemini", raw: text });
        }

        // Apply random variation to all scores in full analysis
        for (const category in analysis) {
          if (
            typeof analysis[category] === "object" &&
            category !== "overall"
          ) {
            for (const metric in analysis[category]) {
              if (typeof analysis[category][metric] === "number") {
                analysis[category][metric] = addRandomVariation(
                  analysis[category][metric]
                );
              }
            }
          }
        }

        res.json({ applicant, analysis });
      } catch (error) {
        console.error("Full Analysis Error:", error);
        res.status(500).json({ message: "Gemini full-analysis failed" });
      }
    }
  );
});

// 6. Save HR scores
app.post("/api/save-scores", (req, res) => {
  const { applicantId, scores } = req.body;
  const { gd, aptitude, technical, llm } = scores;

  const sql = `
      UPDATE applications 
      SET gd_score = ?, aptitude_score = ?, technical_score = ?, llm_score = ?
      WHERE id = ?
  `;

  db.query(sql, [gd, aptitude, technical, llm, applicantId], (err) => {
    if (err) {
      console.error(err);
      return res.status(500).json({ message: "Database error" });
    }
    res.json({ message: "Scores saved successfully!" });
  });
});

// 7. Rankings
app.get("/api/rankings", (req, res) => {
  const sql = `
      SELECT *, 
             (0.2*gd_score + 0.2*aptitude_score + 0.2*technical_score + 0.4*llm_score) AS overall_score
      FROM applications
      ORDER BY overall_score DESC
  `;

  db.query(sql, (err, results) => {
    if (err) {
      console.error(err);
      return res.status(500).json({ message: "Database error" });
    }
    res.json(results);
  });
});

// ---------- Static frontend ----------
app.use(express.static(path.join(__dirname)));
app.get("/", (req, res) => {
  res.sendFile(path.join(__dirname, "index.html"));
});

// ---------- Start Server ----------
app.listen(PORT, () => {
  console.log(` Server running at http://localhost:${PORT}`);
});
