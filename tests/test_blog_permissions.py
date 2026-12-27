from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from blog.models import Category, Comment, Post, User


class BlogPermissionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username='writer')
        cls.reader = User.objects.create_user(username='reader')
        cls.post = Post.objects.create(
            author=cls.author, title='Дневник', text='Новая запись',
            category=Category.objects.create(title='Путешествия', slug='trip'),
            pub_date=timezone.now() - timedelta(days=1),
        )

    def test_scheduled_post_visible_only_to_author(self):
        self.post.pub_date = timezone.now() + timedelta(days=1)
        self.post.save(update_fields=['pub_date'])
        detail = reverse('blog:post_detail', args=[self.post.pk])
        profile = reverse('blog:profile', args=[self.author.username])
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertNotContains(self.client.get(profile), self.post.title)
        self.client.force_login(self.author)
        self.assertContains(self.client.get(detail), self.post.text)
        self.assertContains(self.client.get(profile), self.post.title)
        self.assertNotContains(self.client.get(reverse('blog:index')),
                               self.post.title)

    def test_post_author_cannot_change_another_users_comment(self):
        comment = Comment.objects.create(
            post=self.post, author=self.reader, text='Спасибо за рассказ!'
        )
        self.client.force_login(self.author)
        for action in ('edit_comment', 'delete_comment'):
            with self.subTest(action=action):
                url = reverse(f'blog:{action}', args=[self.post.pk, comment.pk])
                response = self.client.post(url, {'text': 'Чужая правка'})
                self.assertEqual(response.status_code, 404)
                comment.refresh_from_db()
                self.assertEqual(comment.text, 'Спасибо за рассказ!')
                self.assertEqual(comment.author, self.reader)
