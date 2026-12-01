package com.lira.strategy;

import org.springframework.web.multipart.MultipartFile;

public interface FileValidationStrategy {
    void validate(MultipartFile file);
}
