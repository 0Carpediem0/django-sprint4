from django import forms

from .models import Comment, Post, User


class PostForm(forms.ModelForm):
    """Форма публикации."""

    class Meta:
        model = Post
        fields = ('title', 'text', 'pub_date', 'location', 'category', 'image')
        widgets = {
            'pub_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}
            ),
        }


class CommentForm(forms.ModelForm):
    """Форма комментария."""

    class Meta:
        model = Comment
        fields = ('text',)


class ProfileForm(forms.ModelForm):
    """Изменение данных профиля."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email')
