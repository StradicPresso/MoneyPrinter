// Define constants inside DOMContentLoaded to ensure elements exist
let videoSubject, aiModel, voice, scriptLanguage, zipUrl, paragraphNumber, videoDuration;
let youtubeToggle, useMusicToggle, useGoogleVisionToggle, customPrompt;
let generateButton, cancelButton, advancedOptionsToggle;

// API Cost Configuration - Aligned with Backend Orchestrator
const API_COSTS = {
  "g4f": {
    name: "G4F (Multi-Provider)",
    cost: "Free",
    badge: "🆓 100% Free",
    badgeClass: "bg-green-100 border-green-300 text-green-700",
    description: "Free AI using multiple providers (Gemini, DeepAI, ChatGPT-ES, GPT-Go)",
    details: "Unlimited • Multiple fallbacks • No quotas"
  },
  "gemini": {
    name: "Google Gemini",
    cost: "Free (Limited)",
    badge: "💚 Free Limited",
    badgeClass: "bg-blue-100 border-blue-300 text-blue-700",
    description: "Google's Gemini models with daily quota limits",
    details: "Free tier • Daily limits • Fast responses"
  },
  "openai-gpt4o": {
    name: "OpenAI GPT-4o",
    cost: "$0.03-0.06/1K tokens",
    badge: "💎 Premium (~$0.10-0.30/video)",
    badgeClass: "bg-purple-100 border-purple-300 text-purple-700",
    description: "Premium OpenAI GPT-4o with strict quota management",
    details: "3 calls/session • Highest quality • Paid fallback"
  }
};

// Update cost indicator when model changes
const updateCostIndicator = () => {
  const selectedModel = aiModel.value;
  const costData = API_COSTS[selectedModel] || API_COSTS["g4f"]; // Default to G4F
  
  const costIndicator = document.getElementById("apiCostIndicator");
  const costDescription = document.getElementById("costDescription");
  
  if (costIndicator) {
    costIndicator.textContent = costData.badge;
    costIndicator.className = `ml-3 px-3 py-2 border-2 rounded-md text-sm font-semibold whitespace-nowrap transition-all ${costData.badgeClass}`;
  }
  
  if (costDescription) {
    costDescription.textContent = costData.description;
  }
  
  console.log(`Model changed to: ${selectedModel} - ${costData.cost}`);
};

// Listen for model changes - moved inside DOMContentLoaded
// aiModel.addEventListener("change", updateCostIndicator); // MOVED

// Initialize cost indicator on load - moved inside main DOMContentLoaded
// document.addEventListener("DOMContentLoaded", () => { // MOVED
//   // Set G4F as default if no stored preference
//   if (!localStorage.getItem("aiModelValue")) {
//     aiModel.value = "g4f";
//   }
//   updateCostIndicator();
// });

// advancedOptionsToggle.addEventListener("click", () => { // MOVED
//   // Change Emoji, from ▼ to ▲ and vice versa
//   const emoji = advancedOptionsToggle.textContent;
//   advancedOptionsToggle.textContent = emoji.includes("▼")
//     ? "Show less Options ▲"
//     : "Show Advanced Options ▼";
//   const advancedOptions = document.querySelector("#advancedOptions");
//   advancedOptions.classList.toggle("hidden");
// });


const cancelGeneration = () => {
  console.log("Canceling generation...");
  // Send request to /cancel
  fetch("http://localhost:8080/api/cancel", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
  })
    .then((response) => response.json())
    .then((data) => {
      alert(data.message);
      console.log(data);
    })
    .catch((error) => {
      alert("An error occurred. Please try again later.");
      console.log(error);
    });

  // Hide cancel button
  cancelButton.classList.add("hidden");

  // Enable generate button
  generateButton.disabled = false;
  generateButton.classList.remove("hidden");
};

const generateVideo = () => {
  console.log("Generating video...");
  
  // Check if all required elements exist
  if (!videoSubject || !aiModel || !voice || !scriptLanguage || !paragraphNumber || !videoDuration) {
    alert("Error: Some form elements are not loaded properly. Please refresh the page.");
    return;
  }
  
  // Disable button and change text
  generateButton.disabled = true;
  generateButton.classList.add("hidden");

  // Show cancel button
  cancelButton.classList.remove("hidden");

  let retryCount = 0;

  // Get values from input fields
  // Validation
  const subject = videoSubject.value.trim();
  if (!subject || subject.length > 500) {
    alert("Video subject must be non-empty and less than 500 characters.");
    return;
  }
  const sanitizedCustomPrompt = customPrompt.value.replace(/<script[^>]*>.*?<\/script>/gi, '');
  // Dynamic calculation
  const estimatedTokens = (subject.length + sanitizedCustomPrompt.length + scriptLanguage.value.length + paragraphNumber.value.length) / 4;
  const modelLimit = 4096;
  let duration = parseInt(videoDuration.value);
  if (estimatedTokens > modelLimit) {
    duration = Math.max(10, Math.floor(duration * (modelLimit / estimatedTokens)));
    videoDuration.value = duration;
    // Update display
    const durationValue = document.getElementById("durationValue");
    if (durationValue) durationValue.textContent = duration + "s";
  }
  // Template
  const promptTemplate = `Génère un script engageant de ${paragraphNumber.value} paragraphes sur ${subject} en ${scriptLanguage.value}, adapté à une vidéo de ${duration}s.`;
  const youtubeUpload = youtubeToggle.checked;
  const useMusicToggleState = useMusicToggle.checked;
  const useGoogleVision = useGoogleVisionToggle.checked;
  const threads = document.querySelector("#threads").value;
  const zipUrlValue = zipUrl.value;
  const subtitlesPosition = document.querySelector("#subtitlesPosition").value;
  const colorHexCode = document.querySelector("#subtitlesColor").value;


  const url = "http://localhost:8080/api/generate";

  // Construct data to be sent to the server
  const data = {
    videoSubject: subject,
    aiModel: aiModel.value,
    voice: voice.value,
    scriptLanguage: scriptLanguage.value,
    paragraphNumber: parseInt(paragraphNumber.value),
    videoDuration: duration,
    automateYoutubeUpload: youtubeUpload,
    useMusic: useMusicToggleState,
    useGoogleVision: useGoogleVision,
    zipUrl: zipUrlValue,
    threads: threads,
    subtitlesPosition: subtitlesPosition,
    customPrompt: promptTemplate,
    color: colorHexCode,
  };

  // Send the actual request to the server
  fetch(url, {
    method: "POST",
    body: JSON.stringify(data),
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
  })
    .then((response) => response.json())
    .then((data) => {
      console.log(data);
      alert(data.message);
      // Hide cancel button after generation is complete
      generateButton.disabled = false;
      generateButton.classList.remove("hidden");
      cancelButton.classList.add("hidden");
    })
    .catch((error) => {
      if (retryCount < 1) {
        retryCount++;
        generateVideo();
      } else {
        alert("An error occurred after retry. Please try again later.");
        console.log(error);
        // Reset UI
        generateButton.disabled = false;
        generateButton.classList.remove("hidden");
        cancelButton.classList.add("hidden");
      }
    });
};


// Load the data from localStorage on page load
document.addEventListener("DOMContentLoaded", (event) => {
  // Initialize DOM elements
  videoSubject = document.getElementById("videoSubject");
  aiModel = document.getElementById("aiModel");
  voice = document.getElementById("voice");
  scriptLanguage = document.getElementById("scriptLanguage");
  zipUrl = document.getElementById("zipUrl");
  paragraphNumber = document.getElementById("paragraphNumber");
  videoDuration = document.getElementById("videoDuration");
  youtubeToggle = document.getElementById("youtubeUploadToggle");
  useMusicToggle = document.getElementById("useMusicToggle");
  useGoogleVisionToggle = document.getElementById("useGoogleVisionToggle");
  customPrompt = document.getElementById("customPrompt");
  generateButton = document.getElementById("generateButton");
  cancelButton = document.getElementById("cancelButton");
  advancedOptionsToggle = document.getElementById("advancedOptionsToggle");
  const voiceSelect = document.getElementById("voice");
  const storedVoiceValue = localStorage.getItem("voiceValue");

  if (storedVoiceValue) {
    voiceSelect.value = storedVoiceValue;
  }

  // Load toggles from localStorage
  toggles.forEach((id) => {
    const toggle = document.getElementById(id);
    const storedValue = localStorage.getItem(`${id}Value`);
    const storedReuseValue = localStorage.getItem("reuseChoicesToggleValue");

    if (toggle && storedValue !== null && storedReuseValue === "true") {
        toggle.checked = storedValue === "true";
    }
    // Attach change listener to update localStorage
    toggle.addEventListener("change", (event) => {
        localStorage.setItem(`${id}Value`, event.target.checked);
    });
  });

  // Load fields from localStorage
  fields.forEach((id) => {
    const select = document.getElementById(id);
    const storedValue = localStorage.getItem(`${id}Value`);
    const storedReuseValue = localStorage.getItem("reuseChoicesToggleValue");

    if (storedValue && storedReuseValue === "true") {
      select.value = storedValue;
    }
    // Attach change listener to update localStorage
    select.addEventListener("change", (event) => {
      localStorage.setItem(`${id}Value`, event.target.value);
    });
  });

  // Video duration slider handling
  const durationSlider = document.getElementById("videoDuration");
  const durationValue = document.getElementById("durationValue");

  // Update duration value display
  const updateDurationDisplay = () => {
    durationValue.textContent = durationSlider.value + "s";
  };

  // Initialize duration display
  updateDurationDisplay();

  // Update display when slider changes
  durationSlider.addEventListener("input", updateDurationDisplay);

  // Save duration to localStorage
  durationSlider.addEventListener("change", (event) => {
    localStorage.setItem("videoDurationValue", event.target.value);
  });

  // Load duration from localStorage
  const storedDuration = localStorage.getItem("videoDurationValue");
  if (storedDuration) {
    durationSlider.value = storedDuration;
    updateDurationDisplay();
  }

  // Add event listeners after elements are initialized
  generateButton.addEventListener("click", generateVideo);
  cancelButton.addEventListener("click", cancelGeneration);

  videoSubject.addEventListener("keyup", (event) => {
    if (event.key === "Enter") {
      generateVideo();
    }
  });

  // Model change listener
  aiModel.addEventListener("change", updateCostIndicator);

  // Advanced options toggle
  advancedOptionsToggle.addEventListener("click", () => {
    // Change Emoji, from ▼ to ▲ and vice versa
    const emoji = advancedOptionsToggle.textContent;
    advancedOptionsToggle.textContent = emoji.includes("▼")
      ? "Show less Options ▲"
      : "Show Advanced Options ▼";
    const advancedOptions = document.querySelector("#advancedOptions");
    advancedOptions.classList.toggle("hidden");
  });

  // Initialize cost indicator
  if (!localStorage.getItem("aiModelValue")) {
    aiModel.value = "g4f";
  }
  updateCostIndicator();

  // WebSocket for progress and preview
  const socket = new WebSocket('ws://localhost:8080/ws');
  socket.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'progress') {
      const progressBar = document.getElementById('progressBar');
      if (progressBar) progressBar.value = data.percent;
    } else if (data.type === 'preview') {
      alert('Preview Script: ' + data.script);
    }
  };
});

// Save the data to localStorage when the user changes the value
toggles = ["youtubeUploadToggle", "useMusicToggle", "useGoogleVisionToggle", "reuseChoicesToggle"];
fields = ["aiModel", "voice", "scriptLanguage", "paragraphNumber", "videoSubject", "zipUrl", "customPrompt", "threads", "subtitlesPosition", "subtitlesColor"];
