import os
from django.core.exceptions import ValidationError


def validate_document_file(value):
    ext = os.path.splitext(value.name)[1].lower()
    allowed_extensions = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.zip', '.jpg', '.jpeg', '.png']
    if ext not in allowed_extensions:
        raise ValidationError(f"File type '{ext}' is not permitted. Allowed formats: PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, ZIP, JPG, PNG.")
    
    max_mb = 10
    if value.size > max_mb * 1024 * 1024:
        raise ValidationError(f"File size exceeds maximum allowable limit of {max_mb}MB.")


def validate_image_or_pdf(value):
    ext = os.path.splitext(value.name)[1].lower()
    allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
    if ext not in allowed_extensions:
        raise ValidationError(f"File format '{ext}' is not allowed. Please upload PDF, JPG, or PNG.")
    
    max_mb = 5
    if value.size > max_mb * 1024 * 1024:
        raise ValidationError(f"File size exceeds maximum allowable limit of {max_mb}MB.")
