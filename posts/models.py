from django.db import models
from django.contrib.auth.models import User
from django.db.models import Sum
from django.urls import reverse


class Post(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def score(self):
        return self.votes.aggregate(
            total=models.Sum('value')
        )['total'] or 0

    def __str__(self):
        return self.title
    
    def user_vote(self, user):
        if not user.is_authenticated:
            return None

        vote = self.votes.filter(user=user).first()
        return vote.value if vote else None
    @property
    def score(self):
        return self.votes.aggregate(score=Sum("value"))["score"] or 0

class Vote(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="votes"
    )
    value = models.SmallIntegerField(default=0)

    class Meta:
        unique_together = ("user", "post")
        
class Notification(models.Model):
    user = models.ForeignKey(User, related_name='notifications', on_delete=models.CASCADE)
    post = models.ForeignKey('Post', on_delete=models.CASCADE, null=True, blank=True)
    comment = models.ForeignKey('comments.Comment', on_delete=models.CASCADE, null=True, blank=True)

    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_redirect_url(self):
        if self.comment:
            return reverse('post_detail', args=[self.comment.post.id]) + f"#comment-{self.comment.id}"
        if self.post:
            return reverse('post_detail', args=[self.post.id])
        return reverse('notifications_page')
