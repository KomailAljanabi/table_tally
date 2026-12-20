from collections import Counter
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.views import redirect_to_login
from django.db.models import Case, Count, F, IntegerField, Max, OuterRef, Q, Subquery, Sum, Value, When
from django.db.models.functions import Coalesce
from django.http import HttpResponseNotAllowed, HttpResponseRedirect, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import (
    AdminCreateUserForm,
    AdminUserEditForm,
    GameForm,
    ProfileForm,
    ScoreForm,
    SessionForm,
    SignUpForm,
    UserSkillForm,
)
from .models import MAX_CHEATED_ROUNDS, Game, Score, Session, User

LOGIN_URL = '/auth/login/'


def see_other(url):
    response = HttpResponseRedirect(url)
    response.status_code = 303
    return response


def allow(*methods):
    return require_http_methods(methods)


def by_method(**handlers):
    def view(request, *args, **kwargs):
        handler = handlers.get(request.method)
        if handler is None:
            return HttpResponseNotAllowed(list(handlers))
        return handler(request, *args, **kwargs)
    return view


def body(request):
    return QueryDict(request.body)


def page(request, template, context):
    form = context.get('form')
    status = 422 if form is not None and form.errors else 200
    return render(request, template, context, status=status)


def is_admin(user):
    return user.is_authenticated and (user.role == 'admin' or user.is_superuser)


def is_planner(user):
    return user.is_authenticated and (user.role == 'planner' or is_admin(user))


def login_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            if request.method == 'GET':
                return redirect_to_login(request.get_full_path(), LOGIN_URL)
            return see_other(LOGIN_URL)
        return view(request, *args, **kwargs)
    return wrapper


def role_required(check, denied_message):
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not check(request.user):
                messages.error(request, denied_message)
                return see_other('/dashboard/')
            return view(request, *args, **kwargs)
        return login_required(wrapper)
    return decorator


planner_required = role_required(is_planner, 'Only planners and admins can do that.')
admin_required = role_required(is_admin, 'Only admins can do that.')


def rank_key():
    return Case(
        When(cheated_rounds__gt=MAX_CHEATED_ROUNDS, then=Value(-1000000000)),
        default=F('points'),
        output_field=IntegerField(),
    )


def with_rank(scores):
    higher = (
        Score.objects.annotate(rank_key=rank_key())
        .filter(session=OuterRef('session'), rank_key__gt=OuterRef('rank_key'))
        .values('session')
        .annotate(total=Count('id'))
        .values('total')
    )
    return scores.annotate(rank_key=rank_key()).annotate(
        rank=Coalesce(Subquery(higher, output_field=IntegerField()), 0) + 1
    )


def get_rankings():
    wins = Counter(
        score.user_id for score in with_rank(Score.objects.all()) if score.rank == 1 and not score.disqualified
    )
    players = (
        User.objects.annotate(total_points=Sum('scores__points'), games_played=Count('scores'))
        .filter(games_played__gt=0)
    )
    rows = [
        {
            'user': player,
            'total_points': player.total_points,
            'games_played': player.games_played,
            'wins': wins[player.id],
        }
        for player in players
    ]
    rows.sort(key=lambda row: (-row['total_points'], -row['wins'], row['user'].username))
    for row in rows:
        row['rank'] = 1 + sum(1 for other in rows if other['total_points'] > row['total_points'])
    return rows


def upcoming_sessions():
    now = timezone.localtime()
    return (
        Session.objects.filter(Q(date__gt=now.date()) | Q(date=now.date(), time__gte=now.time()))
        .select_related('game', 'planner')
        .prefetch_related('attended_players')
        .order_by('date', 'time')
    )


def can_manage_account(actor, target):
    return not target.is_superuser or actor.is_superuser


@allow('GET')
def home(request):
    context = {'upcoming': upcoming_sessions()[:3]}
    if request.user.is_authenticated:
        context['top_players'] = get_rankings()[:3]
    return render(request, 'home.html', context)


@allow('GET', 'POST')
def signup(request):
    if request.user.is_authenticated:
        return redirect('/dashboard/')
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Welcome to Table Tally, {user.username}!')
        return see_other('/dashboard/')
    return page(request, 'registration/signup.html', {'form': form})


@login_required
@allow('GET')
def dashboard(request):
    user = request.user
    context = {'upcoming_sessions': upcoming_sessions()}
    if is_planner(user):
        context['planned_sessions'] = (
            user.planned_sessions.select_related('game').prefetch_related('attended_players')
        )
    else:
        context['joined_sessions'] = (
            user.attended_sessions.select_related('game').prefetch_related('attended_players')
        )
        context['my_scores'] = with_rank(
            user.scores.select_related('session__game')
        ).order_by('-session__date')
    return render(request, 'dashboard.html', context)


@login_required
@allow('GET')
def sessions(request):
    q = request.GET.get('q', '').strip()
    selected_type = request.GET.get('type', '')

    all_sessions = Session.objects.select_related('game', 'planner').prefetch_related('attended_players')
    if q:
        all_sessions = all_sessions.filter(
            Q(game__name__icontains=q) | Q(location__icontains=q) | Q(date__icontains=q) | Q(time__icontains=q)
        )
    if selected_type in dict(Game.TYPE_CHOICES):
        all_sessions = all_sessions.filter(game__game_type=selected_type)
    else:
        selected_type = ''

    return render(request, 'sessions/list.html', {
        'sessions': all_sessions,
        'q': q,
        'selected_type': selected_type,
        'type_choices': Game.TYPE_CHOICES,
    })


@planner_required
@allow('GET', 'POST')
def create_session(request):
    form = SessionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        session = form.save(commit=False)
        session.planner = request.user
        session.save()
        messages.success(request, 'Session created.')
        return see_other(f'/sessions/{session.id}/')
    return page(request, 'sessions/form.html', {'form': form})


@login_required
def view_session(request, session_id):
    session = get_object_or_404(
        Session.objects.select_related('game', 'planner').prefetch_related('attended_players'),
        id=session_id,
    )
    scores = (
        with_rank(session.scores.select_related('user')).order_by('rank', 'user__username')
    )
    winners = [score for score in scores if score.rank == 1 and not score.disqualified]
    return render(request, 'sessions/detail.html', {'session': session, 'scores': scores, 'winners': winners})


@planner_required
def update_session(request, session_id):
    session = get_object_or_404(Session, id=session_id)
    form = SessionForm(body(request), instance=session)
    if form.is_valid():
        form.save()
        messages.success(request, 'Session updated.')
        return see_other(f'/sessions/{session.id}/')
    return page(request, 'sessions/form.html', {'form': form, 'session': session})


@planner_required
def delete_session(request, session_id):
    session = get_object_or_404(Session, id=session_id)
    session.delete()
    messages.success(request, 'Session deleted.')
    return see_other('/sessions/')


session_detail = by_method(GET=view_session, PUT=update_session, DELETE=delete_session)


@planner_required
@allow('GET')
def edit_session(request, session_id):
    session = get_object_or_404(Session, id=session_id)
    return render(request, 'sessions/form.html', {'form': SessionForm(instance=session), 'session': session})


@login_required
def join_session(request, session_id):
    session = get_object_or_404(Session.objects.select_related('game'), id=session_id)
    if session.attended_players.filter(id=request.user.id).exists():
        messages.warning(request, 'You have already joined this session.')
    elif session.attended_players.count() >= session.game.max_players:
        messages.error(request, 'This session is full.')
    else:
        session.attended_players.add(request.user)
        messages.success(request, 'You joined this session.')
    return see_other(f'/sessions/{session.id}/')


@login_required
def leave_session(request, session_id):
    session = get_object_or_404(Session, id=session_id)
    if not session.attended_players.filter(id=request.user.id).exists():
        messages.warning(request, 'You have not joined this session.')
    elif session.scores.filter(user=request.user).exists():
        messages.error(request, 'You already have a score here, so ask a planner to remove it first.')
    else:
        session.attended_players.remove(request.user)
        messages.success(request, 'You left this session.')
    return see_other(f'/sessions/{session.id}/')


attend_session = by_method(POST=join_session, DELETE=leave_session)


@login_required
@allow('GET')
def games(request):
    return render(request, 'games/list.html', {'games': Game.objects.order_by('name')})


@planner_required
@allow('GET', 'POST')
def create_game(request):
    form = GameForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        game = form.save()
        messages.success(request, 'Game added.')
        return see_other(f'/games/{game.id}/')
    return page(request, 'games/form.html', {'form': form})


@login_required
def view_game(request, game_id):
    game = get_object_or_404(Game, id=game_id)
    return render(request, 'games/detail.html', {'game': game})


@planner_required
def update_game(request, game_id):
    game = get_object_or_404(Game, id=game_id)
    form = GameForm(body(request), instance=game)
    if form.is_valid():
        fullest = (
            game.sessions.annotate(joined=Count('attended_players')).aggregate(most=Max('joined'))['most'] or 0
        )
        if form.cleaned_data['max_players'] < fullest:
            form.add_error('max_players', f'A session of this game already has {fullest} players.')
        else:
            form.save()
            messages.success(request, 'Game updated.')
            return see_other(f'/games/{game.id}/')
    return page(request, 'games/form.html', {'form': form, 'game': game})


@planner_required
def delete_game(request, game_id):
    game = get_object_or_404(Game, id=game_id)
    game.delete()
    messages.success(request, 'Game deleted.')
    return see_other('/games/')


game_detail = by_method(GET=view_game, PUT=update_game, DELETE=delete_game)


@planner_required
@allow('GET')
def edit_game(request, game_id):
    game = get_object_or_404(Game, id=game_id)
    return render(request, 'games/form.html', {'form': GameForm(instance=game), 'game': game})


@login_required
@allow('GET')
def leaderboard(request):
    return render(request, 'leaderboard.html', {'rankings': get_rankings()})


@planner_required
@allow('GET', 'POST')
def add_score(request, session_id):
    session = get_object_or_404(Session, id=session_id)
    form = ScoreForm(request.POST or None, session=session)
    if request.method == 'POST' and form.is_valid():
        score = form.save(commit=False)
        score.session = session
        score.save()
        form.save_m2m()
        messages.success(request, 'Score saved.')
        return see_other(f'/sessions/{session.id}/')
    return page(request, 'scores/form.html', {'form': form, 'session': session})


@login_required
def view_score(request, session_id, score_id):
    return redirect(f'/sessions/{session_id}/')


@planner_required
def update_score(request, session_id, score_id):
    session = get_object_or_404(Session, id=session_id)
    score = get_object_or_404(Score, id=score_id, session=session)
    form = ScoreForm(body(request), instance=score, session=session)
    if form.is_valid():
        form.save()
        messages.success(request, 'Score updated.')
        return see_other(f'/sessions/{session.id}/')
    return page(request, 'scores/form.html', {'form': form, 'session': session, 'score': score})


@planner_required
def delete_score(request, session_id, score_id):
    score = get_object_or_404(Score, id=score_id, session_id=session_id)
    score.delete()
    messages.success(request, 'Score deleted.')
    return see_other(f'/sessions/{session_id}/')


score_detail = by_method(GET=view_score, PUT=update_score, DELETE=delete_score)


@planner_required
@allow('GET')
def edit_score(request, session_id, score_id):
    session = get_object_or_404(Session, id=session_id)
    score = get_object_or_404(Score, id=score_id, session=session)
    form = ScoreForm(instance=score, session=session)
    return render(request, 'scores/form.html', {'form': form, 'session': session, 'score': score})


@login_required
@allow('GET')
def edit_user_profile(request):
    return render(request, 'users/profile_edit.html', {'form': ProfileForm(instance=request.user)})


@login_required
def view_user_profile(request):
    return redirect(f'/users/{request.user.id}/')


@login_required
def update_user_profile(request):
    form = ProfileForm(body(request), instance=User.objects.get(pk=request.user.pk))
    if form.is_valid():
        form.save()
        messages.success(request, 'Your account was updated.')
        return see_other('/user/edit/')
    return page(request, 'users/profile_edit.html', {'form': form})


@login_required
def delete_user_profile(request):
    user = request.user
    if user.role == 'admin' and not User.objects.filter(role='admin').exclude(id=user.id).exists():
        messages.error(request, 'You are the only admin. Make someone else an admin before deleting your account.')
        return see_other('/user/edit/')
    logout(request)
    user.delete()
    messages.success(request, 'Your account was deleted.')
    return see_other('/')


user_profile = by_method(GET=view_user_profile, PUT=update_user_profile, DELETE=delete_user_profile)


@planner_required
@allow('GET')
def user_list(request):
    return render(request, 'users/list.html', {'users': User.objects.order_by('username')})


@admin_required
@allow('GET', 'POST')
def create_user(request):
    form = AdminCreateUserForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        new_user = form.save()
        messages.success(request, f'{new_user.username} was created as a {new_user.get_role_display().lower()}.')
        return see_other(f'/users/{new_user.id}/')
    return page(request, 'users/create.html', {'form': form})


@login_required
def view_user(request, user_id):
    profile_user = get_object_or_404(User, id=user_id)
    scores = with_rank(profile_user.scores.select_related('session__game')).order_by('-session__date')
    sessions_qs = Session.objects.select_related('game')
    if profile_user.role == 'player' and not profile_user.is_superuser:
        profile_sessions = sessions_qs.filter(attended_players=profile_user).order_by('-date', '-time')
        sessions_title = 'Joined sessions'
    else:
        profile_sessions = sessions_qs.filter(planner=profile_user).order_by('-date', '-time')
        sessions_title = 'Planned sessions'
    return render(request, 'users/detail.html', {
        'profile_user': profile_user,
        'scores': scores,
        'profile_sessions': profile_sessions,
        'sessions_title': sessions_title,
    })


def skill_form(request, profile_user, data=None):
    if is_admin(request.user):
        return AdminUserEditForm(data, instance=profile_user, current_user=request.user)
    return UserSkillForm(data, instance=profile_user)


@planner_required
def update_user(request, user_id):
    profile_user = get_object_or_404(User, id=user_id)
    form = skill_form(request, profile_user, body(request))
    if form.is_valid():
        saved = form.save()
        messages.success(request, f'{saved.username} was updated.')
        return see_other(f'/users/{saved.id}/')
    return page(request, 'users/edit.html', {'form': form, 'profile_user': profile_user})


@admin_required
def delete_user(request, user_id):
    target = get_object_or_404(User, id=user_id)
    if target == request.user:
        messages.error(request, 'Use your account page to delete your own account.')
    elif not can_manage_account(request.user, target):
        messages.error(request, 'Only a superuser can delete a superuser.')
    else:
        target.delete()
        messages.success(request, f'{target.username} was deleted.')
        return see_other('/users/')
    return see_other(f'/users/{target.id}/')


user_detail = by_method(GET=view_user, PUT=update_user, DELETE=delete_user)


@planner_required
@allow('GET')
def edit_user(request, user_id):
    profile_user = get_object_or_404(User, id=user_id)
    return render(request, 'users/edit.html', {'form': skill_form(request, profile_user), 'profile_user': profile_user})


@admin_required
def view_password_form(request, user_id):
    target = get_object_or_404(User, id=user_id)
    if not can_manage_account(request.user, target):
        messages.error(request, 'Only a superuser can change a superuser password.')
        return redirect(f'/users/{target.id}/')
    return render(request, 'users/password.html', {'form': SetPasswordForm(target), 'profile_user': target})


@admin_required
def update_password(request, user_id):
    target = get_object_or_404(User, id=user_id)
    if not can_manage_account(request.user, target):
        messages.error(request, 'Only a superuser can change a superuser password.')
        return see_other(f'/users/{target.id}/')
    form = SetPasswordForm(target, body(request))
    if form.is_valid():
        form.save()
        if target == request.user:
            update_session_auth_hash(request, target)
        messages.success(request, f'Password changed for {target.username}.')
        return see_other(f'/users/{target.id}/')
    return page(request, 'users/password.html', {'form': form, 'profile_user': target})


user_password = by_method(GET=view_password_form, PUT=update_password)
