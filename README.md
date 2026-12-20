# Table Tally

A Django web app for planning board game nights. Planners schedule sessions and record scores, players join sessions and follow the leaderboard, and everyone can see who has been caught cheating.

## Features

- Role-based access for admins, planners and players
- Full CRUD for games, sessions and scores
- Players can join and leave sessions
- Positions are worked out automatically from the points
- Sessions can only be booked for today or a later date
- Session search by game, date, time or location, and filter by game type
- Leaderboard built from recorded scores
- Home page with upcoming sessions and the top players
- A dashboard for each role: players see upcoming sessions, joined sessions and their scores; planners and admins see upcoming sessions and the sessions they planned
- Cheating tracker: cheated rounds per score and a cheating percentage per player, with disqualification for too many cheated rounds
- Rounds won recorded per score, and the winner of each session shown automatically

## Screenshots

### Home page

![Home page](screenshots/home.png)

### Dashboard

![Dashboard](screenshots/dashboard.png)

### Create session

![Create session](screenshots/create-session.png)

### Games

![Games](screenshots/games.png)

### Session details, with winner and scores

![Session details](screenshots/session-details.png)

## Roles

| Role | What they can do |
|------|------------------|
| Player | Join and leave sessions, view sessions, games, profiles and scores, search sessions, view the leaderboard, edit or delete their own account, change their password |
| Planner | Everything a player can do, plus create, edit and delete games and sessions, assign scores, record rounds won and cheated rounds, assign skills and set cheating percentages |
| Admin | Everything a planner can do, plus create users with any role, change roles, change user passwords and delete users |

## User stories

### Visitor
1. As a visitor, I want to register with my username, email, age and description, and log in, so that I can access the features for my role.

### Player
2. As a player, I want to join sessions, so that the planner knows I'm coming.
3. As a player, I want to leave a session, so that the session list stays accurate if my plans change.
4. As a player, I want to view sessions, so that I can see when and where game nights happen.
5. As a player, I want to view my scores, so that I can track how I'm doing.
6. As a player, I want to view the leaderboard, so that I can see how I rank against the others.
7. As a player, I want to search sessions, so that I can find a session by game, date, time, location or game type.
8. As a player, I want to edit or delete my account, so that my details stay correct or I can leave the app.

### Planner
9. As a planner, I want to create, edit and delete games, so that the game catalogue stays up to date.
10. As a planner, I want to create, edit and delete sessions, so that I can organise game nights.
11. As a planner, I want to assign scores, so that every session's results are recorded and positions are worked out automatically.
12. As a planner, I want to record rounds won and cheated rounds, so that results and cheating are tracked fairly.
13. As a planner, I want to create and assign skills to players, so that I can balance the groups.
14. As a planner, I want to set cheating percentages, so that each player's cheating record is visible.

### Admin
15. As an admin, I want to create users with a role and change the role of existing users, so that I can delegate session management.
16. As an admin, I want to change user passwords and delete users, so that I can look after accounts.
17. As an admin, I want full access to sessions, games and scores, so that I can fix mistakes and manage the whole system.

## Data model

**User**: id, username, email, role (admin, planner or player), age, skill, description, cheating_percentage

**Game**: id, name, game_type (board, qa, card or sport), max_players, rating

**Session**: id, planner (FK to User), game (FK to Game), date, time, location, notes, attended_players (many-to-many with User)

**Score**: id, session (FK to Session), user (FK to User), points, rounds_won, cheated_rounds

### Rules

- A session holds as many players as its game's `max_players`, and a game's `max_players` cannot be lowered below the number of players already in one of its sessions.
- A session must be booked for today or a later date. Editing an old session is fine as long as its date and time are not changed.
- A user has at most one score per session, and only players who joined the session can be scored.
- Positions are not stored. They are worked out from the points, highest first, and equal points share a position.
- A win on the leaderboard means finishing in first position.
- The winner of a session is the player with the most points. If points are tied, all tied players are shown as winners.
- A player with more than 4 cheated rounds in a session is disqualified: their points are set to 0, they cannot win, and they are ranked below everyone else. If every scored player is disqualified, the session shows "Disqualified" as the winner.
- Rating runs from 0 to 10 and the cheating percentage from 0 to 100.
- New accounts are always players. Only an admin can set a role.

### Relationships

- A planner (user) plans many sessions.
- A game is played in many sessions, and each session has one game.
- A session has many attending players, and a player can attend many sessions (many-to-many through `attended_players`).
- A session has many scores, and a user earns many scores.

## Routes

Requests use the HTTP method that matches what they do: GET to read, POST to create, PUT to update and DELETE to delete. A form page and the request that saves it are separate: the form is a GET page, and saving sends a POST or PUT. Pages that only show data accept GET only, and any other method returns 405.

Browsers can only send GET and POST from a plain form, so `main_app/static/js/methods.js` sends the PUT and DELETE requests for the forms marked with `data-method`.

### General

| Method | URL | Description | Access |
|--------|-----|-------------|--------|
| GET | `/` | Home page with upcoming sessions and, for logged-in users, the top players | Everyone |
| GET | `/dashboard/` | Player: upcoming sessions, joined sessions and your scores. Planner and admin: upcoming sessions and the sessions you planned | Any logged-in user |

### Authentication

The login, logout and password change pages come from Django's built-in auth views, included under `/auth/`.

| Method | URL | Description | Access |
|--------|-----|-------------|--------|
| GET | `/signup/` | Registration form | Visitor |
| POST | `/signup/` | Register a player account with username, email, age, description and password | Visitor |
| GET | `/auth/login/` | Login form | Visitor |
| POST | `/auth/login/` | Log in | Visitor |
| POST | `/auth/logout/` | Log out | Any logged-in user |
| GET | `/auth/password_change/` | Change password form | Any logged-in user |
| POST | `/auth/password_change/` | Change your password | Any logged-in user |
| GET | `/auth/password_change/done/` | Password changed confirmation | Any logged-in user |

### Sessions

| Method | URL | Description | Access |
|--------|-----|-------------|--------|
| GET | `/sessions/` | List all sessions, search with `?q=` and filter by game type with `?type=` | Any logged-in user |
| GET | `/sessions/<id>/` | Session details, players and scores with automatic positions | Any logged-in user |
| GET | `/sessions/create/` | Create session form | Planner, Admin |
| POST | `/sessions/create/` | Create a session | Planner, Admin |
| GET | `/sessions/<id>/edit/` | Edit session form | Planner, Admin |
| PUT | `/sessions/<id>/` | Update a session | Planner, Admin |
| DELETE | `/sessions/<id>/` | Delete a session | Planner, Admin |
| POST | `/sessions/<id>/attend/` | Join a session unless it is full | Any logged-in user |
| DELETE | `/sessions/<id>/attend/` | Leave a session, unless you already have a score there | Any logged-in user |

### Games

| Method | URL | Description | Access |
|--------|-----|-------------|--------|
| GET | `/games/` | List games | Any logged-in user |
| GET | `/games/<id>/` | Game details | Any logged-in user |
| GET | `/games/create/` | Add game form | Planner, Admin |
| POST | `/games/create/` | Create a game | Planner, Admin |
| GET | `/games/<id>/edit/` | Edit game form | Planner, Admin |
| PUT | `/games/<id>/` | Update a game | Planner, Admin |
| DELETE | `/games/<id>/` | Delete a game | Planner, Admin |

### Scores

| Method | URL | Description | Access |
|--------|-----|-------------|--------|
| GET | `/leaderboard/` | Rankings across all sessions | Any logged-in user |
| GET | `/sessions/<id>/scores/add/` | Add score form | Planner, Admin |
| POST | `/sessions/<id>/scores/add/` | Create a score, including rounds won and cheated rounds | Planner, Admin |
| GET | `/sessions/<id>/scores/<score_id>/edit/` | Edit score form | Planner, Admin |
| PUT | `/sessions/<id>/scores/<score_id>/` | Update a score | Planner, Admin |
| DELETE | `/sessions/<id>/scores/<score_id>/` | Delete a score | Planner, Admin |

### Users

| Method | URL | Description | Access |
|--------|-----|-------------|--------|
| GET | `/user/edit/` | Edit your own account form | Any logged-in user |
| PUT | `/user/` | Update your own account (username, email, age, description) | Any logged-in user |
| DELETE | `/user/` | Delete your own account | Any logged-in user |
| GET | `/users/` | List all users | Planner, Admin |
| GET | `/users/<id>/` | Profile with skill, description, cheating percentage, the sessions they planned (planners and admins) or joined (players), and scores (not shown for planners). Email is shown only to the user, planners and admins | Any logged-in user |
| GET | `/users/<id>/edit/` | Edit user form | Planner, Admin |
| PUT | `/users/<id>/` | Planner: update skill and cheating percentage. Admin: also change the role | Planner, Admin |
| DELETE | `/users/<id>/` | Delete a user (not yourself, and only a superuser can delete a superuser) | Admin |
| GET | `/users/<id>/password/` | Change user password form | Admin |
| PUT | `/users/<id>/password/` | Set a new password for a user | Admin |
| GET | `/users/create/` | Create user form | Admin |
| POST | `/users/create/` | Create a user and choose their role | Admin |

## Getting started

1. Clone the repository and create a virtual environment:

   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Create an empty PostgreSQL database for the project.

3. Create a `.env` file next to `manage.py`:

   ```
   SECRET_KEY=your-secret-key
   DB_NAME=your-database-name
   DB_PASSWORD=your-postgres-password
   ```

   The app connects as the `postgres` user on `localhost:5432`.

4. Create the tables and a first account, then start the server:

   ```
   python manage.py makemigrations main_app
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

   A superuser is treated as an admin, so log in with it and use the Users page to add planners and players.

## Deploying to Vercel

1. Commit the `main_app/migrations` folder and push the project to GitHub.
2. Create a hosted PostgreSQL database, for example on Supabase (use its transaction pooler connection string) or Neon.
3. Import the repository in Vercel. It detects Django from `manage.py`.
4. Add these environment variables in the Vercel project settings:

   | Variable | Value |
   |----------|-------|
   | `SECRET_KEY` | A new random secret key |
   | `DEBUG` | `False` |
   | `DATABASE_URL` | The hosted database connection string |

5. Deploy, then create the tables from your own computer by running `python manage.py migrate` and `python manage.py createsuperuser` with `DATABASE_URL` set to the same hosted database.

## Tech stack

- Python 3
- Django 6
- PostgreSQL, through psycopg2
- python-dotenv for the `.env` settings
- Django templates with a single stylesheet, `main_app/static/css/global.css`, and a small script, `main_app/static/js/methods.js`, for PUT and DELETE requests

## Author

Komail Aljanabi
