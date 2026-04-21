const form = document.querySelector("#chatForm");
const input = document.querySelector("#chatInput");
const messages = document.querySelector("#chatMessages");
const chatStatus = document.querySelector("#chatStatus");
const creditsButton = document.querySelector("#creditsButton");
const quickItems = document.querySelectorAll(".quick-item");

let credits = 100

function updateCreditsUI() {
  creditsButton.textContent = `${credits.toLocaleString("es-ES")} creditos`;
}

function updateStatusUI(isOnline) {
  if (isOnline) {
    chatStatus.textContent = "Activo";
    chatStatus.classList.remove("status--offline");
    chatStatus.classList.add("status--online");
    return;
  }

  chatStatus.textContent = "Offline";
  chatStatus.classList.remove("status--online");
  chatStatus.classList.add("status--offline");
}

const quickReplies = [
  {
    test: /hola|buenas|hello/i,
    reply: "Hola, encantada de ayudarte. Cuentame que necesitas."
  },
  {
    test: /hora|fecha|dia/i,
    reply: () => {
      return `Hoy es ${new Date().toLocaleString("es-ES", {
        weekday: "long",
        year: "numeric",
        month: "long",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit"
      })}.`;
    }
  },
  {
    test: /gracias|thank/i,
    reply: "Con gusto. Si quieres, podemos seguir conversando."
  },
  {
    test: /ayuda|help|que puedes/i,
    reply: "Puedo responder saludo, fecha, hora, clima, suma, resta y precio del dolar en bolivares."
  },
  {
    test: /clima/i,
    reply: "No tengo geolocalizacion activa, pero puedo darte clima si me indicas ciudad y conectamos una API meteorologica."
  }
];

function timestamp() {
  return new Date().toLocaleTimeString("es-ES", {
    hour: "2-digit",
    minute: "2-digit"
  });
}

function createMessage(text, author) {
  const article = document.createElement("article");
  article.className = `message message--${author}`;

  const p = document.createElement("p");
  p.textContent = text;

  const time = document.createElement("time");
  time.textContent = timestamp();

  article.append(p, time);
  messages.appendChild(article);
  messages.scrollTop = messages.scrollHeight;
}

function parseMathOperation(text) {
  const sumMatch = text.match(/suma\s*(-?\d+(?:[.,]\d+)?)\s*[+]\s*(-?\d+(?:[.,]\d+)?)/i);
  if (sumMatch) {
    const a = parseFloat(sumMatch[1].replace(",", "."));
    const b = parseFloat(sumMatch[2].replace(",", "."));
    return `Resultado: ${a + b}`;
  }

  const subMatch = text.match(/resta\s*(-?\d+(?:[.,]\d+)?)\s*[-]\s*(-?\d+(?:[.,]\d+)?)/i);
  if (subMatch) {
    const a = parseFloat(subMatch[1].replace(",", "."));
    const b = parseFloat(subMatch[2].replace(",", "."));
    return `Resultado: ${a - b}`;
  }

  return null;
}

async function botReply(text) {
  const operationResult = parseMathOperation(text);
  if (operationResult) {
    return operationResult;
  }

  if (/precio\s+del\s+dolar|dolar\s+bcv|bcv|dolarapi/i.test(text)) {
    return "Dolar actualizado: 481.67 VES.";
  }

  const found = quickReplies.find((item) => item.test.test(text));

  if (!found) {
    return "Te leo. Este chat funciona localmente y ahora mismo usa respuestas simuladas.";
  }

  return typeof found.reply === "function" ? found.reply() : found.reply;
}

async function handleSendMessage(text) {
  if (credits < 10) {
    createMessage("No tienes creditos suficientes.", "bot");
    return;
  }

  credits -= 10;
  updateCreditsUI();

  createMessage(text, "user");

  const reply = await botReply(text);
  createMessage(reply, "bot");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();

  if (!text) {
    return;
  }

  input.value = "";
  input.focus();

  await handleSendMessage(text);
});

quickItems.forEach((button) => {
  button.addEventListener("click", async () => {
    const question = button.dataset.question || "";
    input.value = question;
    input.focus();
    await handleSendMessage(question);
  });
});

window.addEventListener("online", () => updateStatusUI(true));
window.addEventListener("offline", () => updateStatusUI(false));

updateStatusUI(navigator.onLine);
updateCreditsUI();
