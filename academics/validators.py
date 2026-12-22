import os
from django.core.exceptions import ValidationError


def validate_academic_file(value):
    ext = os.path.splitext(value.name)[1].lower()
    valid_extensions = ['.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.jpg', '.jpeg', '.png']
    if ext not in valid_extensions:
        raise ValidationError(f"Unsupported file format '{ext}'. Allowed formats: PDF, DOC, DOCX, PPT, PPTX, XLS, XLSX, JPG, PNG.")
    
    filesize = value.size
    max_size_mb = 10
    if filesize > max_size_mb * 1024 * 1024:
        raise ValidationError(f"File size exceeds maximum limit of {max_size_mb}MB.")
