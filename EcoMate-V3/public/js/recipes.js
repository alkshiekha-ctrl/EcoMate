(async()=>{
const API_URL = "";

const countText = document.getElementById("expiringCount");
const expiringList = document.getElementById("expiringList");
const recipeButton = document.getElementById("getRecipe");
const recipeMessage = document.getElementById("recipeMessage");
const recipeBox = document.getElementById("recipeBox");

function getFoods() {
    try {
        return JSON.parse(localStorage.getItem("ecoFoods") || "[]");
    } catch (error) {
        return [];
    }
}

function hoursLeft(expiryDate) {
    const endOfDay = new Date(expiryDate + "T00:00:00");
    endOfDay.setDate(endOfDay.getDate() + 1);
    return (endOfDay - new Date()) / 3600000;
}

const expiring = (await ecoApi("/api/foods")).filter(f=>f.status==="active").filter(function (food) {
    if (!food || !food.name || !food.expiryDate) return false;
    const hours = hoursLeft(food.expiryDate);
    return hours > 0 && hours <= 48;
}).sort(function (a, b) {
    return a.expiryDate.localeCompare(b.expiryDate);
});

countText.textContent = expiring.length + (expiring.length === 1 ? " item" : " items") + " expiring within 48 hours";

if (expiring.length === 0) {
    expiringList.textContent = "Nothing in your food tracker expires in the next 48 hours.";
} else {
    expiring.forEach(function (food) {
        const line = document.createElement("p");
        const hours = hoursLeft(food.expiryDate);
        line.className = "soon";
        line.textContent = food.name + " - " + (hours <= 24 ? "use by today" : "use by tomorrow");
        expiringList.appendChild(line);
    });
}

recipeButton.addEventListener("click", async function () {
    recipeMessage.textContent = "";
    recipeBox.hidden = true;

    if (expiring.length === 0) {
        recipeMessage.textContent = "Nothing is expiring in the next 48 hours, so there's nothing urgent to use up.";
        return;
    }

    recipeButton.disabled = true;
    recipeButton.textContent = "Making your recipe...";

    try {
        const response = await fetch(API_URL + "/recipes", {
            method: "POST",
            headers: { "Content-Type": "application/json", "Authorization": "Bearer " + localStorage.getItem("ecoToken") },
            body: JSON.stringify({
                foods: expiring.map(function (food) {
                    return { name: food.name, expiryDate: food.expiryDate };
                })
            })
        });
        const data = await response.json();

        if (!response.ok) {
            recipeMessage.textContent = data.error || "Could not get a recipe. Please try again.";
        } else if (data.recipe) {
            recipeBox.textContent = data.recipe;
            recipeBox.hidden = false;
        } else {
            recipeMessage.textContent = data.message;
        }
    } catch (error) {
        recipeMessage.textContent = "Could not reach the server. Is Flask running?";
    } finally {
        recipeButton.disabled = false;
        recipeButton.textContent = "Get recipe from expiring food";
    }
});

})().catch(e=>document.getElementById("recipeMessage").textContent=e.message);