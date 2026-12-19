// Food Tracker — retained for the team's existing food pages.
// The recycling screens load bin-search.js instead.
(() => {
    'use strict';
    const foodForm = document.getElementById('foodForm');
    const foodList = document.getElementById('savedFoodList');
    const expiryCount = document.getElementById('expiryCount');
    if (!foodForm && !foodList && !expiryCount) return;

    function readArray(key) {
        const records = JSON.parse(localStorage.getItem(key) || '[]');
        if (!Array.isArray(records) || records.some(record => !record || typeof record !== 'object' || Array.isArray(record))) {
            throw new Error('Invalid saved food data');
        }
        return records;
    }
    function getFoods() { return readArray('ecoFoods'); }
    function saveFoods(foods) { localStorage.setItem('ecoFoods', JSON.stringify(foods)); }
    function reportError(error) {
        console.warn('EcoMate Food Tracker:', error.message);
    }
    function sameRecord(a, b) { return JSON.stringify(a) === JSON.stringify(b); }

    if (foodForm) {
        const fieldIds = ['foodName', 'category', 'quantity', 'expiryDate', 'reminder'];
        const fields = fieldIds.map(id => document.getElementById(id));
        const [name, category, quantity, expiryDate, reminder] = fields;
        if (fields.every(Boolean)) {
            const edit = new URLSearchParams(window.location.search).get('edit');
            const index = edit !== null && /^(0|[1-9]\d*)$/.test(edit) ? Number(edit) : -1;
            let original;
            try {
                if (edit !== null) {
                    original = Number.isSafeInteger(index) && index >= 0 ? getFoods()[index] : undefined;
                    if (!original) throw new Error('Invalid food edit index');
                    name.value = original.name;
                    category.value = original.category;
                    quantity.value = original.quantity;
                    expiryDate.value = original.expiryDate;
                    reminder.checked = Boolean(original.reminder);
                    const heading = document.querySelector('h1');
                    const button = foodForm.querySelector('button[type="submit"]');
                    if (heading) heading.textContent = 'Edit food item';
                    if (button) button.textContent = 'Save changes';
                }
            } catch (error) { reportError(error); }

            foodForm.addEventListener('submit', function (event) {
                event.preventDefault();
                const food = { name: name.value.trim(), category: category.value, quantity: quantity.value, expiryDate: expiryDate.value, reminder: reminder.checked };
                if (!food.name) {
                    name.setCustomValidity('Enter a food name.');
                    name.reportValidity();
                    return;
                }
                try {
                    const foods = getFoods();
                    if (edit !== null) {
                        if (!original || !sameRecord(foods[index], original)) throw new Error('Food item has changed or is unavailable');
                        foods[index] = food;
                    } else {
                        foods.push(food);
                    }
                    saveFoods(foods);
                    window.location.href = 'food_tracker.html';
                } catch (error) {
                    reportError(error);
                    window.alert('Unable to save food. Please check the item or reopen the page.');
                }
            });
            name.addEventListener('input', () => name.setCustomValidity(''));
        }
    }

    if (foodList) {
        try {
            const foods = getFoods();
            foods.forEach(function (food, index) {
                const card = document.createElement('div');
                const name = document.createElement('h3');
                const details = document.createElement('p');
                const editButton = document.createElement('button');
                const usedButton = document.createElement('button');
                name.textContent = food.name;
                details.textContent = 'Expires: ' + food.expiryDate + ' | Quantity: ' + food.quantity;
                editButton.textContent = 'Edit';
                editButton.type = 'button';
                editButton.addEventListener('click', function () {
                    try {
                        if (!sameRecord(getFoods()[index], food)) throw new Error('Food item has changed');
                        window.location.href = 'add_food.html?edit=' + index;
                    } catch (error) {
                        reportError(error);
                        window.alert('Food item is unavailable. Please reopen the page.');
                    }
                });
                usedButton.textContent = 'Mark used';
                usedButton.type = 'button';
                usedButton.addEventListener('click', function () {
                    try {
                        const current = getFoods();
                        if (!sameRecord(current[index], food)) throw new Error('Food item has changed');
                        const previousHistory = localStorage.getItem('ecoUsedFoods');
                        const history = readArray('ecoUsedFoods');
                        history.push(current.splice(index, 1)[0]);
                        localStorage.setItem('ecoUsedFoods', JSON.stringify(history));
                        try { saveFoods(current); }
                        catch (error) {
                            if (previousHistory === null) localStorage.removeItem('ecoUsedFoods');
                            else localStorage.setItem('ecoUsedFoods', previousHistory);
                            throw error;
                        }
                        window.location.reload();
                    } catch (error) {
                        reportError(error);
                        window.alert('Unable to mark food as used. Please reopen the page.');
                    }
                });
                card.append(name, details, editButton, usedButton);
                foodList.appendChild(card);
            });
        } catch (error) { reportError(error); }
    }

    if (expiryCount) {
        try {
            const today = new Date();
            today.setHours(0, 0, 0, 0);
            const soon = getFoods().filter(function (food) {
                const expiry = new Date(food.expiryDate + 'T00:00:00');
                const daysLeft = Math.round((expiry - today) / 86400000);
                return daysLeft >= 0 && daysLeft <= 3;
            });
            expiryCount.textContent = soon.length + ' items expiring soon';
        } catch (error) {
            reportError(error);
            expiryCount.textContent = 'Expiry information unavailable';
        }
    }
})();
