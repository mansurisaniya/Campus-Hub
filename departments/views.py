from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Count
from .models import Department


def department_list_view(request):
    query = request.GET.get('q', '').strip()
    departments = Department.objects.filter(is_active=True).annotate(
        program_count=Count('programs', distinct=True),
        faculty_count=Count('faculty_members', distinct=True)
    )

    if query:
        departments = departments.filter(
            Q(name__icontains=query) | Q(code__icontains=query) | Q(description__icontains=query)
        )

    return render(request, 'departments/department_list.html', {
        'departments': departments,
        'query': query
    })


def department_detail_view(request, pk):
    department = get_object_or_404(Department, pk=pk, is_active=True)
    programs = department.programs.filter(is_active=True).annotate(subject_count=Count('subjects'))
    faculty_members = department.faculty_members.filter(is_active=True).select_related('user')
    student_count = department.students.count()

    return render(request, 'departments/department_detail.html', {
        'department': department,
        'programs': programs,
        'faculty_members': faculty_members,
        'student_count': student_count
    })
