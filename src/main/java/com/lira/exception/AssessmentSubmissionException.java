package com.lira.exception;

import org.springframework.http.HttpStatus;

public class AssessmentSubmissionException extends LiraDomainException {
    public AssessmentSubmissionException(String message) {
        super(message, HttpStatus.CONFLICT, "ASSESSMENT_SUBMISSION_ERROR");
    }
}
