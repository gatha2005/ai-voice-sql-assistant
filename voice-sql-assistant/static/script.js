const micBtn = document.getElementById("micBtn");
const micStatus = document.getElementById("micStatus");
const textInput = document.getElementById("textInput");
const sendBtn = document.getElementById("sendBtn");
const loading = document.getElementById("loading");
const resultSection = document.getElementById("resultSection");
const sqlOutput = document.getElementById("sqlOutput");
const spokenAnswer = document.getElementById("spokenAnswer");
const speakBtn = document.getElementById("speakBtn");
const tableWrapper = document.getElementById("tableWrapper");
const errorBox = document.getElementById("errorBox");

let lastSpokenAnswer = "";

// ---------- Speech Recognition (free, built into Chrome/Edge — no API key) ----------
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let isListening = false;

if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
        isListening = true;
        micBtn.classList.add("listening");
        micStatus.textContent = "Listening…";
    };

    recognition.onend = () => {
        isListening = false;
        micBtn.classList.remove("listening");
        micStatus.textContent = "Tap the mic and speak, or type below";
    };

    recognition.onerror = (event) => {
        micStatus.textContent = `Mic error: ${event.error}`;
    };

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        textInput.value = transcript;
        askQuestion(transcript);
    };
} else {
    micStatus.textContent = "Voice input isn't supported in this browser — please type instead.";
    micBtn.disabled = true;
}

micBtn.addEventListener("click", () => {
    if (!recognition) return;
    if (isListening) {
        recognition.stop();
    } else {
        recognition.start();
    }
});

sendBtn.addEventListener("click", () => {
    const text = textInput.value.trim();
    if (text) askQuestion(text);
});

textInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendBtn.click();
});

// ---------- Talk to Flask backend ----------
async function askQuestion(text) {
    hide(errorBox);
    hide(resultSection);
    show(loading);

    try {
        const res = await fetch("/process", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text }),
        });
        const data = await res.json();
        hide(loading);

        if (!data.success) {
            showError(data.error || "Something went wrong.");
            if (data.sql) sqlOutput.textContent = data.sql;
            return;
        }

        renderResult(data);
    } catch (err) {
        hide(loading);
        showError("Could not reach the server. Is the Flask app running?");
    }
}

function renderResult(data) {
    sqlOutput.textContent = data.sql;
    spokenAnswer.textContent = data.spoken_answer;
    lastSpokenAnswer = data.spoken_answer;

    tableWrapper.innerHTML = "";
    if (data.columns && data.columns.length > 0) {
        const table = document.createElement("table");

        const thead = document.createElement("thead");
        const headRow = document.createElement("tr");
        data.columns.forEach((col) => {
            const th = document.createElement("th");
            th.textContent = col;
            headRow.appendChild(th);
        });
        thead.appendChild(headRow);
        table.appendChild(thead);

        const tbody = document.createElement("tbody");
        data.rows.forEach((row) => {
            const tr = document.createElement("tr");
            row.forEach((cell) => {
                const td = document.createElement("td");
                td.textContent = cell === null ? "NULL" : cell;
                tr.appendChild(td);
            });
            tbody.appendChild(tr);
        });
        table.appendChild(tbody);
        tableWrapper.appendChild(table);
    }

    show(resultSection);
}

// ---------- Speech Synthesis (free, built into the browser) ----------
speakBtn.addEventListener("click", () => {
    if (!lastSpokenAnswer || !window.speechSynthesis) return;
    const utterance = new SpeechSynthesisUtterance(lastSpokenAnswer);
    utterance.lang = "en-IN";
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
});

function showError(message) {
    errorBox.textContent = message;
    show(errorBox);
}

function show(el) { el.classList.remove("hidden"); }
function hide(el) { el.classList.add("hidden"); }
