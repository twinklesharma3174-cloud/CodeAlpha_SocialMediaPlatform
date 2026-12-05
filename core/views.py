from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, Http404
from django.urls import reverse
from django.views.decorators.http import require_POST
from .forms import StyledSignUpForm, ProfileForm, PostForm
from .models import Post, Like, Comment, Follow, Block, Story, StoryView, Reel, ReelLike, Message, Notification, SavedPost, ReelComment, ReelSave, ReelRepost, FollowRequest,  Mute
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from django.core.cache import cache


def signup(request):
    if request.method == 'POST':
        form = StyledSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = StyledSignUpForm()
    return render(request, 'registration/signup.html', {'form': form})


def hidden_user_ids(user):
    blocked_by_me = set(Block.objects.filter(blocker=user).values_list('blocked_id', flat=True))
    blocked_me = set(Block.objects.filter(blocked=user).values_list('blocker_id', flat=True))
    return blocked_by_me | blocked_me


@login_required
def home(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            return redirect('home')
    else:
        form = PostForm()

    hidden = hidden_user_ids(request.user) | private_hidden_ids(request.user)
    hidden = hidden | set(Mute.objects.filter(user=request.user).values_list('muted_id', flat=True))
    posts = (Post.objects
             .select_related('author__profile')
             .prefetch_related('comments__author')
             .exclude(author_id__in=hidden))

    liked_ids = set(Like.objects.filter(user=request.user).values_list('post_id', flat=True))
    saved_ids = set(SavedPost.objects.filter(user=request.user).values_list('post_id', flat=True))
    following_ids = set(Follow.objects.filter(follower=request.user).values_list('following_id', flat=True))

    cutoff = timezone.now() - timedelta(hours=24)
    my_story = Story.objects.filter(author=request.user, created_at__gte=cutoff).exists()
    story_users = (User.objects
                   .filter(id__in=following_ids, stories__created_at__gte=cutoff)
                   .exclude(id__in=hidden)
                   .select_related('profile')
                   .distinct())

    return render(request, 'core/home.html', {
        'form': form,
        'posts': posts,
        'liked_ids': liked_ids,
        'saved_ids': saved_ids,
        'following_ids': following_ids,
        'my_story': my_story,
        'story_users': story_users,
    })


@login_required
def settings_page(request):
    return render(request, 'core/settings.html')


@login_required
def edit_profile(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect('settings')
    else:
        form = ProfileForm(instance=profile)
    return render(request, 'core/edit_profile.html', {'form': form})


@login_required
def profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    me = request.user
    if Block.objects.filter(blocker=profile_user, blocked=me).exists():
        raise Http404
    is_blocked = Block.objects.filter(blocker=me, blocked=profile_user).exists()
    is_following = Follow.objects.filter(follower=me, following=profile_user).exists()
    requested = FollowRequest.objects.filter(requester=me, target=profile_user).exists()
    locked = profile_user.profile.is_private and not is_following and profile_user != me

    posts = [] if locked else profile_user.posts.all()
    user_reels = [] if locked else profile_user.reels.all()
    saved = []
    if profile_user == me:
        saved = [s.post for s in SavedPost.objects.filter(user=me).select_related('post__author')]

    return render(request, 'core/profile.html', {
        'profile_user': profile_user,
        'posts': posts,
        'user_reels': user_reels,
        'saved': saved,
        'post_count': profile_user.posts.count(),
        'followers_count': profile_user.followers.count(),
        'following_count': profile_user.following.count(),
        'is_following': is_following,
        'requested': requested,
        'is_blocked': is_blocked,
        'locked': locked,
        'is_muted': Mute.objects.filter(user=me, muted=profile_user).exists(),
    })

@login_required
@require_POST
def toggle_like(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()
        liked = False
        Notification.objects.filter(recipient=post.author, actor=request.user, kind='like', post=post).delete()
    else:
        liked = True
        if post.author != request.user:
            Notification.objects.get_or_create(recipient=post.author, actor=request.user, kind='like', post=post)
    return JsonResponse({'liked': liked, 'count': post.likes.count()})

@login_required
@require_POST
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    text = request.POST.get('text', '').strip()
    if not text:
        return JsonResponse({'error': 'empty'}, status=400)
    comment = Comment.objects.create(post=post, author=request.user, text=text[:500])
    if post.author != request.user:
        Notification.objects.create(recipient=post.author, actor=request.user, kind='comment', post=post)
    return JsonResponse({
        'username': request.user.username,
        'url': reverse('profile', args=[request.user.username]),
        'text': comment.text,
        'count': post.comments.count(),
    })
@login_required
@require_POST
def toggle_follow(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        return JsonResponse({'error': 'self'}, status=400)
    existing = Follow.objects.filter(follower=request.user, following=target)
    pending = FollowRequest.objects.filter(requester=request.user, target=target)
    if existing.exists():
        existing.delete()
        Notification.objects.filter(recipient=target, actor=request.user, kind='follow').delete()
        state = 'none'
    elif pending.exists():
        pending.delete()
        Notification.objects.filter(recipient=target, actor=request.user, kind='request').delete()
        state = 'none'
    elif target.profile.is_private:
        FollowRequest.objects.create(requester=request.user, target=target)
        Notification.objects.get_or_create(recipient=target, actor=request.user, kind='request')
        state = 'requested'
    else:
        Follow.objects.create(follower=request.user, following=target)
        Notification.objects.get_or_create(recipient=target, actor=request.user, kind='follow')
        state = 'following'
    return JsonResponse({
        'following': state == 'following',
        'requested': state == 'requested',
        'followers': target.followers.count(),
    })
@login_required
def search(request):
    query = request.GET.get('q', '').strip()
    base_hidden = hidden_user_ids(request.user)
    post_hidden = base_hidden | private_hidden_ids(request.user)
    results, explore, tag_posts = [], [], []
    is_tag = query.startswith('#') and len(query) > 1
    if is_tag:
        tag_posts = (Post.objects.select_related('author')
                     .exclude(author_id__in=post_hidden)
                     .filter(content__icontains=query)[:60])
    elif query:
        results = (User.objects.filter(username__icontains=query)
                   .exclude(id__in=base_hidden)
                   .select_related('profile')[:20])
    else:
        explore = (Post.objects.select_related('author')
                   .exclude(author_id__in=post_hidden)
                   .exclude(image='').exclude(image__isnull=True)[:30])
    following_ids = set(Follow.objects.filter(follower=request.user).values_list('following_id', flat=True))
    return render(request, 'core/search.html', {
        'query': query, 'is_tag': is_tag, 'results': results,
        'explore': explore, 'tag_posts': tag_posts, 'following_ids': following_ids,
    })
@login_required
@require_POST
def toggle_block(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        return JsonResponse({'error': 'self'}, status=400)
    block, created = Block.objects.get_or_create(blocker=request.user, blocked=target)
    if not created:
        block.delete()
        blocked = False
    else:
        Follow.objects.filter(follower=request.user, following=target).delete()
        Follow.objects.filter(follower=target, following=request.user).delete()
        blocked = True
    return JsonResponse({'blocked': blocked})
@login_required
def blocked_accounts(request):
    blocks = Block.objects.filter(blocker=request.user).select_related('blocked__profile')
    return render(request, 'core/blocked.html', {'blocks': blocks})

@login_required
@require_POST
def add_story(request):
    media = request.FILES.get('media')
    if media:
        Story.objects.create(author=request.user, media=media)
    return redirect('home')
@login_required
def view_story(request, username):
    owner = get_object_or_404(User, username=username)
    if owner.id in hidden_user_ids(request.user):
        raise Http404
    cutoff = timezone.now() - timedelta(hours=24)
    stories = Story.objects.filter(author=owner, created_at__gte=cutoff)
    if not stories.exists():
        return redirect('home')

    is_owner = (owner == request.user)
    items = []
    for s in stories:
        if not is_owner:
            StoryView.objects.get_or_create(story=s, viewer=request.user)
        name = s.media.name.lower()
        items.append({
            'id': s.id,
            'url': s.media.url,
            'is_video': name.endswith(('.mp4', '.webm', '.mov', '.ogg')),
            'created_at': s.created_at,
            'view_count': s.views.count() if is_owner else 0,
        })
    return render(request, 'core/story_view.html', {
        'owner': owner,
        'items': items,
        'is_owner': is_owner,
    })
@login_required
def story_viewers(request, story_id):
    story = get_object_or_404(Story, id=story_id, author=request.user)
    viewers = []
    for v in story.views.select_related('viewer__profile'):
        avatar = v.viewer.profile.avatar
        viewers.append({
            'username': v.viewer.username,
            'url': reverse('profile', args=[v.viewer.username]),
            'avatar': avatar.url if avatar else '',
        })
    return JsonResponse({'count': len(viewers), 'viewers': viewers})
@login_required
def reels(request):
    hidden = hidden_user_ids(request.user) | private_hidden_ids(request.user)
    reel_list = (Reel.objects.select_related('author__profile')
                 .exclude(author_id__in=hidden))
    liked_ids = set(ReelLike.objects.filter(user=request.user).values_list('reel_id', flat=True))
    saved_ids = set(ReelSave.objects.filter(user=request.user).values_list('reel_id', flat=True))
    reposted_ids = set(ReelRepost.objects.filter(user=request.user).values_list('reel_id', flat=True))
    return render(request, 'core/reels.html', {
        'reels': reel_list, 'liked_ids': liked_ids,
        'saved_ids': saved_ids, 'reposted_ids': reposted_ids,
    })


@login_required
@require_POST
def upload_reel(request):
    video = request.FILES.get('video')
    caption = request.POST.get('caption', '').strip()[:300]
    if video:
        Reel.objects.create(author=request.user, video=video, caption=caption)
    return redirect('reels')


@login_required
@require_POST
def toggle_reel_like(request, reel_id):
    reel = get_object_or_404(Reel, id=reel_id)
    like, created = ReelLike.objects.get_or_create(reel=reel, user=request.user)
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
    return JsonResponse({'liked': liked, 'count': reel.likes.count()})
@login_required
def create_story(request):
    return render(request, 'core/story_create.html')
@login_required
@require_POST
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, user=request.user)
    post.delete()
    return redirect(request.POST.get('next') or 'feed')

@login_required
@require_POST
def delete_story(request, story_id):
    story = get_object_or_404(Story, id=story_id, user=request.user)
    story.delete()
    return redirect(request.POST.get('next') or 'feed')

@login_required
@require_POST
def delete_reel(request, reel_id):
    reel = get_object_or_404(Reel, id=reel_id, user=request.user)
    reel.delete()
    return redirect(request.POST.get('next') or 'reels')
@login_required
@require_POST
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, author=request.user)
    if post.image:
        post.image.delete(save=False)
    post.delete()
    return JsonResponse({'deleted': True})


@login_required
@require_POST
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)
    if request.user != comment.author and request.user != comment.post.author:
        raise Http404
    post = comment.post
    comment.delete()
    return JsonResponse({'deleted': True, 'count': post.comments.count()})


@login_required
@require_POST
def delete_story(request, story_id):
    story = get_object_or_404(Story, id=story_id, author=request.user)
    story.media.delete(save=False)
    story.delete()
    return JsonResponse({'deleted': True})


@login_required
@require_POST
def delete_reel(request, reel_id):
    reel = get_object_or_404(Reel, id=reel_id, author=request.user)
    reel.video.delete(save=False)
    reel.delete()
    return JsonResponse({'deleted': True})
def _msg_json(m, me):
    reply = None
    if m.reply_to:
        reply = {'text': m.reply_to.text[:80] or 'a post', 'mine': m.reply_to.sender_id == me.id}
    post = None
    sp = getattr(m, 'shared_post', None)
    if sp:
        post = {
            'id': sp.id,
            'author': sp.author.username,
            'image': sp.image.url if sp.image else '',
            'text': sp.content[:80],
        }
    reel = None
    sr = getattr(m, 'shared_reel', None)
    if sr:
        reel = {'id': sr.id, 'author': sr.author.username, 'caption': sr.caption[:80]}
    return {
        'id': m.id,
        'mine': m.sender_id == me.id,
        'text': m.text,
        'hearted': m.hearted,
        'read': m.is_read,
        'reply': reply,
        'post': post,
        'reel': reel,
        'time': timezone.localtime(m.created_at).strftime('%I:%M %p'),
    }


@login_required
def inbox(request):
    me = request.user
    hidden = hidden_user_ids(me)
    msgs = (Message.objects
            .filter(Q(sender=me) | Q(recipient=me))
            .select_related('sender__profile', 'recipient__profile')
            .order_by('-created_at'))
    seen = {}
    for m in msgs:
        other = m.recipient if m.sender_id == me.id else m.sender
        if other.id in hidden or other.id in seen:
            continue
        seen[other.id] = {'user': other, 'last': m, 'unread': 0, 'mine': m.sender_id == me.id}
    for m in Message.objects.filter(recipient=me, is_read=False):
        if m.sender_id in seen:
            seen[m.sender_id]['unread'] += 1
    following = (User.objects
                 .filter(followers__follower=me)
                 .exclude(id__in=hidden)
                 .select_related('profile')[:12])
    return render(request, 'core/inbox.html', {'convos': list(seen.values()), 'following': following})


@login_required
def chat(request, username):
    other = get_object_or_404(User, username=username)
    if other == request.user or other.id in hidden_user_ids(request.user):
        raise Http404
    Message.objects.filter(sender=other, recipient=request.user, is_read=False).update(is_read=True)
    return render(request, 'core/chat.html', {'other': other})


@login_required
def chat_poll(request, username):
    other = get_object_or_404(User, username=username)
    me = request.user
    Message.objects.filter(sender=other, recipient=me, is_read=False).update(is_read=True)
    qs = (Message.objects
          .filter(Q(sender=me, recipient=other) | Q(sender=other, recipient=me))
          .select_related('reply_to')
          .order_by('-created_at')[:150])
    data = [_msg_json(m, me) for m in reversed(list(qs))]
    typing = bool(cache.get('typing:%s:%s' % (other.id, me.id)))
    return JsonResponse({'messages': data, 'typing': typing})


@login_required
@require_POST
def chat_send(request, username):
    other = get_object_or_404(User, username=username)
    if other == request.user or other.id in hidden_user_ids(request.user):
        raise Http404
    text = request.POST.get('text', '').strip()
    if not text:
        return JsonResponse({'error': 'empty'}, status=400)
    reply_to = None
    rid = request.POST.get('reply_to', '')
    if rid.isdigit():
        reply_to = (Message.objects.filter(id=int(rid))
                    .filter(Q(sender=request.user, recipient=other) | Q(sender=other, recipient=request.user))
                    .first())
    Message.objects.create(sender=request.user, recipient=other, text=text[:1000], reply_to=reply_to)
    return JsonResponse({'ok': True})


@login_required
@require_POST
def chat_react(request, msg_id):
    m = get_object_or_404(Message, id=msg_id)
    if request.user.id not in (m.sender_id, m.recipient_id):
        raise Http404
    m.hearted = not m.hearted
    m.save(update_fields=['hearted'])
    return JsonResponse({'hearted': m.hearted})
@login_required
def share_targets(request):
    hidden = hidden_user_ids(request.user)
    people = (User.objects
              .filter(followers__follower=request.user)
              .exclude(id__in=hidden)
              .select_related('profile'))
    data = []
    for p in people:
        av = p.profile.avatar
        data.append({'username': p.username, 'avatar': av.url if av else ''})
    return JsonResponse({'people': data})


@login_required
@require_POST
def share_post(request, post_id, username):
    post = get_object_or_404(Post, id=post_id)
    other = get_object_or_404(User, username=username)
    if other == request.user or other.id in hidden_user_ids(request.user):
        raise Http404
    Message.objects.create(sender=request.user, recipient=other, text='', shared_post=post)
    return JsonResponse({'ok': True})
@login_required
def notifications(request):
    hidden = hidden_user_ids(request.user)
    items = list(Notification.objects
                 .filter(recipient=request.user)
                 .exclude(actor_id__in=hidden)
                 .select_related('actor__profile', 'post')[:60])
    unread_ids = [n.id for n in items if not n.is_read]
    for n in items:
        n.was_new = not n.is_read
    Notification.objects.filter(id__in=unread_ids).update(is_read=True)
    following_ids = set(Follow.objects.filter(follower=request.user).values_list('following_id', flat=True))
    return render(request, 'core/notifications.html', {'items': items, 'following_ids': following_ids})
@login_required
@require_POST
def toggle_save(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    obj, created = SavedPost.objects.get_or_create(user=request.user, post=post)
    if not created:
        obj.delete()
    return JsonResponse({'saved': created})


@login_required
def saved_posts(request):
    hidden = hidden_user_ids(request.user)
    items = SavedPost.objects.filter(user=request.user).select_related('post__author')
    posts = [s.post for s in items if s.post.author_id not in hidden]
    return render(request, 'core/saved.html', {'posts': posts})


@login_required
def follow_list(request, username, kind):
    if kind not in ('followers', 'following'):
        raise Http404
    profile_user = get_object_or_404(User, username=username)
    hidden = hidden_user_ids(request.user)
    if profile_user.id in hidden:
        raise Http404
    if kind == 'followers':
        people = User.objects.filter(following__following=profile_user)
    else:
        people = User.objects.filter(followers__follower=profile_user)
    people = people.exclude(id__in=hidden).select_related('profile').distinct()
    following_ids = set(Follow.objects.filter(follower=request.user).values_list('following_id', flat=True))
    return render(request, 'core/follow_list.html', {
        'profile_user': profile_user,
        'kind': kind,
        'people': people,
        'following_ids': following_ids,
    })
@login_required
@require_POST
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id, author=request.user)
    content = request.POST.get('content', '').strip()[:1000]
    if not content and not post.image:
        return JsonResponse({'error': 'empty'}, status=400)
    post.content = content
    post.save(update_fields=['content'])
    return JsonResponse({'content': post.content})


@login_required
def post_likes(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    hidden = hidden_user_ids(request.user)
    people = []
    for l in post.likes.select_related('user__profile').exclude(user_id__in=hidden):
        av = l.user.profile.avatar
        people.append({
            'username': l.user.username,
            'avatar': av.url if av else '',
            'url': reverse('profile', args=[l.user.username]),
        })
    return JsonResponse({'people': people})


@login_required
def post_detail(request, post_id):
    post = get_object_or_404(Post.objects.select_related('author__profile'), id=post_id)
    if post.author_id in (hidden_user_ids(request.user) | private_hidden_ids(request.user)):
        raise Http404
    return render(request, 'core/post_detail.html', {
        'post': post,
        'liked': Like.objects.filter(post=post, user=request.user).exists(),
        'comments': post.comments.select_related('author'),
    })


@login_required
@require_POST
def chat_unsend(request, msg_id):
    m = get_object_or_404(Message, id=msg_id, sender=request.user)
    m.delete()
    return JsonResponse({'deleted': True})


@login_required
def delete_account(request):
    error = ''
    if request.method == 'POST':
        if request.user.check_password(request.POST.get('password', '')):
            user = request.user
            logout(request)
            user.delete()
            return redirect('login')
        error = 'Wrong password. Please try again.'
    return render(request, 'core/delete_account.html', {'error': error})
@login_required
def reel_comments(request, reel_id):
    reel = get_object_or_404(Reel, id=reel_id)
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if not text:
            return JsonResponse({'error': 'empty'}, status=400)
        ReelComment.objects.create(reel=reel, author=request.user, text=text[:500])
    hidden = hidden_user_ids(request.user)
    items = []
    for c in reel.comments.select_related('author__profile').exclude(author_id__in=hidden):
        av = c.author.profile.avatar
        items.append({
            'username': c.author.username,
            'avatar': av.url if av else '',
            'url': reverse('profile', args=[c.author.username]),
            'text': c.text,
        })
    return JsonResponse({'comments': items, 'count': len(items)})


@login_required
@require_POST
def toggle_reel_save(request, reel_id):
    reel = get_object_or_404(Reel, id=reel_id)
    obj, created = ReelSave.objects.get_or_create(user=request.user, reel=reel)
    if not created:
        obj.delete()
    return JsonResponse({'saved': created})


@login_required
@require_POST
def toggle_reel_repost(request, reel_id):
    reel = get_object_or_404(Reel, id=reel_id)
    obj, created = ReelRepost.objects.get_or_create(user=request.user, reel=reel)
    if not created:
        obj.delete()
    return JsonResponse({'reposted': created, 'count': reel.reposts.count()})


@login_required
@require_POST
def share_reel(request, reel_id, username):
    reel = get_object_or_404(Reel, id=reel_id)
    other = get_object_or_404(User, username=username)
    if other == request.user or other.id in hidden_user_ids(request.user):
        raise Http404
    Message.objects.create(sender=request.user, recipient=other, text='', shared_reel=reel)
    return JsonResponse({'ok': True})
def private_hidden_ids(user):
    followed = set(Follow.objects.filter(follower=user).values_list('following_id', flat=True))
    qs = (User.objects.filter(profile__is_private=True)
          .exclude(id=user.id).exclude(id__in=followed))
    return set(qs.values_list('id', flat=True))
@login_required
def follow_requests(request):
    reqs = FollowRequest.objects.filter(target=request.user).select_related('requester__profile')
    return render(request, 'core/follow_requests.html', {'reqs': reqs})


@login_required
@require_POST
def answer_request(request, req_id, action):
    if action not in ('accept', 'decline'):
        raise Http404
    fr = get_object_or_404(FollowRequest, id=req_id, target=request.user)
    if action == 'accept':
        Follow.objects.get_or_create(follower=fr.requester, following=request.user)
        Notification.objects.get_or_create(recipient=request.user, actor=fr.requester, kind='follow')
        Notification.objects.get_or_create(recipient=fr.requester, actor=request.user, kind='accepted')
    Notification.objects.filter(recipient=request.user, actor=fr.requester, kind='request').delete()
    fr.delete()
    return JsonResponse({'done': True})


@login_required
@require_POST
def toggle_private(request):
    p = request.user.profile
    p.is_private = not p.is_private
    p.save(update_fields=['is_private'])
    return JsonResponse({'private': p.is_private})
@login_required
@require_POST
def toggle_mute(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        return JsonResponse({'error': 'self'}, status=400)
    obj, created = Mute.objects.get_or_create(user=request.user, muted=target)
    if not created:
        obj.delete()
    return JsonResponse({'muted': created})


@login_required
def story_archive(request):
    items = []
    for s in Story.objects.filter(author=request.user).order_by('-created_at'):
        items.append({
            'id': s.id,
            'url': s.media.url,
            'is_video': s.media.name.lower().endswith(('.mp4', '.webm', '.mov', '.ogg')),
            'date': s.created_at,
            'views': s.views.count(),
        })
    return render(request, 'core/story_archive.html', {'items': items})


@login_required
@require_POST
def chat_typing(request, username):
    other = get_object_or_404(User, username=username)
    cache.set('typing:%s:%s' % (request.user.id, other.id), 1, 4)
    return JsonResponse({'ok': True})