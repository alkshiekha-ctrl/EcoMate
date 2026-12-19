/* EcoMate · Page 3 Home Dashboard · Deliverable A
 * Home and the recycling search are connected. Other destinations open a truthful preview
 * dialog until the team's real Flask routes are provided.
 */
(() => {
  'use strict';

  // Reference values from the supplied wireframe — not live user/account data.
  const demoDashboard = {
    initial: '–',
    greeting: 'Good afternoon!',
    score: 0,
    streakDays: 0
  };

  // Replace null with agreed routes when the group's other pages are ready.
  // Relative URLs work for static hosting; the Flask team can use paths like /food.
  const routePaths = {
    search: "/search.html",
    food: "/food_tracker.html",
    ranks: "leaderboard.html",
    team: "house_team.html",
    profile: "profile.html"
  };

  const destinations = {
    search: { title: 'Which bin?', page: 4, detail: 'The recycling-item search screen' },
    food: { title: 'Food tracker', page: 6, detail: 'The food tracker and expiry-items screen' },
    ranks: { title: 'Leaderboard', page: 8, detail: 'The community rankings screen' },
    team: { title: 'House team', page: 9, detail: 'The house team screen' },
    profile: { title: 'Profile & settings', page: 10, detail: 'The profile and settings screen' }
  };

  const dialog = document.getElementById('destination-dialog');
  const dialogTitle = document.getElementById('dialog-title');
  const dialogDescription = document.getElementById('dialog-description');
  const closeButton = document.getElementById('dialog-close');
  const expiryList = document.getElementById('expiry-list');
  const expiryListStatus = document.getElementById('expiry-list-status');
  const firstReminderCard = expiryList.querySelector('.expiry-card');
  const reminderTemplate = firstReminderCard.cloneNode(true);
  let lastReminderState = null;

  function setText(field, value) {
    const target = document.querySelector(`[data-field="${field}"]`);
    if (target) target.textContent = String(value);
  }

  function renderDashboard(data) {
    if (data.initial != null) setText('initial', data.initial);
    if (data.greeting != null) setText('greeting', data.greeting);
    if (data.score != null) setText('score', Number(data.score).toLocaleString('en-GB'));
    if (data.streakDays != null) setText('streak', `${data.streakDays} ${Number(data.streakDays) === 1 ? 'day' : 'days'}`);
    if (data.reminderTitle != null) setText('reminder-title', data.reminderTitle);
    if (data.reminderDescription != null) setText('reminder-description', data.reminderDescription);
  }

  function updateScrollStatus() {
    const count = expiryList.children.length;
    if (!expiryListStatus) return;
    expiryListStatus.hidden = count < 2;
    const overflowing = expiryList.scrollHeight > expiryList.clientHeight + 1;
    expiryListStatus.textContent = count < 2 ? '' : `${count} expiry reminders${overflowing ? ' · Scroll to see all' : ''}`;
  }

  // Keep the Food Tracker's existing 0–3 day window and reminder preference.
  async function refreshFoodReminder() {
    let title = 'No expiry reminders';
    let description = 'View your food tracker to see saved items.';
    let eligible = [];
    try {
      const foods = (await ecoApi('/api/foods')).filter(f => f.status === 'active');
      if (!Array.isArray(foods)) throw new Error('Invalid saved food data');
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      for (const food of foods) {
        if (!food || food.reminder !== true || typeof food.name !== 'string' || !food.name.trim() || typeof food.expiryDate !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(food.expiryDate)) continue;
        const expiry = new Date(food.expiryDate + 'T00:00:00');
        const daysLeft = Math.round((expiry - today) / 86400000);
        if (daysLeft >= 0 && daysLeft <= 3) eligible.push({ name: food.name, daysLeft });
      }
      eligible.sort((a, b) => a.daysLeft - b.daysLeft);
    } catch (error) {
      eligible = [];
      title = 'Expiry information unavailable';
      description = 'Open the food tracker to check your items.';
      console.warn('EcoMate Home:', error.message);
    }

    // Avoid replacing the cards on focus/pageshow if the food data has not changed.
    const state = JSON.stringify({ eligible, title, description });
    if (state === lastReminderState) return;
    lastReminderState = state;
    const previousScroll = expiryList.scrollTop;
    for (const card of Array.from(expiryList.children).slice(1)) card.remove();
    if (!eligible.length) {
      renderDashboard({ reminderTitle: title, reminderDescription: description });
      firstReminderCard.querySelector('[data-context="reminder"]').hidden = true;
      updateScrollStatus();
      return;
    }
    eligible.forEach((food, index) => {
      const card = index === 0 ? firstReminderCard : reminderTemplate.cloneNode(true);
      const heading = card.querySelector('[data-field="reminder-title"]');
      const when = food.daysLeft === 0 ? 'today' : food.daysLeft === 1 ? 'tomorrow' : `in ${food.daysLeft} days`;
      heading.textContent = `${food.name} expires ${when}`;
      card.querySelector('[data-field="reminder-description"]').textContent = 'Use it before it expires.';
      card.querySelector('[data-context="reminder"]').hidden = false;
      if (index > 0) {
        heading.id = `expiry-item-name-${index + 1}`;
        card.setAttribute('aria-labelledby', heading.id);
        expiryList.appendChild(card);
      }
    });
    expiryList.scrollTop = previousScroll;
    updateScrollStatus();
  }

  function openDestination(name, isReminder) {
    if (name === 'home') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }
    if (!Object.prototype.hasOwnProperty.call(destinations, name)) return;
    const targetUrl = routePaths[name];
    if (typeof targetUrl === 'string' && targetUrl.trim()) {
      window.location.assign(targetUrl);
      return;
    }

    const destination = destinations[name];
    dialogTitle.textContent = destination.title;
    dialogDescription.textContent = isReminder
      ? 'The Food tracker route is not configured.'
      : `${destination.detail} appears on page ${destination.page} of the wireframe. The corresponding screen is not included in the supplied project files. Navigation will be connected when the team supplies the corresponding page and route.`;
    if (typeof dialog.showModal === 'function') dialog.showModal();
    else dialog.setAttribute('open', '');
    closeButton.focus();
  }

  // Delegate navigation so every dynamically rendered reminder works.
  document.addEventListener('click', (event) => {
    const button = event.target.closest('[data-destination]');
    if (button) openDestination(button.dataset.destination, button.dataset.context === 'reminder');
  });

  closeButton.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) dialog.close();
  });

  // Lightweight integration points; no API calls or database assumed in Draft 1.
  // Example from a Flask-backed page: window.EcoMateHome.updateDashboard(apiData)
  window.EcoMateHome = Object.freeze({
    updateDashboard(data) {
      if (!data || typeof data !== 'object') throw new TypeError('Dashboard data must be an object.');
      renderDashboard(data);
      if (data.reminderTitle != null || data.reminderDescription != null) lastReminderState = null;
    },
    configureRoutes(routes) {
      if (!routes || typeof routes !== 'object') throw new TypeError('Routes must be an object.');
      for (const [key, value] of Object.entries(routes)) {
        if (Object.prototype.hasOwnProperty.call(routePaths, key) && (value === null || typeof value === 'string')) {
          routePaths[key] = value;
        }
      }
    }
  });

  renderDashboard(demoDashboard);
  ecoApi("/api/me").then(user=>renderDashboard({initial:user.email[0].toUpperCase(),score:user.points})).catch(()=>{});
  setText("streak", "Not tracked");
  refreshFoodReminder();
  window.addEventListener('pageshow', refreshFoodReminder);
  window.addEventListener('resize', updateScrollStatus);
  window.addEventListener('focus', refreshFoodReminder);
  window.addEventListener('storage', event => {
    if (event.key === 'ecoFoods' || event.key === null) refreshFoodReminder();
  });
})();
