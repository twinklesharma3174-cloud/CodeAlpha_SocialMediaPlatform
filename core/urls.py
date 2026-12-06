from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup, name='signup'),

    path('settings/', views.settings_page, name='settings'),
    path('settings/edit-profile/', views.edit_profile, name='edit_profile'),
    path('settings/blocked/', views.blocked_accounts, name='blocked_accounts'),
    path('settings/password/', auth_views.PasswordChangeView.as_view(
        template_name='core/password_change.html',
        success_url=reverse_lazy('settings')), name='change_password'),

    path('u/<str:username>/', views.profile, name='profile'),
    path('u/<str:username>/<str:kind>/', views.follow_list, name='follow_list'),
    path('search/', views.search, name='search'),
    path('saved/', views.saved_posts, name='saved_posts'),
    path('notifications/', views.notifications, name='notifications'),

    path('like/<int:post_id>/', views.toggle_like, name='toggle_like'),
    path('save/<int:post_id>/', views.toggle_save, name='toggle_save'),
    path('comment/<int:post_id>/', views.add_comment, name='add_comment'),
    path('follow/<str:username>/', views.toggle_follow, name='toggle_follow'),
    path('block/<str:username>/', views.toggle_block, name='toggle_block'),

    path('post/delete/<int:post_id>/', views.delete_post, name='delete_post'),
    path('comment/delete/<int:comment_id>/', views.delete_comment, name='delete_comment'),

    path('story/add/', views.add_story, name='add_story'),
    path('story/create/', views.create_story, name='create_story'),
    path('story/delete/<int:story_id>/', views.delete_story, name='delete_story'),
    path('story/viewers/<int:story_id>/', views.story_viewers, name='story_viewers'),
    path('story/<str:username>/', views.view_story, name='view_story'),

    path('reels/', views.reels, name='reels'),
    path('reels/upload/', views.upload_reel, name='upload_reel'),
    path('reels/like/<int:reel_id>/', views.toggle_reel_like, name='toggle_reel_like'),
    path('reels/delete/<int:reel_id>/', views.delete_reel, name='delete_reel'),

    path('messages/', views.inbox, name='inbox'),
    path('messages/react/<int:msg_id>/', views.chat_react, name='chat_react'),
    path('messages/<str:username>/', views.chat, name='chat'),
    path('messages/<str:username>/send/', views.chat_send, name='chat_send'),
    path('messages/<str:username>/poll/', views.chat_poll, name='chat_poll'),

    path('share/targets/', views.share_targets, name='share_targets'),
    path('share/post/<int:post_id>/<str:username>/', views.share_post, name='share_post'),
    path('post/edit/<int:post_id>/', views.edit_post, name='edit_post'),
    path('post/likes/<int:post_id>/', views.post_likes, name='post_likes'),
    path('post/<int:post_id>/', views.post_detail, name='post_detail'),
    path('messages/unsend/<int:msg_id>/', views.chat_unsend, name='chat_unsend'),
    path('settings/delete-account/', views.delete_account, name='delete_account'),
    path('reels/comments/<int:reel_id>/', views.reel_comments, name='reel_comments'),
    path('reels/save/<int:reel_id>/', views.toggle_reel_save, name='toggle_reel_save'),
    path('reels/repost/<int:reel_id>/', views.toggle_reel_repost, name='toggle_reel_repost'),
    path('share/reel/<int:reel_id>/<str:username>/', views.share_reel, name='share_reel'),
    path('requests/', views.follow_requests, name='follow_requests'),
    path('requests/<int:req_id>/<str:action>/', views.answer_request, name='answer_request'),
    path('settings/private/', views.toggle_private, name='toggle_private'),
    path('mute/<str:username>/', views.toggle_mute, name='toggle_mute'),
    path('settings/archive/', views.story_archive, name='story_archive'),
    path('messages/<str:username>/typing/', views.chat_typing, name='chat_typing'),
    path('post/pin/<int:post_id>/', views.toggle_pin, name='toggle_pin'),
    path('highlights/create/', views.create_highlight, name='create_highlight'),
    path('highlights/delete/<int:hl_id>/', views.delete_highlight, name='delete_highlight'),
    path('highlights/<int:hl_id>/', views.view_highlight, name='view_highlight'),
    path('close-friends/', views.close_friends, name='close_friends'),
    path('close-friends/toggle/<str:username>/', views.toggle_close_friend, name='toggle_close_friend'),
    path('insights/', views.insights, name='insights'),
    path('mention/search/', views.mention_search, name='mention_search'),
    path('manifest.json', views.manifest, name='manifest'),
    path('sw.js', views.service_worker, name='service_worker'),
]