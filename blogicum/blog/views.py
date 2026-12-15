from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post, User


def visible_posts(user=None):
    """Показать опубликованные записи и все записи указанного автора."""
    condition = Q(
        is_published=True,
        category__is_published=True,
        pub_date__lte=timezone.now(),
    )
    if user and user.is_authenticated:
        condition |= Q(author=user)
    return Post.objects.filter(condition).select_related(
        'author', 'category', 'location'
    )


def paginate(request, posts):
    """Вернуть страницу с публикациями и числом комментариев."""
    posts = posts.annotate(comment_count=Count('comments')).order_by(
        '-pub_date', '-pk'
    )
    return Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))


def index(request):
    """Показать последние публикации."""
    return render(request, 'blog/index.html', {
        'page_obj': paginate(request, visible_posts()),
    })


def category_posts(request, category_slug):
    """Показать публикации категории."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    posts = visible_posts().filter(category=category)
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginate(request, posts),
    })


def profile(request, username):
    """Показать профиль и публикации пользователя."""
    author = get_object_or_404(User, username=username)
    posts = visible_posts(request.user).filter(author=author)
    return render(request, 'blog/profile.html', {
        'profile': author,
        'page_obj': paginate(request, posts),
    })


@login_required
def edit_profile(request):
    """Изменить свой профиль."""
    form = ProfileForm(request.POST or None, instance=request.user)
    if form.is_valid():
        user = form.save()
        return redirect('blog:profile', username=user.username)
    return render(request, 'blog/user.html', {'form': form})


def post_detail(request, post_id):
    """Показать публикацию с комментариями."""
    post = get_object_or_404(visible_posts(request.user), pk=post_id)
    return render_detail(request, post, CommentForm())


def render_detail(request, post, form):
    """Вывести страницу поста с формой комментария."""
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author'),
    })


@login_required
def create_post(request):
    """Создать публикацию."""
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.instance.author = request.user
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


def edit_post(request, post_id):
    """Изменить свою публикацию."""
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    """Удалить публикацию после подтверждения."""
    post = get_object_or_404(Post, pk=post_id, author=request.user)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    form = PostForm(instance=post)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_POST
def add_comment(request, post_id):
    """Добавить комментарий."""
    post = get_object_or_404(visible_posts(request.user), pk=post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        form.instance.author = request.user
        form.instance.post = post
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_detail(request, post, form)


def get_own_comment(request, post_id, comment_id):
    """Найти свой комментарий к указанному посту."""
    return get_object_or_404(
        Comment, pk=comment_id, post_id=post_id, author=request.user
    )


@login_required
def edit_comment(request, post_id, comment_id):
    """Изменить свой комментарий."""
    comment = get_own_comment(request, post_id, comment_id)
    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': form,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    """Удалить свой комментарий после подтверждения."""
    comment = get_own_comment(request, post_id, comment_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
