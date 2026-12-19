const form = document.getElementById("register-form");
const message = document.getElementById("message");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  message.textContent = "";

  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;

  try {
    const response = await fetch("/signup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await response.json();

    if (response.ok) {
      localStorage.setItem("ecoToken", data.token);
      window.location.href = "index.html";
    } else {
      message.textContent = data.error || "Something went wrong";
    }
  } catch (error) {
    message.textContent = "Could not reach the server. Is Flask running?";
  }
});
