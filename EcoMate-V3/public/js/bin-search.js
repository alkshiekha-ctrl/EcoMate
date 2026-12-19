/* Which Bin? — only the six item names present in the supplied HTML.
 * General UK guidance, not a council-specific bin allocation. See README.
 */
(() => {
    'use strict';
    const byId = (id) => document.getElementById(id);
    const normalize = (value) => value.trim().replace(/\s+/g, ' ').toLowerCase();
    const records = new Map([
        ['plastic bottle', ['Plastic bottle', 'RECYCLING', 'Use your recycling collection if plastic bottles are accepted.', 'Plastic bottles are commonly collected for recycling.', 'Empty and rinse the bottle.']],
        ['food scraps', ['Food scraps', 'FOOD WASTE', 'Use a food waste collection if available locally.', 'Separately collected food waste can be recycled into useful products.', 'Keep food waste separate from dry recycling.']],
        ['cardboard', ['Cardboard', 'RECYCLING', 'Use your paper and cardboard recycling collection if accepted.', 'Clean cardboard can be processed into new paper products.', 'Flatten boxes and remove food or other residue.']],
        ['glass jar', ['Glass jar', 'GLASS RECYCLING', 'Use your local glass recycling collection or bottle bank.', 'Glass jars can be recycled into new glass products.', 'Empty and rinse the jar.']],
        ['pizza box', ['Pizza box', 'RECYCLING — CHECK LOCALLY', 'Recycle the box if accepted locally and not heavily contaminated.', 'Cardboard can be recycled, but excess grease and food can contaminate recycling.', 'Remove leftover food and check local guidance for greasy boxes.']],
        ['banana peel', ['Banana peel', 'FOOD WASTE', 'Use your local food waste collection if available.', 'Fruit peelings can be recycled as food waste.', 'Banana peel can also be composted at home.']]
    ]);

    const searchForm = byId('binSearchForm');
    const itemInput = byId('itemName');
    if (searchForm && itemInput) {
        function search(value) {
            const item = value.trim();
            if (!item || item.length > 100) {
                itemInput.setCustomValidity('Enter an item name of 1 to 100 characters.');
                itemInput.reportValidity();
                return;
            }
            window.location.assign('bin_result.html?' + new URLSearchParams({ item }));
        }
        itemInput.addEventListener('input', () => itemInput.setCustomValidity(''));
        searchForm.addEventListener('submit', (event) => {
            event.preventDefault();
            search(itemInput.value);
        });
        document.querySelectorAll('[data-search-item]').forEach((button) => {
            button.addEventListener('click', () => search(button.dataset.searchItem));
        });
    }

    if (byId('binResult')) {
        const item = (new URLSearchParams(window.location.search).get('item') || '').trim();
        const valid = item.length > 0 && item.length <= 100;
        const result = valid && records.get(normalize(item));
        const fields = result || (valid ? [item, 'ITEM NOT LISTED', 'No recycling guidance is available for this item.', 'There is no matching item in the current list.', 'Check your local council’s rules or suggest the item below.'] : ['No item selected', 'SEARCH RESULT', 'Search for an item to view recycling guidance.', 'No valid item name was provided.', 'Use Search another item to return to the search page.']);
        ['resultItem', 'binCategory', 'binInstruction', 'binReason', 'binTip'].forEach((id, index) => {
            byId(id).textContent = fields[index];
        });
    }

    const suggestButton = byId('suggestItemBtn');
    const suggestForm = byId('suggestItemForm');
    if (suggestButton && suggestForm) {
        const nameInput = byId('suggestName');
        const feedback = byId('suggestFeedback');
        const submit = suggestForm.querySelector('button[type="submit"]');
        suggestButton.addEventListener('click', () => {
            suggestForm.hidden = !suggestForm.hidden;
            suggestButton.setAttribute('aria-expanded', String(!suggestForm.hidden));
            if (!suggestForm.hidden) nameInput.focus();
        });
        nameInput.addEventListener('input', () => nameInput.setCustomValidity(''));
        suggestForm.addEventListener('submit', async (event) => {
            event.preventDefault();
            const name = nameInput.value.trim();
            if (!name || name.length > 100) {
                nameInput.setCustomValidity('Enter an item name of 1 to 100 characters.');
                nameInput.reportValidity();
                return;
            }
            submit.disabled = true;
            feedback.textContent = '';
            try {
                const response = await fetch('/api/suggestions', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer '+localStorage.getItem('ecoToken')},
                    body: JSON.stringify({name})
                });
                if (!response.ok) throw new Error('Suggestion not saved');
                const body = await response.json();
                if (response.status !== 201) throw new Error('Unexpected response');
                feedback.textContent = body.message;
                suggestForm.reset();
            } catch (error) {
                feedback.textContent = 'Unable to save suggestion. Please try again.';
            } finally {
                submit.disabled = false;
            }
        });
    }
})();
