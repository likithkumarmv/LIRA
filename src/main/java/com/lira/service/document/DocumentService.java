package com.lira.service.document;

import com.lira.audit.AuditService;
import com.lira.entity.StudentDocument;
import com.lira.entity.StudentProfile;
import com.lira.enums.DocumentType;
import com.lira.exception.AccessDeniedDomainException;
import com.lira.exception.DocumentValidationException;
import com.lira.repository.StudentDocumentRepository;
import com.lira.service.StudentService;
import com.lira.strategy.DocumentStorageService;
import com.lira.strategy.FileValidationStrategy;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.io.InputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.UUID;

@Service
public class DocumentService {

    private final StudentDocumentRepository documentRepository;
    private final StudentService studentService;
    private final FileValidationStrategy fileValidationStrategy;
    private final DocumentStorageService storageService;
    private final AuditService auditService;

    public DocumentService(StudentDocumentRepository documentRepository,
                           StudentService studentService,
                           FileValidationStrategy fileValidationStrategy,
                           DocumentStorageService storageService,
                           AuditService auditService) {
        this.documentRepository = documentRepository;
        this.studentService = studentService;
        this.fileValidationStrategy = fileValidationStrategy;
        this.storageService = storageService;
        this.auditService = auditService;
    }

    @Transactional(readOnly = true)
    public List<StudentDocument> listMyDocuments(String email) {
        StudentProfile profile = studentService.getProfileByEmail(email);
        return documentRepository.findByStudentIdOrderByUploadedAtDesc(profile.getId());
    }

    @Transactional
    public StudentDocument uploadDocument(String email, DocumentType type, MultipartFile file) {
        fileValidationStrategy.validate(file);
        StudentProfile profile = studentService.getProfileByEmail(email);

        byte[] bytes;
        try {
            bytes = file.getBytes();
        } catch (IOException e) {
            throw new DocumentValidationException("Unable to read uploaded file.");
        }

        String sha256 = sha256Hex(bytes);
        if (documentRepository.existsByStudentIdAndSha256Checksum(profile.getId(), sha256)) {
            throw new DocumentValidationException("Duplicate document detected: this exact file has already been uploaded.");
        }

        String safeName = sanitizeFilename(file.getOriginalFilename());
        String storageRef = storageService.storePrivate(profile.getId(), safeName, file.getContentType(), bytes);

        StudentDocument doc = new StudentDocument(
                profile,
                type,
                safeName,
                file.getContentType(),
                file.getSize(),
                sha256,
                storageRef
        );
        StudentDocument saved = documentRepository.save(doc);
        auditService.record(email, "STUDENT", "UPLOAD_DOCUMENT", "StudentDocument", saved.getId().toString(),
                type.name() + " (" + safeName + ")");
        return saved;
    }

    @Transactional(readOnly = true)
    public StudentDocument getAuthorizedDocument(String email, UUID documentId) {
        StudentProfile profile = studentService.getProfileByEmail(email);
        return documentRepository.findByIdAndStudentId(documentId, profile.getId())
                .orElseThrow(() -> new AccessDeniedDomainException("You are not authorized to access this document."));
    }

    public InputStream openAuthorizedStream(String email, UUID documentId) {
        StudentDocument doc = getAuthorizedDocument(email, documentId);
        return storageService.loadPrivate(doc.getStorageReference());
    }

    @Transactional
    public void deleteAuthorizedDocument(String email, UUID documentId) {
        StudentDocument doc = getAuthorizedDocument(email, documentId);
        storageService.deletePrivate(doc.getStorageReference());
        documentRepository.delete(doc);
        auditService.record(email, "STUDENT", "DELETE_DOCUMENT", "StudentDocument", documentId.toString(),
                "Deleted " + doc.getOriginalFilename());
    }

    private String sanitizeFilename(String original) {
        if (original == null) return "document.pdf";
        return original.replaceAll("[^a-zA-Z0-9._-]", "_");
    }

    private String sha256Hex(byte[] bytes) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(md.digest(bytes));
        } catch (NoSuchAlgorithmException e) {
            return "";
        }
    }
}
