
// ==========================================
// 1. GET HTML ELEMENTS
// ==========================================

const chatArea = document.getElementById("chatArea");
const messagesEl = document.getElementById("messages");
const welcomeEl = document.getElementById("welcome");

const form = document.getElementById("chatForm");
const input = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");

const historyList = document.getElementById("historyList");
const thinkingIndicator = document.getElementById("thinkingIndicator");


// ==========================================
// 2. CHAT STORAGE
// ==========================================

const STORAGE_KEY = "plantCareConversations_v1";

function loadConversations() {
    try {
        const saved = JSON.parse(
            localStorage.getItem(STORAGE_KEY) || "[]"
        );

        return Array.isArray(saved) ? saved : [];
    } catch {
        return [];
    }
}

let conversations = loadConversations();
let activeId = null;

function saveConversations() {
    localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(conversations)
    );
}

function createConversation() {
    const conversation = {
        id: String(Date.now()),
        title: "New conversation",
        messages: []
    };

    conversations.unshift(conversation);
    activeId = conversation.id;

    saveConversations();

    return conversation;
}

function activeConversation() {
    return conversations.find(
        item => item.id === activeId
    );
}


// ==========================================
// 3. TIMESTAMP
// ==========================================

function formatTimestamp(timestamp) {
    if (!timestamp) return "";

    const date = new Date(timestamp);

    if (Number.isNaN(date.getTime())) return "";

    return date.toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit"
    });
}


// ==========================================
// 4. DISPLAY CHAT HISTORY
// ==========================================

function renderHistory() {
    historyList.innerHTML = "";

    conversations.forEach(conversation => {
        const button = document.createElement("button");

        button.className =
            "history-item" +
            (
                conversation.id === activeId
                    ? " active"
                    : ""
            );

        button.textContent =
            conversation.title || "New conversation";

        button.title = button.textContent;

        button.addEventListener("click", () => {
            activeId = conversation.id;

            renderChat();
            renderHistory();

            document
                .getElementById("sidebar")
                .classList.remove("open");
        });

        historyList.appendChild(button);
    });
}


// ==========================================
// 5. AUTO SCROLL
// ==========================================

function scrollToBottom() {
    requestAnimationFrame(() => {
        chatArea.scrollTo({
            top: chatArea.scrollHeight,
            behavior: "smooth"
        });
    });
}


// ==========================================
// 6. DISPLAY CHAT MESSAGES
// ==========================================

function addMessage(
    role,
    content,
    sources = [],
    timestamp = null
) {
    const row = document.createElement("div");

    row.className = `message ${role}`;

    const avatar = document.createElement("div");

    avatar.className = "avatar";
    avatar.textContent =
        role === "user" ? "🙂" : "🌱";

    const contentWrap = document.createElement("div");

    contentWrap.className = "bubble";
    contentWrap.textContent = content;

    // Display retrieved source categories.
    if (role === "bot" && sources.length > 0) {
        const note = document.createElement("div");

        note.className = "source-note";

        const categories = [
            ...new Set(
                sources.map(source => source.category)
            )
        ];

        note.textContent =
            "Related topics: " + categories.join(", ");

        contentWrap.appendChild(note);
    }

    // Message timestamp.
    const time = document.createElement("span");

    time.className = "message-time";
    time.textContent = formatTimestamp(timestamp);

    if (time.textContent) {
        contentWrap.appendChild(time);
    }

    row.appendChild(avatar);
    row.appendChild(contentWrap);

    messagesEl.appendChild(row);

    scrollToBottom();
}


// ==========================================
// 7. RENDER SELECTED CONVERSATION
// ==========================================

function renderChat() {
    const conversation = activeConversation();

    messagesEl.innerHTML = "";

    const hasMessages =
        conversation &&
        conversation.messages.length > 0;

    welcomeEl.style.display =
        hasMessages ? "none" : "block";

    if (conversation) {
        conversation.messages.forEach(message => {
            addMessage(
                message.role,
                message.content,
                message.sources || [],
                message.timestamp || null
            );
        });
    }

    scrollToBottom();
}


// ==========================================
// 8. LOADING STATE
// ==========================================

function setLoading(loading) {
    sendBtn.disabled = loading;
    input.disabled = loading;

    sendBtn.textContent =
        loading ? "…" : "➤";

    if (thinkingIndicator) {
        thinkingIndicator.hidden = !loading;
    }

    if (loading) {
        scrollToBottom();
    }
}


// ==========================================
// 9. SEND MESSAGE TO FLASK
// ==========================================

async function sendMessage(text) {
    const conversation = activeConversation();

    if (!conversation || !text.trim()) {
        return;
    }

    const userMessage = {
        role: "user",
        content: text.trim(),
        timestamp: new Date().toISOString()
    };

    conversation.messages.push(userMessage);

    // Use the first user message as the chat title.
    if (conversation.title === "New conversation") {
        conversation.title =
            text.trim().slice(0, 34);
    }

    welcomeEl.style.display = "none";

    addMessage(
        "user",
        userMessage.content,
        [],
        userMessage.timestamp
    );

    renderHistory();
    saveConversations();

    // Send previous messages as conversation context.
    const history = conversation.messages
        .slice(0, -1)
        .slice(-6)
        .map(message => ({
            role:
                message.role === "bot"
                    ? "assistant"
                    : "user",

            content: message.content
        }));

    setLoading(true);

    try {
        const response = await fetch("/api/chat", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                message: text.trim(),
                history: history
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.error || "Unable to get a response."
            );
        }

        const botMessage = {
            role: "bot",
            content: data.answer,
            sources: data.sources || [],
            timestamp: new Date().toISOString()
        };

        conversation.messages.push(botMessage);

        addMessage(
            "bot",
            botMessage.content,
            botMessage.sources,
            botMessage.timestamp
        );

        saveConversations();

    } catch (error) {
        const errorText =
            "Connection issue: " + error.message;

        const errorMessage = {
            role: "bot",
            content: errorText,
            sources: [],
            timestamp: new Date().toISOString()
        };

        conversation.messages.push(errorMessage);

        addMessage(
            "bot",
            errorMessage.content,
            [],
            errorMessage.timestamp
        );

        saveConversations();

    } finally {
        setLoading(false);
        input.focus();
        scrollToBottom();
    }
}


// ==========================================
// 10. MESSAGE FORM
// ==========================================

form.addEventListener("submit", event => {
    event.preventDefault();

    const text = input.value.trim();

    if (!text || sendBtn.disabled) {
        return;
    }

    input.value = "";
    input.style.height = "auto";

    sendMessage(text);
});


// ==========================================
// 11. ENTER TO SEND
// ==========================================

input.addEventListener("keydown", event => {
    if (
        event.key === "Enter" &&
        !event.shiftKey &&
        !event.isComposing
    ) {
        event.preventDefault();
        form.requestSubmit();
    }
});


// ==========================================
// 12. AUTO-RESIZE TEXTAREA
// ==========================================

input.addEventListener("input", () => {
    input.style.height = "auto";

    input.style.height =
        Math.min(input.scrollHeight, 120) + "px";
});


// ==========================================
// 13. SUGGESTED QUESTIONS
// ==========================================

document.querySelectorAll(".suggestion").forEach(button => {
    button.addEventListener("click", () => {
        if (!sendBtn.disabled) {
            sendMessage(button.textContent);
        }
    });
});


// ==========================================
// 14. CREATE NEW CHAT
// ==========================================

document
    .getElementById("newChatBtn")
    .addEventListener("click", () => {
        if (sendBtn.disabled) return;

        createConversation();

        renderChat();
        renderHistory();

        input.focus();
    });


// ==========================================
// 15. CLEAR CURRENT CHAT
// ==========================================

document
    .getElementById("clearChatBtn")
    .addEventListener("click", () => {
        if (sendBtn.disabled) return;

        const conversation = activeConversation();

        if (!conversation) {
            return;
        }

        conversation.messages = [];
        conversation.title = "New conversation";

        saveConversations();

        renderChat();
        renderHistory();
    });


// ==========================================
// 16. MOBILE SIDEBAR
// ==========================================

document
    .getElementById("mobileMenuBtn")
    .addEventListener("click", () => {
        document
            .getElementById("sidebar")
            .classList.toggle("open");
    });


// ==========================================
// 17. CHECK BACKEND STATUS
// ==========================================

async function checkStatus() {
    const dot = document.getElementById("statusDot");
    const label = document.getElementById("statusText");

    try {
        const response = await fetch("/api/status");
        const data = await response.json();

        if (data.ready) {
            dot.className = "status-dot online";

            label.textContent =
                `Online · ${data.record_count} records`;
        } else {
            dot.className = "status-dot offline";
            label.textContent =
                "Knowledge base unavailable";
        }

    } catch {
        dot.className = "status-dot offline";
        label.textContent = "Server unavailable";
    }
}


// ==========================================
// 18. INITIALISE CHATBOT
// ==========================================

if (conversations.length > 0) {
    activeId = conversations[0].id;
} else {
    createConversation();
}

renderChat();
renderHistory();
checkStatus();
