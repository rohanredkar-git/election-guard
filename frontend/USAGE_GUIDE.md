# ElectionGuard Frontend Usage Guide

## 1. Login / Register

<img width="980" height="916" alt="image" src="https://github.com/user-attachments/assets/c631d42d-1887-4364-92d3-7f0622a77fff" />

Navigate to the app. If you are not logged in, you will be redirected to the login page automatically.

**Logging in**
1. Select the **Login** tab (active by default).
2. Enter your **Username** and **Password**.
3. Click **Login**. On success you are taken to the dashboard.

**Creating an account**
1. Click **Register** (or the "Switch to Register" link at the bottom).
2. Enter a **Username** and **Password**.
3. Click **Create account**. On success you are taken to the dashboard.

> If credentials are invalid, an error message appears below the form. Switch between modes at any time using the link at the bottom — switching clears any existing error.

---

## 2. Dashboard

<img width="2582" height="1566" alt="image" src="https://github.com/user-attachments/assets/ac20ad85-3bc7-44f8-bfad-9aec37bce28c" />

The dashboard is the main hub for browsing articles.

### Searching

- The **search bar** is in the top navigation bar.
- Type keywords and press **Enter** to search article headlines and content.
- Press **Escape** to clear the search.

### Filtering

The left sidebar contains three independent filters. Changes take effect only after clicking **Apply Filter**.

| Filter | How it works |
|---|---|
| **Country** | Check one or more countries. Check **All** to clear country filtering. |
| **News Provider** | Check one or more providers. Each provider shows its average bias score in parentheses — scores are colour-coded red when high. |
| **Bias Score Range** | Enter a numeric min and/or max (0–100). The fields prevent the min from exceeding the max and vice versa. |

Click **Apply Filter** to fetch results with the selected filters applied. The page resets to page 1 on each new filter application.

### Sorting

Use the **Sort** dropdown (top-right area) to order results:

- **Newest** — most recently published first
- **Oldest** — oldest first
- **Highest Score** — highest bias score first
- **Lowest Score** — lowest bias score first

### Bookmarking

- Each article card has a **bookmark icon**.
- Click it to save the article to your personal collection. The icon fills with colour when bookmarked.
- Click again to remove the bookmark.
- Your bookmarks are loaded automatically each time you visit the dashboard.

### Pagination

- Use the **Previous** / **Next** buttons or click a page number directly.
- The paginator shows the first page, last page, and up to two pages either side of the current page, with ellipsis (…) where pages are skipped.

> Filters, search query, sort order, and the current page all persist when you navigate into an article and return to the dashboard.

---

## 3. Article Page

<img width="1768" height="1412" alt="image" src="https://github.com/user-attachments/assets/8d6717f6-e5c6-4aef-b4bf-e8d47f3545fe" />

Click any article card on the dashboard to open its detail page.

At the top of the page you will find the article headline, publication date, news provider, and a **bias score badge** (0–100, colour-coded from green to red).

There are three action buttons beneath the headline:

---

### Show Justification

<img width="1352" height="1452" alt="image" src="https://github.com/user-attachments/assets/3c94c114-4912-46c8-93ca-1888f9d4db87" />

Toggles sentence-level highlighting directly inside the article body.

When active, sentences are highlighted in four colours:

| Colour | Meaning |
|---|---|
| Green | Overtly positive sentiment (top 2 sentences) |
| Red | Overtly negative sentiment (top 2 sentences) |
| Orange | High-emotion language (top 2 sentences per detected emotion) |
| Blue | Named entity references — sources cited in the article |

A colour legend appears below the headline while justification is active. Click **Hide Justification** to return to the plain article text.

---

### Show Breakdown

<img width="1360" height="1400" alt="image" src="https://github.com/user-attachments/assets/634f127e-a0d3-4d5a-b00f-c6ae755079e0" />

Replaces the article body with a detailed score breakdown panel.

The panel is divided into five sections:

1. **Score Breakdown** — four weighted dimensions contributing to the overall bias score:
   - Source Integrity (40%)
   - Non-Neutral Sentiment (30%)
   - Intent Clarity (20%)
   - Emotional Tone (10%)

   Each dimension is shown as a labelled progress bar with a numeric score.

2. **Top 3 Non-Neutral Emotions** — the strongest emotional signals detected and their individual scores.

3. **Use of Information** — topics identified in the article and how they score.

4. **Sources** — named entities (people, organisations, places) extracted from the article.

5. **Linguistic Markers** — specific flagged words or phrases, grouped by category.

Click **Hide Breakdown** to return to the article body.

---

### Continue to Article

Opens the **original source URL** in a new browser tab so you can read the article on the publisher's website.

---

### Bookmarking from the Article Page

The article page also has a **bookmark button**. It behaves identically to the one on the dashboard card, click to save or unsave the article.

## 4. Saved Articles Page

<img width="1896" height="1076" alt="image" src="https://github.com/user-attachments/assets/c496dbc1-299c-40b8-b904-df9139228e77" />

This displays a list of your bookmarked articles, so that you can easily refer back to. 

On this page you can click on a saved article card which would bring you to the article page. You can also navigate back to your saved articles.

Additionally, you can also unbookmark articles that you are no longer want to have in your saved articles. This change however will not immediately take effect until after you have either navigated away from the page or upon refresh.
