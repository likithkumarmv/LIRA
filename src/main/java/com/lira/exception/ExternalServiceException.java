package com.lira.exception;

import org.springframework.http.HttpStatus;

public class ExternalServiceException extends LiraDomainException {
    public ExternalServiceException(String message) {
        super(message, HttpStatus.BAD_GATEWAY, "EXTERNAL_SERVICE_ERROR");
    }
}
