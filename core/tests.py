from django.test import TestCase, Client
from django.urls import reverse
from .models import ContactMessage


class CorePagesTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_home_page_status_code_and_template(self):
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/home.html')
        self.assertContains(response, 'CampusHub')
        self.assertContains(response, 'Smart University Portal')

    def test_about_page_status_code_and_template(self):
        response = self.client.get(reverse('core:about'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/about.html')
        self.assertContains(response, 'Vision')
        self.assertContains(response, 'Mission')

    def test_contact_page_loads(self):
        response = self.client.get(reverse('core:contact'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/contact.html')

    def test_contact_form_submission_success(self):
        post_data = {
            'name': 'John Doe',
            'email': 'john@example.com',
            'subject': 'Inquiry regarding admissions',
            'message': 'Hello, I would like to inquire about university portal access.'
        }
        response = self.client.post(reverse('core:contact'), data=post_data, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 1)
        msg = ContactMessage.objects.first()
        self.assertEqual(msg.name, 'John Doe')
        self.assertEqual(msg.email, 'john@example.com')
        self.assertContains(response, 'Thank you for getting in touch!')

    def test_contact_form_invalid_submission(self):
        post_data = {
            'name': '',
            'email': 'invalid-email',
            'subject': '',
            'message': 'Short'
        }
        response = self.client.post(reverse('core:contact'), data=post_data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertFormError(response.context['form'], 'name', 'Please provide your name.')
