from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import Game, Score, Session, User


class SignUpForm(UserCreationForm):

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'age', 'description')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'age', 'description')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class AdminCreateUserForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'age', 'description', 'role')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class UserSkillForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('skill', 'cheating_percentage')


class AdminUserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('role', 'skill', 'cheating_percentage')

    def __init__(self, *args, current_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if current_user is not None and self.instance.pk == current_user.pk:
            self.fields['role'].disabled = True


class GameForm(forms.ModelForm):
    class Meta:
        model = Game
        fields = ('name', 'game_type', 'max_players', 'rating')

    def clean_max_players(self):
        max_players = self.cleaned_data['max_players']
        if max_players < 1:
            raise forms.ValidationError('A game needs at least 1 player.')
        return max_players

    def clean_rating(self):
        rating = self.cleaned_data['rating']
        if rating < 0 or rating > 10:
            raise forms.ValidationError('Rating must be between 0 and 10.')
        return rating


class SessionForm(forms.ModelForm):
    class Meta:
        model = Session
        fields = ('game', 'date', 'time', 'location', 'notes')
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        game = cleaned_data.get('game')
        date = cleaned_data.get('date')
        time = cleaned_data.get('time')

        if game and self.instance.pk and self.instance.attended_players.count() > game.max_players:
            self.add_error(
                'game',
                f'{game.name} supports at most {game.max_players} players and this session already has more.',
            )

        schedule_changed = not self.instance.pk or 'date' in self.changed_data or 'time' in self.changed_data
        if date and schedule_changed:
            now = timezone.localtime()
            if date < now.date():
                self.add_error('date', 'Sessions must be booked for today or a later date.')
            elif date == now.date() and time and time < now.time():
                self.add_error('time', 'That time has already passed today.')
        return cleaned_data


class ScoreForm(forms.ModelForm):
    class Meta:
        model = Score
        fields = ('user', 'points', 'rounds_won', 'cheated_rounds')

    def __init__(self, *args, session=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.session = session
        if session is not None:
            attendees = session.attended_players.all()
            self.fields['user'].queryset = attendees

    def clean_user(self):
        user = self.cleaned_data['user']
        if self.session is not None:
            already_scored = Score.objects.filter(session=self.session, user=user)
            if self.instance.pk:
                already_scored = already_scored.exclude(pk=self.instance.pk)
            if already_scored.exists():
                raise forms.ValidationError(
                    f'{user.username} already has a score in this session.'
                )
        return user
