from django.shortcuts import render, get_object_or_404, redirect
from comments.models import Comment
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db.models import Sum
from django.contrib.auth.decorators import login_required
from .models import Vote, Post, Notification
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.urls import reverse


def post_list(request):
    posts = Post.objects.all()

    user_votes = {}

    if request.user.is_authenticated:
        votes = Vote.objects.filter(user=request.user)
        user_votes = {vote.post_id: vote.value for vote in votes}

    return render(request, 'posts/post_list.html', {
        'posts': posts,
        'user_votes': user_votes
    })

def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == 'POST' and request.user.is_authenticated:
        parent_id = request.POST.get('parent_id')

        comment = Comment.objects.create(
            post=post,
            author=request.user,
            content=request.POST['content'],
            parent_id=parent_id if parent_id else None
        )

        # 🔔 Notify post owner (if top-level comment)
        if not comment.parent and post.author != request.user:
            Notification.objects.create(
                user=post.author,
                post=post,
                message=f"{request.user.username} commented on your post."
            )

        # 🔔 Notify parent comment author (if reply)
        if comment.parent and comment.parent.author != request.user:
            Notification.objects.create(
                user=comment.parent.author,
                post=post,
                comment=comment,
                message=f"{request.user.username} replied to your comment."
            )

        # ✅ ALWAYS redirect after POST
        return redirect('post_detail', post_id=post.id)

    # Fetch comments properly
    comments = Comment.objects.filter(post=post, parent__isnull=True)

    return render(request, 'posts/post_detail.html', {
        'post': post,
        'comments': comments
    })


def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        if User.objects.filter(username=username).exists():
            return render(request, 'posts/register.html', {
                'error': 'Username already exists'
            })

        user = User.objects.create_user(username=username, password=password)
        login(request, user)
        return redirect('post_list')

    return render(request, 'posts/register.html')
    
def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        user = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            return redirect('post_list')

        return render(request, 'posts/login.html', {
            'error': 'Invalid credentials'
        })

    return render(request, 'posts/login.html')

def user_logout(request):
    logout(request)
    return redirect('post_list')

@login_required
def vote(request, post_id, action):
    if request.method != "POST":
        return JsonResponse({'success': False, 'error': 'POST required'}, status=400)

    post = Post.objects.get(id=post_id)
    vote_obj, created = Vote.objects.get_or_create(user=request.user, post=post)

    if action == 'up':
        vote_obj.value = 1 if vote_obj.value != 1 else 0
    elif action == 'down':
        vote_obj.value = -1 if vote_obj.value != -1 else 0
    vote_obj.save()

    total_score = post.votes.aggregate(total=Sum('value'))['total'] or 0

    return JsonResponse({
        'success': True,
        'score': total_score,
        'user_vote': vote_obj.value
    })

@login_required
def create_post(request):
    if request.method == 'POST':
        title = request.POST['title']
        content = request.POST['content']

        Post.objects.create(
            title=title,
            content=content,
            author=request.user
        )

        return redirect('post_list')

    return render(request, 'posts/create_post.html')

def user_profile(request, username):
    profile_user = get_object_or_404(User, username=username)

    posts = Post.objects.filter(author=profile_user)

    karma = Vote.objects.filter(
        post__author=profile_user
    ).aggregate(total=Sum('value'))['total'] or 0

    return render(request, 'posts/user_profile.html', {
        'profile_user': profile_user,
        'posts': posts,
        'karma': karma
    })

@login_required
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(
        request.user.notifications,
        id=notification_id
    )

    notification.is_read = True
    notification.save()

    return redirect(notification.get_redirect_url())

@login_required
def get_notifications(request):
    notifications = request.user.notifications.order_by('-created_at')[:5]

    data = []

    for notification in notifications:
        data.append({
            "id": notification.id,
            "message": notification.message,
            "is_read": notification.is_read,
            "created_at": notification.created_at.strftime("%Y-%m-%d %H:%M"),
            "url": reverse('mark_notification', args=[notification.id]),
        })

    return JsonResponse({"notifications": data})

@login_required
def notifications_page(request):
    notifications = request.user.notifications.order_by('-created_at')

    paginator = Paginator(notifications, 10)  # 10 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'posts/notifications.html', {
        'page_obj': page_obj
    })
    
from django.http import JsonResponse

@login_required
def mark_notification_read(request, notification_id):
    if request.method == "POST":
        notification = get_object_or_404(
            request.user.notifications,
            id=notification_id
        )

        notification.is_read = True
        notification.save()

        return JsonResponse({
            "success": True,
            "redirect_url": notification.get_redirect_url()
        })

    return JsonResponse({"success": False}, status=400)