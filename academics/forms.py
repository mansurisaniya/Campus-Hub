from django import forms
from .models import (
    Assignment, AssignmentSubmission, StudyMaterial, Subject,
    Examination, ExamSchedule, Marks
)
from .validators import validate_academic_file


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ['subject', 'title', 'description', 'deadline', 'max_marks', 'attachment', 'status']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Data Structures Lab Assignment 1'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Detailed instructions & guidelines...'}),
            'deadline': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'max_marks': forms.NumberInput(attrs={'class': 'form-control', 'value': 100}),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, faculty_subjects=None, **kwargs):
        super().__init__(*args, **kwargs)
        if faculty_subjects is not None:
            self.fields['subject'].queryset = faculty_subjects


class AssignmentSubmissionForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ['submission_file', 'remarks']
        widgets = {
            'submission_file': forms.FileInput(attrs={'class': 'form-control'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional comments for faculty...'}),
        }

    def clean_submission_file(self):
        file = self.cleaned_data.get('submission_file')
        if file:
            validate_academic_file(file)
        return file


class EvaluationForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ['marks', 'feedback']
        widgets = {
            'marks': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter marks obtained'}),
            'feedback': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Faculty feedback & remarks...'}),
        }


class StudyMaterialForm(forms.ModelForm):
    class Meta:
        model = StudyMaterial
        fields = ['subject', 'title', 'material_type', 'description', 'file']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Unit 1 - Module Lecture Notes'}),
            'material_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Overview of this study resource...'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, faculty_subjects=None, **kwargs):
        super().__init__(*args, **kwargs)
        if faculty_subjects is not None:
            self.fields['subject'].queryset = faculty_subjects

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            validate_academic_file(file)
        return file


class ExaminationForm(forms.ModelForm):
    class Meta:
        model = Examination
        fields = ['name', 'examination_type', 'academic_year', 'program', 'semester', 'start_date', 'end_date', 'result_publish_date', 'status', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. End Semester Examination Spring 2025'}),
            'examination_type': forms.Select(attrs={'class': 'form-select'}),
            'academic_year': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '2024-2025'}),
            'program': forms.Select(attrs={'class': 'form-select'}),
            'semester': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 8}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'result_publish_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Exam details, regulations, etc.'}),
        }


class ExamScheduleForm(forms.ModelForm):
    class Meta:
        model = ExamSchedule
        fields = ['subject', 'exam_date', 'start_time', 'end_time', 'room', 'exam_type', 'instructions']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'exam_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'room': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Hall 102 / Computer Lab 3'}),
            'exam_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Theory / Practical / Viva'}),
            'instructions': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Specific exam guidelines...'}),
        }

    def __init__(self, *args, program=None, semester=None, **kwargs):
        super().__init__(*args, **kwargs)
        if program and semester:
            self.fields['subject'].queryset = Subject.objects.filter(program=program, semester=semester, is_active=True)


class MarksEntryForm(forms.ModelForm):
    class Meta:
        model = Marks
        fields = ['internal_marks', 'external_marks', 'practical_marks', 'maximum_marks', 'remarks']
        widgets = {
            'internal_marks': forms.NumberInput(attrs={'class': 'form-control form-control-sm mark-input', 'step': '0.5', 'min': '0'}),
            'external_marks': forms.NumberInput(attrs={'class': 'form-control form-control-sm mark-input', 'step': '0.5', 'min': '0'}),
            'practical_marks': forms.NumberInput(attrs={'class': 'form-control form-control-sm mark-input', 'step': '0.5', 'min': '0'}),
            'maximum_marks': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '1', 'min': '1'}),
            'remarks': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Optional remarks'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        internal = cleaned_data.get('internal_marks') or 0
        external = cleaned_data.get('external_marks') or 0
        practical = cleaned_data.get('practical_marks') or 0
        max_marks = cleaned_data.get('maximum_marks') or 100

        total = internal + external + practical
        if total > max_marks:
            raise forms.ValidationError(f"Total marks ({total}) cannot exceed maximum marks ({max_marks}).")
        return cleaned_data



class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ['subject', 'title', 'description', 'deadline', 'max_marks', 'attachment', 'status']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Data Structures Lab Assignment 1'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Detailed instructions & guidelines...'}),
            'deadline': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'max_marks': forms.NumberInput(attrs={'class': 'form-control', 'value': 100}),
            'attachment': forms.FileInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, faculty_subjects=None, **kwargs):
        super().__init__(*args, **kwargs)
        if faculty_subjects is not None:
            self.fields['subject'].queryset = faculty_subjects


class AssignmentSubmissionForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ['submission_file', 'remarks']
        widgets = {
            'submission_file': forms.FileInput(attrs={'class': 'form-control'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional comments for faculty...'}),
        }

    def clean_submission_file(self):
        file = self.cleaned_data.get('submission_file')
        if file:
            validate_academic_file(file)
        return file


class EvaluationForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ['marks', 'feedback']
        widgets = {
            'marks': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter marks obtained'}),
            'feedback': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Faculty feedback & remarks...'}),
        }


class StudyMaterialForm(forms.ModelForm):
    class Meta:
        model = StudyMaterial
        fields = ['subject', 'title', 'material_type', 'description', 'file']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Unit 1 - Module Lecture Notes'}),
            'material_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Overview of this study resource...'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, faculty_subjects=None, **kwargs):
        super().__init__(*args, **kwargs)
        if faculty_subjects is not None:
            self.fields['subject'].queryset = faculty_subjects

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            validate_academic_file(file)
        return file
