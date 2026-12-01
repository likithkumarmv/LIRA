package com.lira.strategy;

import com.lira.exception.DocumentValidationException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.multipart.MultipartFile;

import java.util.Set;

@Component
public class StrictFileValidationStrategy implements FileValidationStrategy {

    private static final Set<String> ALLOWED_EXTENSIONS = Set.of("pdf", "png", "jpg", "jpeg");
    private static final Set<String> ALLOWED_MIME_TYPES = Set.of(
            "application/pdf", "image/png", "image/jpeg"
    );
    private static final Set<String> BLOCKED_EXTENSIONS = Set.of(
            "exe", "bat", "cmd", "sh", "ps1", "js", "msi", "dll", "jar", "vbs", "html", "htm"
    );

    private final long maxFileBytes;

    public StrictFileValidationStrategy(@Value("${lira.storage.max-file-bytes:10485760}") long maxFileBytes) {
        this.maxFileBytes = maxFileBytes;
    }

    @Override
    public void validate(MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new DocumentValidationException("Uploaded file is empty.");
        }
        if (file.getSize() > maxFileBytes) {
            throw new DocumentValidationException("File exceeds maximum allowed size of " + (maxFileBytes / (1024 * 1024)) + " MB.");
        }
        String original = file.getOriginalFilename();
        if (original == null || !original.contains(".")) {
            throw new DocumentValidationException("File must have a valid extension.");
        }
        String ext = original.substring(original.lastIndexOf('.') + 1).toLowerCase();
        if (BLOCKED_EXTENSIONS.contains(ext) || !ALLOWED_EXTENSIONS.contains(ext)) {
            throw new DocumentValidationException("Unsupported or unsafe file extension: ." + ext + ". Allowed: PDF, PNG, JPG, JPEG.");
        }
        String contentType = file.getContentType();
        if (contentType == null || !ALLOWED_MIME_TYPES.contains(contentType.toLowerCase())) {
            throw new DocumentValidationException("Invalid MIME type: " + contentType + ". Allowed: application/pdf, image/png, image/jpeg.");
        }
    }
}
