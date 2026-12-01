package com.lira;

import com.lira.dto.RegisterRequest;
import com.lira.entity.StudentDocument;
import com.lira.enums.DocumentType;
import com.lira.service.AuthService;
import com.lira.service.document.DocumentService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
class LiraIntegrationTests {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private AuthService authService;

    @Autowired
    private DocumentService documentService;

    @Test
    void publicPagesLoadWithoutAuthentication() throws Exception {
        mockMvc.perform(get("/")).andExpect(status().isOk());
        mockMvc.perform(get("/about")).andExpect(status().isOk());
        mockMvc.perform(get("/how-it-works")).andExpect(status().isOk());
        mockMvc.perform(get("/login")).andExpect(status().isOk());
        mockMvc.perform(get("/register")).andExpect(status().isOk());
    }

    @Test
    @WithMockUser(username = "student@lira.edu", roles = {"STUDENT"})
    void studentCannotAccessAdminEndpoints() throws Exception {
        mockMvc.perform(get("/admin/overview")).andExpect(status().isForbidden());
        mockMvc.perform(get("/api/v1/admin/cutoffs/template")).andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(username = "admin@lira.edu", roles = {"ADMIN"})
    void adminCanAccessOverviewAndCutoffTemplate() throws Exception {
        mockMvc.perform(get("/admin/overview")).andExpect(status().isOk());
        mockMvc.perform(get("/api/v1/admin/cutoffs/template")).andExpect(status().isOk());
    }

    @Test
    @WithMockUser(username = "student@lira.edu", roles = {"STUDENT"})
    void studentACannotAccessStudentBDocuments() throws Exception {
        RegisterRequest reqB = new RegisterRequest();
        reqB.setFullName("Student B");
        reqB.setEmail("studentb@test.edu");
        reqB.setPassword("Password@123");
        reqB.setConsentAccepted(true);
        authService.registerStudent(reqB);

        MockMultipartFile file = new MockMultipartFile(
                "file", "b_marks.pdf", "application/pdf", "secret-pdf-bytes".getBytes());
        StudentDocument docB = documentService.uploadDocument("studentb@test.edu", DocumentType.MARKS_CARD, file);

        mockMvc.perform(get("/api/v1/documents/" + docB.getId()))
                .andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(username = "student@lira.edu", roles = {"STUDENT"})
    void allStudentPagesRenderCleanly() throws Exception {
        for (String path : new String[]{
                "/student/dashboard", "/student/profile", "/student/academics",
                "/student/documents", "/student/assessment", "/student/results",
                "/student/strengths", "/student/recommendations", "/student/cutoffs",
                "/student/colleges", "/student/compare", "/student/shortlist",
                "/student/registrations", "/student/assistant", "/student/settings"
        }) {
            mockMvc.perform(get(path)).andExpect(status().isOk());
        }
    }

    @Test
    @WithMockUser(username = "admin@lira.edu", roles = {"ADMIN"})
    void allAdminPagesRenderCleanly() throws Exception {
        for (String path : new String[]{
                "/admin/overview", "/admin/students", "/admin/colleges",
                "/admin/courses", "/admin/domains", "/admin/assessments",
                "/admin/cutoffs", "/admin/registrations", "/admin/audit", "/admin/settings"
        }) {
            mockMvc.perform(get(path)).andExpect(status().isOk());
        }
    }

    @Test
    @WithMockUser(username = "counsellor@lira.edu", roles = {"COUNSELLOR"})
    void counsellorDashboardRendersCleanly() throws Exception {
        mockMvc.perform(get("/counsellor/dashboard")).andExpect(status().isOk());
    }
}
