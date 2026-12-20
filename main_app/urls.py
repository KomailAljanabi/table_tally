from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup),
    path('dashboard/', views.dashboard),

    path('sessions/', views.sessions),
    path('sessions/create/', views.create_session),
    path('sessions/<int:session_id>/', views.session_detail),
    path('sessions/<int:session_id>/edit/', views.edit_session),
    path('sessions/<int:session_id>/attend/', views.attend_session),

    path('games/', views.games),
    path('games/create/', views.create_game),
    path('games/<int:game_id>/', views.game_detail),
    path('games/<int:game_id>/edit/', views.edit_game),

    path('leaderboard/', views.leaderboard),
    path('sessions/<int:session_id>/scores/add/', views.add_score),
    path('sessions/<int:session_id>/scores/<int:score_id>/', views.score_detail),
    path('sessions/<int:session_id>/scores/<int:score_id>/edit/', views.edit_score),

    path('user/', views.user_profile),
    path('user/edit/', views.edit_user_profile),
    path('users/', views.user_list),
    path('users/create/', views.create_user),
    path('users/<int:user_id>/', views.user_detail),
    path('users/<int:user_id>/edit/', views.edit_user),
    path('users/<int:user_id>/password/', views.user_password),
]
