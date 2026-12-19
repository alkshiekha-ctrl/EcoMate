const API_URL = "";
const token = localStorage.getItem("ecoToken");
const message = document.getElementById("teamMessage");

async function callApi(path, method, body) {
    const response = await fetch(API_URL + path, {
        method: method,
        headers: {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + token
        },
        body: body ? JSON.stringify(body) : undefined
    });
    const data = await response.json();
    if (response.status === 401) {
        localStorage.removeItem("ecoToken");
        window.location.href = "login.html";
    }
    return { ok: response.ok, data: data };
}

async function loadTeam() {
    message.textContent = "";
    try {
        const result = await callApi("/team", "GET");
        if (!result.ok) {
            message.textContent = result.data.error || "Could not load your team.";
            return;
        }
        const team = result.data;

        document.getElementById("inTeam").hidden = !team.in_team;
        document.getElementById("noTeam").hidden = team.in_team;
        if (!team.in_team) return;

        document.getElementById("teamName").textContent = team.name;
        document.getElementById("teamTotal").textContent = team.total + " total points";
        document.getElementById("teamCode").textContent = team.code;

        const list = document.getElementById("memberList");
        list.innerHTML = "";
        team.members.forEach(function (member) {
            const row = document.createElement("div");
            const name = document.createElement("span");
            const points = document.createElement("span");
            row.className = "member";
            name.textContent = member.name;
            points.textContent = member.points + " pts";
            row.appendChild(name);
            row.appendChild(points);
            list.appendChild(row);
        });
    } catch (error) {
        message.textContent = "Could not reach the server. Is Flask running?";
    }
}

if (!token) {
    window.location.href = "login.html";
} else {
    loadTeam();
}

document.getElementById("createForm").addEventListener("submit", async function (event) {
    event.preventDefault();
    const result = await callApi("/team/create", "POST", { name: document.getElementById("teamNameInput").value });
    if (!result.ok) message.textContent = result.data.error;
    else loadTeam();
});

document.getElementById("joinForm").addEventListener("submit", async function (event) {
    event.preventDefault();
    const result = await callApi("/team/join", "POST", { code: document.getElementById("joinCode").value });
    if (!result.ok) message.textContent = result.data.error;
    else loadTeam();
});

document.getElementById("leaveTeam").addEventListener("click", async function () {
    const result = await callApi("/team/leave", "POST");
    if (!result.ok) message.textContent = result.data.error;
    else loadTeam();
});
