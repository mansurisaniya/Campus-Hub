from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Event


def make_event(title, status='Published', category='Seminar', days_from_now=5, duration_hours=2):
    """Create a valid Event starting `days_from_now` days away (negative = past)."""
    start = timezone.now() + timedelta(days=days_from_now)
    return Event.objects.create(
        title=title,
        description=f"Description for {title}",
        category=category,
        venue="Main Auditorium",
        start_datetime=start,
        end_datetime=start + timedelta(hours=duration_hours),
        status=status,
    )


class EventListViewTests(TestCase):
    def setUp(self):
        self.url = reverse('events:event_list')
        self.upcoming = make_event("Upcoming Seminar", days_from_now=5)
        self.past = make_event("Past Workshop", category='Workshop', days_from_now=-10)
        self.draft = make_event("Draft Event", status='Draft')
        self.cancelled = make_event("Cancelled Event", status='Cancelled')

    def test_list_is_publicly_accessible(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'events/event_list.html')

    def test_published_events_are_listed(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Upcoming Seminar")
        self.assertContains(response, "Past Workshop")

    def test_draft_and_cancelled_events_not_listed(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, "Draft Event")
        self.assertNotContains(response, "Cancelled Event")
        self.assertNotIn(self.draft, response.context['upcoming_events'])
        self.assertNotIn(self.cancelled, response.context['past_events'])

    def test_upcoming_and_past_are_split(self):
        response = self.client.get(self.url)
        self.assertEqual(list(response.context['upcoming_events']), [self.upcoming])
        self.assertEqual(list(response.context['past_events']), [self.past])

    def test_ongoing_event_counts_as_upcoming(self):
        ongoing = make_event("Ongoing Fest", days_from_now=0, duration_hours=3)
        # Shift start into the past so the event is in progress right now.
        Event.objects.filter(pk=ongoing.pk).update(
            start_datetime=timezone.now() - timedelta(hours=1),
            end_datetime=timezone.now() + timedelta(hours=2),
        )
        response = self.client.get(self.url)
        self.assertIn(ongoing, response.context['upcoming_events'])
        self.assertNotIn(ongoing, response.context['past_events'])

    def test_upcoming_sorted_soonest_first_and_past_most_recent_first(self):
        later = make_event("Later Event", days_from_now=20)
        old = make_event("Very Old Event", days_from_now=-40)
        response = self.client.get(self.url)
        self.assertEqual(list(response.context['upcoming_events']), [self.upcoming, later])
        self.assertEqual(list(response.context['past_events']), [self.past, old])

    def test_category_filter_limits_results(self):
        make_event("Tech Talk", category='Technical', days_from_now=7)
        response = self.client.get(self.url, {'category': 'Technical'})
        self.assertEqual(response.context['selected_category'], 'Technical')
        titles = [e.title for e in response.context['upcoming_events']]
        self.assertEqual(titles, ["Tech Talk"])
        self.assertEqual(list(response.context['past_events']), [])

    def test_category_filter_applies_to_past_events(self):
        response = self.client.get(self.url, {'category': 'Workshop'})
        self.assertEqual(list(response.context['upcoming_events']), [])
        self.assertEqual(list(response.context['past_events']), [self.past])

    def test_unknown_category_shows_empty_state(self):
        response = self.client.get(self.url, {'category': 'Nonexistent'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['upcoming_events']), [])
        self.assertContains(response, "No Upcoming Events")

    def test_empty_state_when_no_published_events(self):
        Event.objects.all().delete()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No Upcoming Events")

    def test_category_choices_in_context(self):
        response = self.client.get(self.url)
        self.assertEqual(response.context['category_choices'], Event.CATEGORY_CHOICES)


class EventDetailViewTests(TestCase):
    def setUp(self):
        self.published = make_event("Published Detail Event", days_from_now=3)
        self.past = make_event("Past Detail Event", days_from_now=-5)
        self.draft = make_event("Hidden Draft", status='Draft')
        self.cancelled = make_event("Hidden Cancelled", status='Cancelled')

    def url(self, event):
        return reverse('events:event_detail', kwargs={'pk': event.pk})

    def test_published_event_detail_is_public(self):
        response = self.client.get(self.url(self.published))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'events/event_detail.html')
        self.assertContains(response, "Published Detail Event")
        self.assertContains(response, "Main Auditorium")

    def test_upcoming_flags(self):
        response = self.client.get(self.url(self.published))
        self.assertTrue(response.context['is_upcoming'])
        self.assertFalse(response.context['is_ongoing'])
        self.assertFalse(response.context['is_past'])

    def test_past_flags(self):
        response = self.client.get(self.url(self.past))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_past'])
        self.assertFalse(response.context['is_upcoming'])

    def test_draft_event_detail_returns_404(self):
        self.assertEqual(self.client.get(self.url(self.draft)).status_code, 404)

    def test_cancelled_event_detail_returns_404(self):
        self.assertEqual(self.client.get(self.url(self.cancelled)).status_code, 404)

    def test_missing_event_returns_404(self):
        response = self.client.get(reverse('events:event_detail', kwargs={'pk': 999999}))
        self.assertEqual(response.status_code, 404)

    def test_detail_links_back_to_list(self):
        response = self.client.get(self.url(self.published))
        self.assertContains(response, reverse('events:event_list'))


class EventNavigationTests(TestCase):
    def test_shared_navigation_links_to_events(self):
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'href="{reverse("events:event_list")}"')

    def test_event_list_url_resolves(self):
        self.assertEqual(reverse('events:event_list'), '/events/')

