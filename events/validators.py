import os
from django.core.exceptions import ValidationError


def validate_event_poster(value):
    """
    Validates event poster/image uploads.
    - Permitted formats: JPG, JPEG, PNG, WEBP
    - Maximum file size: 5 MB
    """
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.webp']
    ext = os.path.splitext(value.name)[1].lower()

    if ext not in allowed_extensions:
        raise ValidationError(
            f"Unsupported image format '{ext}'. "
            f"Permitted formats: JPG, JPEG, PNG, WEBP."
        )

    max_size_mb = 5
    if value.size > max_size_mb * 1024 * 1024:
        raise ValidationError(
            f"Image file size ({value.size / (1024*1024):.1f} MB) exceeds the "
            f"maximum allowed size of {max_size_mb} MB."
        )
