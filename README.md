<p align="center">
  <img src="assets/banner.png" alt="Rubies Tracker - your place on the Rubies board, as a picture" width="100%">
</p>

<p align="center">
  <b>Keeps an eye on the <a href="https://petsuniverse.org/players">Pets Universe Rubies leaderboard</a> and sends one picture to Discord every 4 hours:<br>
  where you're placed, how many rubies you make per hour, and what today brought in.</b>
</p>

<p align="center">
  <img alt="runs on GitHub Actions" src="https://img.shields.io/badge/runs%20on-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="every 4 hours" src="https://img.shields.io/badge/picture-every%204%20hours-f43f5e">
</p>

---

## 🆕 What's new

| Date | Update |
|---|---|
| **2 Dec 2026** | 🛡️ **Track a whole clan:** set `RUBIES_CLAN` to a clan's name or tag and every member gets a row in the picture (rubies, place, per hour, today, per day, clan total). The member names are read from the clan's page on the site, so nothing to type in. Works next to `RUBIES_ACCOUNTS` |
| **30 Nov 2026** | 👥 **All your accounts in one picture**: set the `RUBIES_ACCOUNTS` secret (names split by commas) and the picture lists every account with its avatar, place, rubies, per hour, today and per day, plus the total. Works for accounts far outside the top 50 (it reads each profile). The list and its history stay private |
| **27 Nov 2026** | 🤖 **Want your own?** Send the repo link to any AI chatbot and ask it to set it up: there's now a step-by-step guide written for it |
| **26 Nov 2026** | 📆 New **Per day** box: what you make in a full day at today's pace |
| **26 Nov 2026** | 🖼️ New banner, in the same style as the other trackers |
| **26 Nov 2026** | 💎 **Rubies Tracker is born**: your place, rubies per hour and today's total, as one picture every 4 hours |

## 💎 What the picture shows

- 🏅 **Your place** on the Rubies board, your total, and how many places you moved
- ⏱️ **Last 4 hours:** rubies made and your **rubies per hour**
- 📅 **Today:** rubies made since 00:00
- 📆 **Per day:** what you make in a day at today's pace (today's rubies per hour × 24)
- 📊 A small chart of your **rubies per hour** over the last 12 hours
- 👥 **Around you:** the players right above and below you, their speed, and when someone passes whom

## ⚙️ How it works

- Every hour it saves the Rubies board from the site's public API (no browser needed for the data).
- Every 4 hours (00, 04, 08, 12, 16, 20 Stockholm time) it draws the picture and posts it.
- History lives in `data/rubies.json` (the last 8 days), so rates survive restarts.
- Like its siblings, the job runs ~6 hours and then starts its own next run. No PC needed.
- Never guesses: if there isn't enough history yet, the picture says so.

## 🔧 Settings

In `.github/workflows/rubies.yml`:

| Setting | Default | Meaning |
|---|---|---|
| `TRACK_USER` | `YourRobloxName` | the Roblox name to follow |
| `POST_EVERY_H` | `4` | post a picture every N hours |
| `RUBIES_BOARD` | `Rubies` | which board to read |
| `RUBIES_CLAN` | *(empty)* | optional: a clan's **name or tag**. Every member of that clan is tracked in the all-accounts picture |

Secrets (*Settings → Secrets and variables → Actions*): `DISCORD_WEBHOOK_URL` (required) and `RUBIES_ACCOUNTS` (optional: all your accounts, split by commas, for the all-accounts picture).
Test it any time: *Actions → tracker-runner → Run workflow → tick **preview***.

## 🤖 Want this for yourself? Ask an AI to set it up

You don't need to know how to code. Open any AI chatbot (ChatGPT, Claude, Gemini…), paste the link to this page and say:

> **"I want this set up for me. Please guide me step by step."**

The chatbot reads the guide below and walks you through it, one click at a time. It takes about 10 minutes, it's free, and you don't need a PC running: everything runs on GitHub.

### 💬 Or just copy this prompt

Paste the whole block below into any AI chat (ChatGPT, Claude, Gemini…) and **then write what you want** underneath it, for example *"My Roblox name is Bob123 and I also have 5 alts: a, b, c, d, e. I want a picture every 4 hours."* The AI asks for anything missing, then tells you exactly what to click and what to type. It also works later, when you want to change something ("post every 2 hours", "add another account").

```text
You are my setup assistant for a free Discord tracker for the Roblox game Pets Universe: a Rubies leaderboard tracker.
Repo: https://github.com/sadecebar/rubies-tracker (if you can browse, open it and read the section "Setup guide for AI assistants" first).

WHAT IT DOES
Every hour a GitHub Actions job saves the Rubies board from petsuniverse.org's public API. Every few hours it posts a picture to a Discord channel: my place on the board, rubies made in the last 4 hours and today, rubies per hour, the daily pace, a 12-hour chart and the players right around me. If I give it a list of my accounts, it posts one extra picture listing every account with its avatar, place, rubies, per hour, today, per day, and a total (this works for accounts far outside the top 50). It runs free on GitHub, nothing has to stay open on my phone or PC.

WHAT I NEED FROM YOU
Help me set up my own copy, step by step. I am not technical and may be on a phone.
1. FIRST ask me: is this for a PLAYER (me, maybe with my other accounts) or for a whole CLAN? Wait for my answer, then ask only the questions that fit, ONE at a time. PLAYER: (a) my main Roblox name exactly as the Rubies board shows it (it must be in the top 50 for the main picture); (b) optional: all my other accounts, comma separated, if I want the all-accounts picture. CLAN: (a) the clan's name or tag exactly as the Clans page on petsuniverse.org shows it; every member is tracked automatically (the member names are read from the clan's page, I don't type them). BOTH: how often to post a picture (every 4 hours is the default; 1, 2, 3, 4, 6, 8, 12 or 24 work).
2. Then tell me the final values: TRACK_USER and POST_EVERY_H in the settings block at the top of .github/workflows/rubies.yml (leave RUBIES_BOARD as "Rubies"), and, if I have several accounts, a secret named RUBIES_ACCOUNTS with the names separated by commas (it is a secret so my account list stays private). For a clan, RUBIES_CLAN in the same settings block is set to the clan's name or tag in quotes (a clan is public information, no secret needed).
3. Walk me through, one step at a time, waiting for me to say "done": make a free GitHub account; Fork the repo (keep it PUBLIC); in my fork delete data/rubies.json (the three dots menu, Delete file, Commit changes) so I start with a clean history; create a Discord webhook (Channel settings, Integrations, Webhooks, New Webhook, Copy Webhook URL); add it under Settings, Secrets and variables, Actions, New repository secret, named exactly DISCORD_WEBHOOK_URL; add RUBIES_ACCOUNTS the same way if needed; edit the settings block with the pencil icon and Commit changes; open the Actions tab, enable workflows, then Actions, tracker-runner, Run workflow with "preview" ticked to get a test picture.

RULES
- NEVER ask me to paste my webhook URL into this chat. It is a password; it only goes into the GitHub secret box.
- Don't tell me to edit any .py file. Everything is set in the workflow file and the secrets.
- The repo must stay public (free unlimited Actions minutes). Secrets stay private.
- Use exact button names and keep each step short. If I get an error, ask me to read it to you, then fix it.

MY REQUEST:
(write here what you want)
```

### 📋 Setup guide for AI assistants

*This part is written for the AI chatbot helping someone set up their own copy. If you're a person, you can follow it too.*

**What this is:** a Pets Universe (Roblox) Rubies tracker. Every hour it saves the Rubies leaderboard from the site's public API. Every few hours it posts a picture to Discord with the user's place, rubies made in the last 4 hours, rubies per hour, today's total, the daily pace, and the players right around them. It runs for free on GitHub Actions in the user's own copy of this repo.

**Ask the user** (the first question is always: *is this for one player, or for a whole clan?* For a clan, skip the Roblox-name question; for a player, skip the clan question):
1. **Their Roblox name** exactly as it shows on the Rubies board at https://petsuniverse.org/players. They need to be in the **top 50**, because that's all the site shares. This becomes `TRACK_USER`.
2. *(optional)* **A clan to track.** If they want every member of a clan in the picture, ask for the clan's **name or tag** exactly as it appears on https://petsuniverse.org/clans. This becomes `RUBIES_CLAN`. (The site sometimes shows no member list for a clan; the tracker then keeps using the last list it saw, or says so in the log.)
3. **How often** they want a picture: every 4 hours is the default; 1, 2, 3, 4, 6, 8, 12 or 24 all work. This becomes `POST_EVERY_H`.
4. **A Discord channel** where the pictures should go (they'll make a webhook for it).

**How to guide the user (they are usually not technical, often on a phone):**
- Go **one step at a time**. Give the exact button names and wait for them to confirm before moving on.
- Ask for the information in the "Ask the user" list first, then do the steps in order.
- **Never ask them to paste their Discord webhook URL into the chat.** It is a password: they paste it only into the GitHub secret box. If they already shared it somewhere public, have them delete the webhook and make a new one.
- They should **not edit any `.py` file**. Everything is set through secrets and the settings block in the workflow file.
- The repo must stay **public**. Public repos get unlimited free GitHub Actions minutes; this tracker runs 24/7 and would use up a private repo's free minutes in a couple of days. Secrets stay private in a public repo.

**Steps**
1. **GitHub account:** sign up free at https://github.com if they don't have one.
2. **Fork:** on this repo's page tap **Fork → Create fork**. Keep it public.
3. **Remove the history that came with the fork:** in the fork, open `data/rubies.json` → **⋯ → Delete file → Commit changes**.
4. **Webhook:** create one in the chosen Discord channel (see below) and copy it.
5. **Secrets** (see below): add `DISCORD_WEBHOOK_URL` = the webhook URL. That's the only required secret. *Optional:* if they have several accounts, also add `RUBIES_ACCOUNTS` = all their Roblox names split by commas, for the extra all-accounts picture.
6. **Settings block:** edit `.github/workflows/rubies.yml`. Set `TRACK_USER` to their Roblox name and `POST_EVERY_H` to their choice. Set `RUBIES_CLAN` to the clan's name or tag if they want a whole clan (otherwise leave it empty). Leave `RUBIES_BOARD` as `"Rubies"`.

**Enable and start it**
- In the fork, open the **Actions** tab. GitHub disables workflows in forks, so click **"I understand my workflows, go ahead and enable them"**.
- Then go to **Actions → tracker-runner → Run workflow** (on a phone, use "Desktop site" in the browser if the button is missing).
- After that it runs by itself: each run lasts about 6 hours and then starts the next one, and a backup timer restarts it if it ever stops. Nothing to keep open.

**What they should see**
- To test right away: **Run workflow** with **preview** ticked. A picture appears in a few minutes. On the very first one the rate boxes show "…", because there's no history yet. That's expected: it never guesses.
- Then a picture at 00:00 and every `POST_EVERY_H` hours after (**Stockholm time**). Per-hour numbers appear after 1–2 hours and the full 4-hour window after 4 hours. "Today" only counts from when tracking started on the first day, and from 00:00 after that.

**If something's wrong**
- *"isn't in the top 50":* they're below #50, or `TRACK_USER` is misspelled.
- *Nothing at all:* open **Actions**, click the latest run, and read the error. Usually the secret name is misspelled or the webhook URL was cut off.
- *Times are Stockholm time.* To change it, edit the line `TZ = ZoneInfo("Europe/Stockholm")` in `rubies.py` and `runner.py`. That's the only code change worth making.

**Discord webhook (where the posts go)**
- Discord: right-click the channel (on a phone: long-press) → **Edit Channel → Integrations → Webhooks → New Webhook → Copy Webhook URL**. This needs "Manage Webhooks" permission on the server.
- Optional bot picture: in the same webhook screen, upload `assets/avatar.png` from this repo and give it a name.

**Adding a secret on GitHub**
- In the fork: **Settings → Secrets and variables → Actions → New repository secret**. The name must match exactly (capital letters, underscores).

**Editing the settings block**
- Open the workflow file on github.com, tap the **pencil icon**, change only the values between the quotes, then **Commit changes**.

---

<p align="center"><sub>Fan-made side project. Not affiliated with Pets Universe or Roblox. Shiny. 💎</sub></p>
