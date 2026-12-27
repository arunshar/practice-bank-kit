// Browser side of the practice app. This file is broken on purpose.

function newRequestId() {
  return Date.now().toString(36) + "-" + Math.random().toString(36).slice(2);
}

// post(path, body) resolves to {status, reply}, or rejects when the network fails.
// form is {from, to, amount}. The function tries again when the outcome is unknown.
async function sendTransfer(post, form, attempts = 3) {
  for (let attempt = 1; attempt <= attempts; attempt++) {
    const body = { ...form, request_id: newRequestId() };
    try {
      const answer = await post("/transfers", body);
      if (answer.status < 500) return answer;
    } catch (error) {
      console.warn("attempt", attempt, "failed:", error.message);
    }
  }
  throw new Error("the server did not answer");
}

if (typeof module !== "undefined") module.exports = { sendTransfer };
