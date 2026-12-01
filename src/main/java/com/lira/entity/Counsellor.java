package com.lira.entity;

import com.lira.enums.UserRole;
import jakarta.persistence.DiscriminatorValue;
import jakarta.persistence.Entity;

@Entity
@DiscriminatorValue("COUNSELLOR")
public class Counsellor extends User {

    protected Counsellor() {
    }

    public Counsellor(String email, String passwordHash, String fullName) {
        super(email, passwordHash, fullName);
    }

    @Override
    public UserRole getRole() {
        return UserRole.COUNSELLOR;
    }
}
