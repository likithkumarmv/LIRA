package com.lira.exception;

import org.springframework.http.HttpStatus;

public class RegistrationStateException extends LiraDomainException {
    public RegistrationStateException(String message) {
        super(message, HttpStatus.CONFLICT, "INVALID_REGISTRATION_STATE");
    }
}
