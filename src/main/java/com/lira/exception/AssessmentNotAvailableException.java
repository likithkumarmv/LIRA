package com.lira.exception;

import org.springframework.http.HttpStatus;

public class AssessmentNotAvailableException extends LiraDomainException {
    public AssessmentNotAvailableException(String message) {
        super(message, HttpStatus.NOT_FOUND, "ASSESSMENT_NOT_AVAILABLE");
    }
}
