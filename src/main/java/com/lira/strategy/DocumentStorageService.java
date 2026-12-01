package com.lira.strategy;

import java.io.InputStream;
import java.util.UUID;

public interface DocumentStorageService {
    String storePrivate(UUID studentId, String safeFilename, String contentType, byte[] bytes);
    InputStream loadPrivate(String storageReference);
    void deletePrivate(String storageReference);
}
