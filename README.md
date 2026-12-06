# Connectly: Full Stack Social Media Platform

A full stack, Instagram-style social media web app built with **Django**, **HTML**, **CSS** and **JavaScript** as part of the **CodeAlpha Full Stack Development Internship (Task 2: Social Media Platform)**.

## Features

**Accounts and profiles**
- Sign up, log in and log out
- Profile with photo and bio, followers and following lists
- Public or private account, with follow requests (confirm or delete)
- Block, unblock and mute people
- Change password and delete account

- `@mention` suggestions while typing, an Insights page with 7-day charts, suggested people, recent searches
- Installable as an app (PWA) with a custom icon

**Posts**
- Photo posts with an optional caption, edit and delete
- Likes (with a "who liked" list), comments, save posts
- Double-tap to like, `#hashtags` and `@mentions` that link to search and profiles
- Search for people and hashtags, and an Explore grid

**Stories and Reels**
- Camera page with live filters, tap for photo and hold for video
- Stories that disappear after 24 hours, with a viewers list and a story archive
- Vertical reels with like, comment, repost, save, share and delete
- "Reels watched today" counter

**Messaging and notifications**
- Direct messages with reply, heart reactions, unsend, "seen" and typing indicator
- Share posts and reels in chat
- Notifications for likes, comments, follows, follow requests and accepted requests

**Design**
- Cute pastel theme with custom cat and bunny mascots
- Dark mode
- Responsive layout with an Instagram-style bottom navigation bar

## Tech stack

| Layer | Technology |
|-------|------------|
| Backend | Python, Django |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |

## Run it locally

```bash
git clone https://github.com/twinklesharma3174-cloud/CodeAlpha_SocialMediaPlatform.git
cd CodeAlpha_SocialMediaPlatform

python -m venv venv
venv\Scripts\activate          # Windows
python -m pip install -r requirements.txt

python manage.py migrate
python manage.py runserver
```

Then open `http://127.0.0.1:8000/` in your browser and sign up.

## Project structure

```
CodeAlpha_SocialMediaPlatform/
├── manage.py
├── requirements.txt
├── socialmedia/        # project settings and root URLs
└── core/               # the app: models, views, templates, static files
```

## Author

**Twinkle Sharma**
B.Tech CSE student
[LinkedIn](https://www.linkedin.com/in/twinkle-sharma-213349383) · [GitHub](https://github.com/twinklesharma3174-cloud)

Built during the CodeAlpha Full Stack Development internship.