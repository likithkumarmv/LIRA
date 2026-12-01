package com.lira.exception;

import org.springframework.http.HttpStatus;

public class DocumentValidationException extends LiraDomainException {
    public DocumentValidationException(String message) {
        super(message, HttpStatus.BAD_REQUEST, "DOCUMENT_VALIDATION_FAILED");
    }
}
