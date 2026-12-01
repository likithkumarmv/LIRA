package com.lira.exception;

import org.springframework.http.HttpStatus;

public class CutoffDataValidationException extends LiraDomainException {
    public CutoffDataValidationException(String message) {
        super(message, HttpStatus.BAD_REQUEST, "CUTOFF_VALIDATION_ERROR");
    }
}
