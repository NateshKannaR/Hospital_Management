const express = require("express");
const multer = require("multer");
const fetch = require("node-fetch");
const pdfParse = require("pdf-parse");
const dotenv = require("dotenv");
const fs = require("fs");
const path = require("path");
const Tesseract = require("tesseract.js");
const { fromPath } = require("pdf2pic");

dotenv.config();

const app = express();
const PORT = 5002;

// Enable CORS for all routes
app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS');
  res.header('Access-Control-Allow-Headers', 'Origin, X-Requested-With, Content-Type, Accept, Authorization');
  if (req.method === 'OPTIONS') {
    res.sendStatus(200);
  } else {
    next();
  }
});

// File upload setup
const upload = multer({ dest: "uploads/" });

// Hugging Face API
const HF_API_URL =
  "https://api-inference.huggingface.co/models/facebook/bart-large-cnn";
const HF_API_KEY = process.env.HF_API_KEY;

// Helper: call Hugging Face model
async function queryHuggingFace(text, instruction = "summarize") {
  const response = await fetch(HF_API_URL, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${HF_API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ inputs: `${instruction}: ${text}` }),
  });

  const data = await response.json();
  return data[0]?.summary_text || null;
}

// Split text into chunks for HuggingFace
function chunkText(text, maxLen = 2000) {
  const chunks = [];
  let start = 0;
  while (start < text.length) {
    chunks.push(text.slice(start, start + maxLen));
    start += maxLen;
  }
  return chunks;
}

// OCR fallback for scanned PDFs
async function ocrPDF(filePath) {
  console.log("Running OCR...");

  const options = {
    density: 200,
    saveFilename: "ocr_page",
    savePath: "./temp",
    format: "png",
    width: 1200,
    height: 1600,
  };

  const convert = fromPath(filePath, options);

  // Get number of pages using pdf-parse metadata
  const fileBuffer = fs.readFileSync(filePath);
  const pdfData = await pdfParse(fileBuffer);
  const pageCount = pdfData.numpages || 1;

  let fullText = "";

  for (let i = 1; i <= pageCount; i++) {
    try {
      console.log(`Converting page ${i} to image...`);
      const result = await convert(i);

      console.log(`Running OCR on page ${i}...`);
      const { data } = await Tesseract.recognize(result.path, "eng", {
        logger: (m) => console.log(m.status, m.progress),
      });

      fullText += data.text + "\n\n";

      // cleanup temp image
      try {
        fs.unlinkSync(result.path);
      } catch (e) {
        console.warn("Could not remove temp image:", e.message);
      }
    } catch (err) {
      console.error("OCR failed for page", i, err);
    }
  }

  return fullText.trim();
}

// Route: Upload and summarize PDF
app.post("/api/upload-report", upload.single("file"), async (req, res) => {
  try {
    const filePath = req.file.path;
    let fullText = "";

    try {
      const fileBuffer = fs.readFileSync(filePath);
      const pdfData = await pdfParse(fileBuffer);
      fullText = pdfData.text.trim();
    } catch (err) {
      console.log("pdf-parse failed:", err.message);
    }

    // If no text found, use OCR fallback
    if (!fullText) {
      fullText = await ocrPDF(filePath);
    }

    // Cleanup uploaded file
    fs.unlinkSync(filePath);

    if (!fullText) {
      return res.json({
        summary: "",
        problems: [],
      });
    }

    const chunks = chunkText(fullText);
    const summaries = [];
    const problemsList = [];

    for (const chunk of chunks) {
      const summary = await queryHuggingFace(chunk, "summarize");
      const problems = await queryHuggingFace(
        chunk,
        "List main problems and risks"
      );
      if (summary) summaries.push(summary);
      if (problems) problemsList.push(problems);
    }

    // Return processed data
    res.json({
      summary: summaries.join("\n\n"),
      problems: problemsList.flatMap((p) =>
        p
          .split(/[\n.;]+/)
          .map((x) => x.trim())
          .filter(Boolean)
      ),
    });
  } catch (err) {
    console.error("Error processing report:", err);
    res.status(500).json({ error: "Failed to process report" });
  }
});

// Health check endpoint
app.get("/", (req, res) => {
  res.json({ status: "MEDBOT Server Running", port: PORT, timestamp: new Date().toISOString() });
});

app.get("/health", (req, res) => {
  res.json({ status: "healthy", service: "MEDBOT Report Analysis" });
});

// Ensure required folders exist
if (!fs.existsSync("./temp")) {
  fs.mkdirSync("./temp");
}
if (!fs.existsSync("./uploads")) {
  fs.mkdirSync("./uploads");
}

app.listen(PORT, () =>
  console.log(`✅ Server running on http://localhost:${PORT}`)
);
