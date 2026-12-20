from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('planner', 'Planner'),
        ('player', 'Player'),
    ]

    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='player')
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    skill = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    cheating_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    def __str__(self):
        return self.username


class Game(models.Model):
    TYPE_CHOICES = [
        ('board', 'Board'),
        ('qa', 'Qa'),
        ('card', 'Card'),
        ('sport', 'Sport'),
    ]

    name = models.CharField(max_length=100)
    game_type = models.CharField(max_length=50, choices=TYPE_CHOICES)
    max_players = models.IntegerField()
    rating = models.DecimalField(max_digits=3, decimal_places=1)

    def __str__(self):
        return self.name


class Session(models.Model):
    planner = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='planned_sessions',
    )
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='sessions')
    date = models.DateField()
    time = models.TimeField()
    location = models.CharField(max_length=100)
    notes = models.TextField(blank=True)
    attended_players = models.ManyToManyField(
        User,
        related_name='attended_sessions',
        blank=True,
    )

    class Meta:
        ordering = ['-date', '-time']

    def __str__(self):
        return f"{self.game.name} - {self.date} at {self.time}"


MAX_CHEATED_ROUNDS = 4


class Score(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='scores')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scores')
    points = models.IntegerField(default=0)
    cheated_rounds = models.PositiveSmallIntegerField(default=0)
    rounds_won = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['-points']
        constraints = [
            models.UniqueConstraint(
                fields=['session', 'user'],
                name='one_score_per_user_per_session',
            ),
        ]

    @property
    def disqualified(self):
        return self.cheated_rounds > MAX_CHEATED_ROUNDS

    def save(self, *args, **kwargs):
        if self.disqualified:
            self.points = 0
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username}: {self.points} points ({self.session})"
