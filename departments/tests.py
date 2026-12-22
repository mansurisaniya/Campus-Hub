from django.test import TestCase, Client
from django.urls import reverse
from .models import Department


class DepartmentTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(
            name='School of Computer Science',
            code='SCS',
            description='Test CS Department',
            head_of_department='Dr. Turing'
        )

    def test_department_list_page(self):
        response = self.client.get(reverse('departments:department_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'School of Computer Science')
        self.assertContains(response, 'SCS')

    def test_department_detail_page(self):
        response = self.client.get(reverse('departments:department_detail', args=[self.dept.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'School of Computer Science')
        self.assertContains(response, 'Dr. Turing')
