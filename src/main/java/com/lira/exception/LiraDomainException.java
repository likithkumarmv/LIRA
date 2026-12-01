package com.lira.exception;

import org.springframework.http.HttpStatus;

/**
 * Base runtime exception for LiRa domain and validation errors.
 */
public abstract class LiraDomainException extends RuntimeException {

    private final HttpStatus status;
    private final String errorCode;

    protected LiraDomainException(String message, HttpStatus status, String errorCode) {
        super(message);
        this.status = status;
        this.errorCode = errorCode;
    }

    public HttpStatus getStatus() {
        return status;
    }

    public String getErrorCode() {
        return errorCode;
    }
}
