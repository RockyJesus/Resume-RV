// gemini.mjs

import fetch from 'node-fetch'; // Only needed for Node <18
 
const API_KEY = "AIzaSyBjrQuHv_eXnhljAqf5TUBAEb3z8grl9cE";

const API_URL =

  "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-latest:generateContent";
 
async function sendPrompt(prompt) {

  try {

    const response = await fetch(`${API_URL}?key=${API_KEY}`, {

      method: "POST",

      headers: { "Content-Type": "application/json" },

      body: JSON.stringify({

        prompt: prompt,  // Directly use 'prompt' here as per expected format

      }),

    });
 
    const data = await response.json();
 
    if (data.candidates?.length) {

      console.log(

        "🤖 Gemini Response:",

        data.candidates[0].content.parts[0].text

      );

    } else {

      console.log("⚠ No output:", JSON.stringify(data, null, 2));

    }

  } catch (err) {

    console.error("❌ Error:", err);

  }

}
 
// Test the function

sendPrompt(

  "Return JSON with FullName, Email, PhNo, Address, Date with dummy values."

);

 