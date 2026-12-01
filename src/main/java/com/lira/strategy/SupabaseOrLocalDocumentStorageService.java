package com.lira.strategy;

import com.lira.exception.ExternalServiceException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.UUID;

@Service
public class SupabaseOrLocalDocumentStorageService implements DocumentStorageService {

    private final String mode;
    private final Path localRoot;
    private final String supabaseUrl;
    private final String serviceRoleKey;
    private final String bucket;
    private final HttpClient httpClient;

    public SupabaseOrLocalDocumentStorageService(
            @Value("${lira.storage.mode:local}") String mode,
            @Value("${lira.storage.local-dir:./uploads}") String localDir,
            @Value("${lira.storage.supabase-url:}") String supabaseUrl,
            @Value("${lira.storage.supabase-service-role-key:}") String serviceRoleKey,
            @Value("${lira.storage.supabase-bucket:lira-private-documents}") String bucket) {
        this.mode = mode;
        this.localRoot = Path.of(localDir).toAbsolutePath().normalize();
        this.supabaseUrl = supabaseUrl;
        this.serviceRoleKey = serviceRoleKey;
        this.bucket = bucket;
        this.httpClient = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build();
    }

    @Override
    public String storePrivate(UUID studentId, String safeFilename, String contentType, byte[] bytes) {
        String objectKey = studentId + "/" + UUID.randomUUID() + "-" + safeFilename;
        if (isSupabaseActive()) {
            return uploadToSupabase(objectKey, contentType, bytes);
        }
        return storeLocally(objectKey, bytes);
    }

    @Override
    public InputStream loadPrivate(String storageReference) {
        if (storageReference.startsWith("supabase://")) {
            return downloadFromSupabase(storageReference.substring("supabase://".length()));
        }
        try {
            Path target = localRoot.resolve(storageReference).normalize();
            if (!target.startsWith(localRoot) || !Files.exists(target)) {
                throw new ExternalServiceException("Stored document could not be located.");
            }
            return Files.newInputStream(target);
        } catch (IOException e) {
            throw new ExternalServiceException("Failed to read stored document.");
        }
    }

    @Override
    public void deletePrivate(String storageReference) {
        if (storageReference.startsWith("supabase://")) {
            deleteFromSupabase(storageReference.substring("supabase://".length()));
            return;
        }
        try {
            Path target = localRoot.resolve(storageReference).normalize();
            if (target.startsWith(localRoot)) {
                Files.deleteIfExists(target);
            }
        } catch (IOException e) {
            throw new ExternalServiceException("Failed to delete stored document.");
        }
    }

    private boolean isSupabaseActive() {
        return "supabase".equalsIgnoreCase(mode)
                && supabaseUrl != null && !supabaseUrl.isBlank()
                && serviceRoleKey != null && !serviceRoleKey.isBlank();
    }

    private String storeLocally(String objectKey, byte[] bytes) {
        try {
            Path target = localRoot.resolve(objectKey).normalize();
            if (!target.startsWith(localRoot)) {
                throw new ExternalServiceException("Invalid storage path.");
            }
            Files.createDirectories(target.getParent());
            Files.write(target, bytes);
            return objectKey;
        } catch (IOException e) {
            throw new ExternalServiceException("Failed to store document locally.");
        }
    }

    private String uploadToSupabase(String objectKey, String contentType, byte[] bytes) {
        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(supabaseUrl + "/storage/v1/object/" + bucket + "/" + objectKey))
                    .timeout(Duration.ofSeconds(15))
                    .header("Authorization", "Bearer " + serviceRoleKey)
                    .header("apikey", serviceRoleKey)
                    .header("Content-Type", contentType)
                    .POST(HttpRequest.BodyPublishers.ofByteArray(bytes))
                    .build();
            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() < 200 || response.statusCode() >= 300) {
                throw new ExternalServiceException("Supabase private storage upload failed.");
            }
            return "supabase://" + objectKey;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ExternalServiceException("Supabase upload interrupted.");
        } catch (IOException e) {
            throw new ExternalServiceException("Unable to reach Supabase Storage.");
        }
    }

    private InputStream downloadFromSupabase(String objectKey) {
        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(supabaseUrl + "/storage/v1/object/authenticated/" + bucket + "/" + objectKey))
                    .timeout(Duration.ofSeconds(15))
                    .header("Authorization", "Bearer " + serviceRoleKey)
                    .header("apikey", serviceRoleKey)
                    .GET()
                    .build();
            HttpResponse<byte[]> response = httpClient.send(request, HttpResponse.BodyHandlers.ofByteArray());
            if (response.statusCode() < 200 || response.statusCode() >= 300) {
                throw new ExternalServiceException("Supabase private storage download failed.");
            }
            return new ByteArrayInputStream(response.body());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ExternalServiceException("Supabase download interrupted.");
        } catch (IOException e) {
            throw new ExternalServiceException("Unable to reach Supabase Storage.");
        }
    }

    private void deleteFromSupabase(String objectKey) {
        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(supabaseUrl + "/storage/v1/object/" + bucket + "/" + objectKey))
                    .timeout(Duration.ofSeconds(15))
                    .header("Authorization", "Bearer " + serviceRoleKey)
                    .header("apikey", serviceRoleKey)
                    .DELETE()
                    .build();
            httpClient.send(request, HttpResponse.BodyHandlers.discarding());
        } catch (Exception ignored) {
            // Best-effort cleanup
        }
    }
}
