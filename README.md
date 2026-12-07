# Table Tally

A Django web app for planning board game nights. Planners schedule sessions and record scores, players join sessions and follow the leaderboard, and everyone can see who has been caught cheating.

## Features

- Role-based access for admins, planners and players
- Full CRUD for games, sessions and scores
- Players can join and leave sessions
- Game search by name or type
- Leaderboard built from recorded scores
- Cheating tracker: cheated rounds, the players involved, and a cheating percentage per player

## Screenshots


## Roles

| Role | What they can do |
|------|------------------|
| Player | Join and leave sessions, view sessions, view their own scores, search games, view the leaderboard |
| Planner | Everything a player can do, plus create, edit and delete games and sessions, assign scores, record cheated rounds and players, assign skills and set cheating percentages |
| Admin | Full access to sessions, games, scores and users, and can create planners |

## User stories

### Visitor
1. As a visitor, I want to register and log in, so that I can access the features for my role.

### Player
2. As a player, I want to attend sessions, so that the planner knows I'm coming.
3. As a player, I want to cancel my attendance, so that the session list stays accurate if my plans change.
4. As a player, I want to view sessions, so that I can see when and where game nights happen.
5. As a player, I want to view my scores, so that I can track how I'm doing.
6. As a player, I want to view the leaderboard, so that I can see how I rank against the others.
7. As a player, I want to search games, so that I can find a game by name or type.

### Planner
8. As a planner, I want to create, edit and delete games, so that the game catalogue stays up to date.
9. As a planner, I want to create, edit and delete sessions, so that I can organise game nights.
10. As a planner, I want to assign scores, so that every session's results are recorded.
11. As a planner, I want to record cheated rounds and the players involved, so that cheating is tracked fairly.
12. As a planner, I want to create and assign skills to players, so that I can balance the groups.
13. As a planner, I want to set cheating percentages, so that each player's cheating record is visible.

### Admin
14. As an admin, I want to create planners, so that I can delegate session management.
15. As an admin, I want full access to sessions, games, scores and users, so that I can fix mistakes and manage the whole system.

## Data model

**User**: id, username, email, role (admin, planner or player), age, skill, description, cheating_percentage

**Game**: id, name, game_type (strategy, party, card or coop), max_players, rating

**Session**: id, planner (FK to User), game (FK to Game), date, location, notes, attended_players (many-to-many with User)

**Score**: id, session (FK to Session), user (FK to User), points, position, cheated_rounds, cheated_players (many-to-many with User)

### Relationships

- A planner (user) plans many sessions.
- A game is played in many sessions, and each session has one game.
- A session has many attending players, and a player can attend many sessions (many-to-many through `attended_players`).
- A session has many scores, and a user earns many scores.
- A score can list the players who cheated, through `cheated_players` (many-to-many).

## Routes

### Authentication

| URL | Description | Access |
|-----|-------------|--------|
| `/register/` | Create a player account | Visitor |
| `/auth/login/` | Log in | Visitor |
| `/auth/logout/` | Log out | Any logged-in user |

### Sessions

| URL | Description | Access |
|-----|-------------|--------|
| `/sessions/` | List all sessions | Any logged-in user |
| `/sessions/<id>/` | Session details, attendees and scores | Any logged-in user |
| `/sessions/create/` | Create a session | Planner, Admin |
| `/sessions/<id>/edit/` | Edit a session | Planner, Admin |
| `/sessions/<id>/delete/` | Delete a session | Planner, Admin |
| `/sessions/<id>/attend/` | Join a session | Player, Planner |
| `/sessions/<id>/cancel/` | Cancel attendance | Player, Planner |

### Games

| URL | Description | Access |
|-----|-------------|--------|
| `/games/` | List games, search with `?q=` and filter with `?type=` | Any logged-in user |
| `/games/<id>/` | Game details | Any logged-in user |
| `/games/create/` | Create a game | Planner, Admin |
| `/games/<id>/edit/` | Edit a game | Planner, Admin |
| `/games/<id>/delete/` | Delete a game | Planner, Admin |

### Scores

| URL | Description | Access |
|-----|-------------|--------|
| `/scores/` | Player: own scores. Planner and Admin: all scores | Any logged-in user |
| `/sessions/<id>/scores/add/` | Assign scores for a session, including cheated rounds and players | Planner, Admin |
| `/scores/<id>/edit/` | Edit a score | Planner, Admin |
| `/scores/<id>/delete/` | Delete a score | Planner, Admin |
| `/leaderboard/` | Rankings across all sessions | Any logged-in user |

### Users

| URL | Description | Access |
|-----|-------------|--------|
| `/users/` | List all users | Admin |
| `/users/<id>/` | Profile with skill, description and cheating percentage | Any logged-in user |
| `/users/<id>/edit/` | Edit skill and cheating percentage | Planner, Admin |
| `/users/create-planner/` | Create a planner account | Admin |
| `/users/<id>/delete/` | Delete a user | Admin |
| `/admin/` | Django admin site | Admin |

## Tech stack

- Python
- Django

## Author

Komail Aljanabi
