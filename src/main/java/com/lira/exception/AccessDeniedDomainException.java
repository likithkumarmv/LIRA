package com.lira.exception;

import org.springframework.http.HttpStatus;

public class AccessDeniedDomainException extends LiraDomainException {
    public AccessDeniedDomainException(String message) {
        super(message, HttpStatus.FORBIDDEN, "ACCESS_DENIED");
    }
}
