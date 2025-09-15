// test-hf.js
const fetch = require("node-fetch");
require("dotenv").config();

const HF_API_KEY = process.env.HF_API_KEY;

async function testHF() {
  const inputText = "The MedBot AI project is an intelligent assistant designed to help doctors and patients.";

  try {
    const res = await fetch(
      "https://api-inference.huggingface.co/models/facebook/bart-large-cnn",
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${HF_API_KEY}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ inputs: inputText }),
      }
    );

    const data = await res.json();
    console.log("Response:", data);

    if (Array.isArray(data) && data[0]?.summary_text) {
      console.log("✅ Summary:", data[0].summary_text);
    } else {
      console.log("⚠️ Hugging Face did not return a summary.");
    }
  } catch (err) {
    console.error("❌ Error calling Hugging Face:", err);
  }
}

testHF();
