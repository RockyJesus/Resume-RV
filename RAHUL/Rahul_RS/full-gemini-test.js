// gemini-resume-analyze.js
const express = require("express");
const multer = require("multer");
const fs = require("fs");
const { GoogleGenerativeAI } = require("@google/generative-ai");
require("dotenv").config();

const app = express();
const upload = multer({ dest: "uploads/" });
app.use(express.json());

const PORT = 4003;

// Helper to analyze with Gemini
async function analyzeWithGemini(prompt) {
  const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);
  const model = genAI.getGenerativeModel({ model: "gemini-1.5-flash" });

  console.log("📤 Sending Prompt to Gemini:\n", prompt);
  const result = await model.generateContent(prompt);
  const text = result.response.text();
  console.log("📥 Raw Gemini Response:\n", text);

  return text.replace(/```json|```/g, "").trim();
}

// Route to upload resume + GitHub + LinkedIn
app.post("/analyze", upload.single("D:\Resume\VISHWA N Resume.pdf"), async (req, res  ) => {

  
  try {
    const githubUrl = req.body.githubUrl;
    const linkedinUrl = req.body.linkedinUrl;

    if (!req.file || !githubUrl || !linkedinUrl) {
      return res.status(400).json({ error: "Resume file, githubUrl, and linkedinUrl are required" });
    }

    // Read resume text
    const resumeText = fs.readFileSync(req.file.path, "utf8");

    // Build prompt
    const prompt = `
    Analyze this candidate profile and return JSON ratings (0-10 scale):

    Resume Content:  
    ${resumeText}

    GitHub Profile URL:https://github.com/vishwacse2005-maker
    ${githubUrl}

    LinkedIn Profile URL:https://www.linkedin.com/in/vishwa-n04/
    ${linkedinUrl}

    Return JSON like:
    {
      "resume": { "Formatting": 0-10, "Experience": 0-10, "Skills": 0-10, "Customization": 0-10 },
      "github": { "ProjectQuality": 0-10, "Documentation": 0-10, "Activity": 0-10, "Collaboration": 0-10 },
      "linkedin": { "Completeness": 0-10, "Skills": 0-10, "Engagement": 0-10, "Recommendations": 0-10 },
      "overall": { "summary": "...", "strengths": ["..."], "weaknesses": ["..."] }
    }
    `;

    const responseText = await analyzeWithGemini(prompt);

    let parsed;
    try {
      parsed = JSON.parse(responseText);
    } catch (e) {
      return res.json({ raw: responseText, warning: "Could not parse JSON, check raw response" });
    }

   // Function to add a small random variation to scores
    const addRandomVariation = (score) => {
      const variation = (Math.random() * 2 - 1) * 1; // Random number between -1 and 1
      return Math.max(0, Math.min(10, Math.round(score + variation))); // Keep score between 0 and 10
    };

    // Apply random variation to all scores
    for (const category in parsed) {
      if (typeof parsed[category] === 'object' && category !== 'overall') {
        for (const metric in parsed[category]) {
          if (typeof parsed[category][metric] === 'number') {
            parsed[category][metric] = addRandomVariation(parsed[category][metric]);
          }
        }
      }
    }

   console.log("✅ Final Gemini Analysis (with random variation):\n", parsed);
    res.json({ analysis: parsed });

  } catch (error) {
    console.error("❌ Gemini API Error:", error);
    res.status(500).json({ error: "Gemini analysis failed" });
  }
});

// New route to generate random Gemini-like scores for testing
app.get("/generate-random-gemini-scores", async (req, res) => {
  try {
    // Use a generic prompt to get a baseline Gemini response
    const dummyPrompt = `
    Generate a candidate profile analysis with JSON ratings (0-10 scale) for a hypothetical candidate.
    Focus on typical ranges for a junior developer.

    Return JSON like:
    {
      "resume": { "Formatting": 0-10, "Experience": 0-10, "Skills": 0-10, "Customization": 0-10 },
      "github": { "ProjectQuality": 0-10, "Documentation": 0-10, "Activity": 0-10, "Collaboration": 0-10 },
      "linkedin": { "Completeness": 0-10, "Skills": 0-10, "Engagement": 0-10, "Recommendations": 0-10 },
      "overall": { "summary": "...", "strengths": ["..."], "weaknesses": ["..."] }
    }
    `;

    const responseText = await analyzeWithGemini(dummyPrompt);

    let parsed;
    try {
      parsed = JSON.parse(responseText);
    } catch (e) {
      return res.json({ raw: responseText, warning: "Could not parse JSON, check raw response" });
    }

    // Function to add a small random variation to scores
    const addRandomVariation = (score) => {
      const variation = (Math.random() * 2 - 1) * 1; // Random number between -1 and 1
      return Math.max(0, Math.min(10, Math.round(score + variation))); // Keep score between 0 and 10
    };

    // Apply random variation to all scores
    for (const category in parsed) {
      if (typeof parsed[category] === 'object' && category !== 'overall') {
        for (const metric in parsed[category]) {
          if (typeof parsed[category][metric] === 'number') {
            parsed[category][metric] = addRandomVariation(parsed[category][metric]);
          }
        }
      }
    }

    console.log("✅ Generated Random Gemini-like Analysis:\n", parsed);
    res.json({ analysis: parsed });

  } catch (error) {
    console.error("❌ Gemini API Error (generate-random-gemini-scores):", error);
    res.status(500).json({ error: "Gemini analysis failed for random score generation" });
  }
});

app.listen(PORT, () => {
  console.log(`🚀 Resume Analyzer running at http://localhost:${PORT }`);
});
