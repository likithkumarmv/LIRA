package com.lira.audit;

import com.lira.entity.AuditEvent;
import com.lira.repository.AuditEventRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
public class AuditService {

    private final AuditEventRepository auditEventRepository;

    public AuditService(AuditEventRepository auditEventRepository) {
        this.auditEventRepository = auditEventRepository;
    }

    @Transactional
    public void record(String actorEmail, String actorRole, String action,
                       String entityType, String entityId, String details) {
        auditEventRepository.save(new AuditEvent(actorEmail, actorRole, action, entityType, entityId, details));
    }

    @Transactional(readOnly = true)
    public List<AuditEvent> recentEvents() {
        return auditEventRepository.findTop100ByOrderByOccurredAtDesc();
    }
}
