package com.lira.exception;

import org.springframework.http.HttpStatus;

public class NoComparableCutoffException extends LiraDomainException {
    public NoComparableCutoffException(String message) {
        super(message, HttpStatus.UNPROCESSABLE_ENTITY, "NO_COMPARABLE_CUTOFF");
    }
}
