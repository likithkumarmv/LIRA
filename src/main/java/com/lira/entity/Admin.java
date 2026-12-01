package com.lira.entity;

import com.lira.enums.UserRole;
import jakarta.persistence.DiscriminatorValue;
import jakarta.persistence.Entity;

@Entity
@DiscriminatorValue("ADMIN")
public class Admin extends User {

    protected Admin() {
    }

    public Admin(String email, String passwordHash, String fullName) {
        super(email, passwordHash, fullName);
    }

    @Override
    public UserRole getRole() {
        return UserRole.ADMIN;
    }
}
